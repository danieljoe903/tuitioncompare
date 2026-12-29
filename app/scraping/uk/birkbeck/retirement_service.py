"""Two-row soft retirement and exact guarded restoration. No fee/reference edits."""
import copy,json,os
from datetime import date
from pathlib import Path
from django.conf import settings
from django.db import transaction,connection,router
from django.apps import apps
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from app.models import Course,Tuition,TuitionSource
from . import retirement_audit as A
OWNER='birkbeck_reversible_retirement_v1'

def write_record(path,value):
    """Persist recovery data before the transaction can commit; replace atomically."""
    payload=copy.deepcopy(A.clean(value));payload.pop('integrity_sha256',None);payload['integrity_sha256']=A.digest(payload);path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:f.write(json.dumps(payload,indent=2,ensure_ascii=False));f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
    return payload

def load_receipt(path):
    r=json.loads(Path(path).read_text(encoding='utf-8'));sha=r.pop('integrity_sha256',None)
    if sha!=A.digest(r) or r.get('owner')!=OWNER or r.get('operation')!='retire' or r.get('state') not in ['pending_commit','applied']:raise ValueError('Receipt integrity, owner, operation or state is invalid.')
    ids=A.candidate_ids()
    if r.get('pairs')!=A.pairs() or {x['course_id'] for x in r.get('before',[])}!=ids or {x['course_id'] for x in r.get('after',[])}!=ids:raise ValueError('Receipt is not for the exact reviewed pair IDs.')
    baselines={x['course_id']:x for x in A.C4.plan()['duplicate_baselines']}
    for before in r['before']:
        after=next(x for x in r['after'] if x['course_id']==before['course_id'])
        if before.get('is_active') is not True or after.get('is_active') is not False or any(before.get(k)!=after.get(k) for k in set(before)|set(after) if k not in ['is_active','updated_at']):raise ValueError('Receipt would restore more than active flags/timestamps.')
        if any(before.get(k)!=baselines[before['course_id']][k] for k in [*A.B.FIELDS,'university_id','subject_id']):raise ValueError('Receipt before-scope differs from the pinned duplicate identity.')
        if not parse_datetime(before['updated_at']) or not parse_datetime(after['updated_at']):raise ValueError('Receipt timestamp is invalid.')
    r['integrity_sha256']=sha;return r

def require_transactional_storage():
    if any(m._base_manager.db!=connection.alias for m in apps.get_models() if not m._meta.proxy) or router.db_for_write(Course)!=connection.alias:raise ValueError('Cross-database routing is not supported by this atomic retirement command.')
    if not connection.features.supports_transactions:raise ValueError('Transactional storage is required for retirement/restoration.')
    if connection.vendor=='mysql':
        with connection.cursor() as cursor:
            cursor.execute('SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s',[Course._meta.db_table]);row=cursor.fetchone()
        if not row or str(row[0]).lower()!='innodb':raise ValueError('Course table must use InnoDB for atomic retirement/restoration.')

def lock_rows():
    ids=A.candidate_ids()|A.canonical_ids();list(Course.objects.select_for_update().filter(pk__in=ids));ts=list(Tuition.objects.select_for_update().filter(course_id__in=ids));list(TuitionSource.objects.select_for_update().filter(tuition_id__in=[t.pk for t in ts]))
def latest_matching_receipt(current):
    for path in sorted((Path(settings.BASE_DIR)/'logs/birkbeck').glob('duplicate-retirement-*/retirement.json'),reverse=True):
        try:r=load_receipt(path)
        except (OSError,ValueError,KeyError,TypeError):continue
        if r['after']==current and r['candidate_financial_hashes']==A.candidate_finance():return path,r
    raise ValueError('Inactive candidates have no matching owned receipt; refusing to adopt an unrelated retirement.')

def perform_retirement(folder,apply=False,use_reviewed=False):
    require_transactional_storage();folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);path=folder/('retirement.json' if apply else 'preview.json');committed=False;record=None
    if path.exists():raise ValueError('Operation receipt already exists; use a new log directory.')
    try:
        aliases=A.alias_checks(use_reviewed)
        with transaction.atomic(durable=True):
            lock_rows();audit=A.inspect(check_aliases=False);audit['official_alias_evidence']=aliases;before=A.course_rows(A.candidate_ids());active={x['is_active'] for x in before}
            record=dict(owner=OWNER,operation='retire',state='preview',created_at=timezone.now().isoformat(),pairs=A.pairs(),before=before,after=before,inspection=audit,candidate_financial_hashes=A.candidate_finance(),database_changes=False,combined_register_changed=False,changed_records=0,receipt_path=str(path))
            if audit['blockers']:write_record(path,{**record,'state':'blocked'});raise ValueError('Reference/scope blockers: '+'; '.join(audit['blockers']))
            if active=={False}:
                previous,_=latest_matching_receipt(before);record.update(state='already_retired',matching_receipt=str(previous));write_record(path,record);return record
            if active!={True}:raise ValueError('Mixed active flags or missing pair rows; no partial retirement.')
            protected=A.preservation();record['preserved_database_hashes']=protected
            if not apply:
                record['changed_records']=2;record['state']='preview';record['expected_after_totals']={'total':108,'active':106,'inactive_retired_duplicates':2,'verified_fee_scopes':74,'outstanding_active_fee_reviews':32};write_record(path,record);return record
            record.update(state='prepared',planned_changes=2);write_record(path,record)
            stamp=timezone.now()
            for row in before:
                n=Course.objects.filter(pk=row['course_id'],is_active=True).update(is_active=False,updated_at=stamp)
                if n!=1:raise ValueError('Candidate active flag changed during retirement.')
            after=A.course_rows(A.candidate_ids())
            if A.preservation()!=protected or A.candidate_finance()!=record['candidate_financial_hashes']:raise ValueError('Preserved database or financial rows changed; retirement rolled back.')
            for prior in before:
                current=next(x for x in after if x['course_id']==prior['course_id'])
                if current['is_active'] is not False or any(prior[k]!=current[k] for k in prior if k not in ['is_active','updated_at']):raise ValueError('Unexpected duplicate course mutation.')
            A.file_hashes_still_match(audit['file_references']);A.fee_guards()
            record.update(state='pending_commit',after=after,database_changes=True,changed_records=2);write_record(path,record)
        committed=True;record['state']='applied';write_record(path,record);return record
    except Exception as exc:
        if committed:raise RuntimeError('Retirement committed; final receipt marking failed. The pending_commit receipt at '+str(path)+' contains the recovery data. '+str(exc)) from exc
        if record is not None:
            failed={**record,'state':'rolled_back_or_blocked','database_changes':False,'error':str(exc)}
            try:write_record(folder/'failure.json',failed)
            except OSError:pass
        raise

def perform_restore(receipt_path,folder,apply=False):
    require_transactional_storage();receipt_path=Path(receipt_path);r=load_receipt(receipt_path);folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);out=folder/('restoration.json' if apply else 'preview.json');committed=False;record=None
    if out.exists():raise ValueError('Restore log already exists; use a new operation directory.')
    try:
        with transaction.atomic(durable=True):
            lock_rows();current=A.course_rows(A.candidate_ids())
            if current not in [r['before'],r['after']]:raise ValueError('Candidate course data changed since the receipt; refusing to overwrite a later edit.')
            if A.candidate_ids()&set(A.B.comparison_manifest()):raise ValueError('A retired duplicate now owns a verified comparison scope; re-review before restore.')
            if A.candidate_finance()!=r['candidate_financial_hashes']:raise ValueError('Candidate financial/source/audit rows changed since retirement; inspect before restore.')
            protected=A.preservation();record=dict(owner=OWNER,operation='restore',state='preview',source_receipt=str(receipt_path),source_receipt_sha256=r['integrity_sha256'],created_at=timezone.now().isoformat(),pairs=A.pairs(),before=current,after=r['before'],preserved_database_hashes=protected,database_changes=False,changed_records=0,combined_register_changed=False,receipt_path=str(out))
            if current==r['before']:record['state']='already_restored';write_record(out,record);return record
            record['changed_records']=2
            if not apply:write_record(out,record);return record
            record['state']='prepared';write_record(out,record)
            for row in r['before']:
                n=Course.objects.filter(pk=row['course_id'],is_active=False).update(is_active=True,updated_at=parse_datetime(row['updated_at']))
                if n!=1:raise ValueError('Candidate active flag changed during restore.')
            if A.course_rows(A.candidate_ids())!=r['before'] or A.preservation()!=protected or A.candidate_finance()!=r['candidate_financial_hashes']:raise ValueError('Restore preservation check failed; rolling back.')
            record.update(state='pending_commit',database_changes=True);write_record(out,record)
        committed=True;record['state']='restored';write_record(out,record);return record
    except Exception as exc:
        if committed:raise RuntimeError('Restore committed; final receipt marking failed. Recovery record: '+str(out)+'. '+str(exc)) from exc
        if record is not None:
            try:write_record(folder/'failure.json',{**record,'state':'rolled_back_or_blocked','database_changes':False,'error':str(exc)})
            except OSError:pass
        raise
