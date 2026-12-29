"""Preview, owned soft retirement and exact guarded recovery for three BCU pairs."""
import hashlib,json,uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
from django.apps import apps
from django.conf import settings
from django.db import connection,transaction
from django.db.models import Q
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.scraping.uk.birkbeck import retirement_audit as A
from . import guarded4 as G,mba_supported as M,duplicate_pairs as D,duplicate_references as R,retirement_plan as P,retirement_journal as J
from .retirement_connector import connected
def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    data=(json.dumps(A.clean(value),indent=2,ensure_ascii=False)+'\n').encode('utf-8')
    # Temporary file is flushed before atomic installation of the recovery record.
    temp=path.with_name(path.name+'.tmp')
    import os
    with temp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    temp.replace(path)
def require_atomic_tables():
    if not connection.features.supports_transactions:raise ValueError('Database backend does not support transaction rollback.')
    if connection.vendor=='mysql':
        names=[m._meta.db_table for m in [Course,Tuition,TuitionSource,TuitionUpdateAudit]]
        with connection.cursor() as cursor:
            cursor.execute('SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN ('+','.join(['%s']*len(names))+')',names)
            engines={name:engine for name,engine in cursor.fetchall()}
        if set(engines)!=set(names) or any((engine or '').upper()!='INNODB' for engine in engines.values()):raise ValueError('Affected MySQL tables must use InnoDB for guarded retirement/recovery rollback.')
def fee_guards():
    from app.management.commands.import_bcu_january4 import validate_scope,prior_guards
    if validate_scope(list(G.manifest().values()))!=set(G.IDS):raise ValueError('The original four BCU fee receipts changed.')
    t=Tuition.objects.select_related('course').get(course_id=M.CID,residency='INTL');src=TuitionSource.objects.get(tuition=t)
    checked=date.fromisoformat(src.raw_fees['evidence']['checked_on'])
    if checked>G.today_local() or M.fee_error(t,src,today=checked):raise ValueError('The owned MBA fee receipt/scope changed.')
    return dict(bcu_fee_receipts_passed=5,**prior_guards())
def protection(j):
    result={}
    for m in apps.get_models(include_auto_created=True):
        if m._meta.proxy or not m._meta.managed:continue
        q=m._base_manager.all()
        if m is Course:q=q.exclude(pk__in=D.IDS)
        if m is TuitionUpdateAudit:q=q.exclude(pk__in=j['audit_ids'])
        result[m._meta.label]=A.table_hash(q)
    return result
def evidence_error(ev,p,today):
    try:
        checked=date.fromisoformat(ev['checked_on']);expiry=date.fromisoformat(ev['expires_on'])
        if expiry!=checked+timedelta(days=14) or not checked<=today<=expiry or set(ev['sources'])!=set(p['sources']):return 'Duplicate identity evidence expired, future-dated or incomplete.'
        dates=[]
        for k,s in p['sources'].items():
            v=ev['sources'][k];day=date.fromisoformat(v['checked_on']);dates.append(day)
            if v['url']!=s['url'] or v['final_url']!=s['final_url'] or len(v['sha256'])!=64 or any(c not in '0123456789abcdef' for c in v['sha256']):return 'Duplicate identity source receipt changed.'
            if v['method']=='reviewed_capture_after_http_failure':
                if day.isoformat()!=p['assessment_date'] or v['sha256']!=s['sha256']:return 'Reviewed identity capture/date changed.'
            elif v['method']!='live_http_validated':return 'Unknown duplicate identity verification method.'
        if checked!=min(dates) or max(dates)>today:return 'Identity evidence dates differ from their receipts.'
    except (ValueError,TypeError,KeyError):return 'Invalid duplicate identity evidence.'
    return None
def collect_identity(folder,use_reviewed):
    p=D.load(settings.BASE_DIR);folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    def check(item):
        k,s=item;day=G.today_local();pin=Path(settings.BASE_DIR)/D.REL/s['file']
        def validate(blob):
            if D.R.observe(blob)!=s['observation']:raise ValueError('Official MRes identity/intake/application scope changed: '+s['url'])
        try:
            response=requests.get(s['url'],timeout=(10,35),headers={'User-Agent':'TuitionCompare bounded MRes duplicate identity check'});response.raise_for_status()
            if response.url!=s['final_url']:raise ValueError('Official MRes route redirected; re-review exact identity.')
            blob=response.content;validate(blob);method='live_http_validated'
        except requests.RequestException as exc:
            status=getattr(getattr(exc,'response',None),'status_code',None)
            if not use_reviewed or not (isinstance(exc,(requests.Timeout,requests.ConnectionError)) or status in (403,429)):raise
            day=date.fromisoformat(p['assessment_date'])
            if not day<=G.today_local()<=day+timedelta(days=14):raise ValueError('Captured duplicate identity evidence expired.') from exc
            blob=pin.read_bytes()
            if hashlib.sha256(blob).hexdigest()!=s['sha256']:raise ValueError('Pinned identity capture changed.')
            validate(blob);method='reviewed_capture_after_http_failure'
        sha=hashlib.sha256(blob).hexdigest();(folder/(k+'-'+sha+'.html')).write_bytes(blob)
        return k,dict(url=s['url'],final_url=s['final_url'],sha256=sha,checked_on=day.isoformat(),method=method)
    with ThreadPoolExecutor(max_workers=4) as pool:sources=dict(pool.map(check,p['sources'].items()))
    checked=min(date.fromisoformat(s['checked_on']) for s in sources.values());ev=dict(checked_on=checked.isoformat(),expires_on=(checked+timedelta(days=14)).isoformat(),sources=sources)
    reason=evidence_error(ev,p,G.today_local())
    if reason:raise ValueError(reason)
    return ev
def references(root):
    imports=P.import_guards(root);csvs=P.csv_guards(root);targets=R.target_sets();db=R.database(targets)
    if db['blockers']:raise ValueError('Operational database reference blockers: '+'; '.join(db['blockers']))
    files=R.files(root,targets);allowed=set(csvs)|{'app/topup_import_guard.py'}
    if not files['operational_scan_complete_within_limits']:raise ValueError('Operational file scan incomplete; inspect unreadable/omitted paths.')
    for hit in files['hits']:
        if hit['classification']=='operational_reference' and hit['path'] not in allowed:raise ValueError('New operational reference requires review: '+hit['path'])
    accepted={'Unreviewed operational file reference: '+p for p in allowed}
    if set(files['blockers'])-accepted:raise ValueError('Unreviewed operational file blockers: '+'; '.join(sorted(set(files['blockers'])-accepted)))
    for row in files['possible_dataset_readers']:
        if row['path'] not in imports:raise ValueError('New dataset reader requires review: '+row['path'])
    pins={rel:hashlib.sha256(P.safe_path(root,rel).read_bytes()).hexdigest() for rel in imports}
    pins.update({rel:s['sha256'] for rel,s in csvs.items()})
    return dict(import_guard_checks=imports,csv_checks=csvs,database_reference_groups=len(db['references']),operational_file_references=[h['path'] for h in files['hits'] if h['classification']=='operational_reference'],dataset_readers=files['possible_dataset_readers'],archival_omissions=len(files['omitted']),external_systems_inspected=False,opaque_payloads_inspected=False,input_pins=pins)
def inputs_unchanged(root,ref):
    for rel,sha in ref['input_pins'].items():
        if hashlib.sha256(P.safe_path(root,rel).read_bytes()).hexdigest()!=sha:raise ValueError('Reviewed input/guard changed during operation: '+rel)
def inspect(root):
    P.load(root);D.load(root)
    if not connected(root):raise ValueError('Install the BCU retirement ownership hook first.')
    j=J.journal(root);fin=J.finance(root,j['audit_ids']);guards=fee_guards();refs=references(root)
    for event in j['events']:
        p=event['payload']
        if p['financial_fingerprint']!=fin:raise ValueError('Financial preservation receipt differs from the original twelve-row scope.')
        if p['action']=='retire':
            day=datetime.fromisoformat(p['audit_created_at']).astimezone(ZoneInfo('Africa/Lagos')).date();reason=evidence_error(p['identity_evidence'],D.load(root),day)
            if reason:raise ValueError(reason)
        else:
            parent=next(e for e in j['events'] if e['payload']['operation_id']==p['restores_operation_id'])
            if p['identity_evidence']!=parent['payload']['identity_evidence']:raise ValueError('Restore changed the original identity evidence.')
    return dict(journal=j,financial_fingerprint=fin,fee_guards=guards,reference_review=refs,protected=protection(j))
def requested_receipt(root,value,j):
    path=Path(value)
    if not path.is_absolute():path=Path(root)/path
    try:rel=path.relative_to(Path(root)).as_posix()
    except ValueError:raise ValueError('Use the original recovery receipt under this project logs/bcu folder.')
    seal=J.read_receipt(root,rel)
    event=next((e for e in j['events'] if e['sha256']==seal['sha256'] and e['payload']['receipt_path']==rel),None)
    if not event or event['payload']['action']!='retire':raise ValueError('Receipt is not a database-owned retirement event.')
    latest=j['latest']
    if j['state']=='retired' and latest['sha256']!=event['sha256']:raise ValueError('A newer retirement supersedes this recovery receipt.')
    if j['state']!='retired' and (not latest or latest['payload']['restores_operation_id']!=event['payload']['operation_id']):raise ValueError('Receipt is not the retirement most recently restored.')
    return event
def execute(action,apply,folder,acceptances=None,receipt=None,use_reviewed=False):
    root=Path(settings.BASE_DIR);folder=Path(folder);report=dict(action=action,applied=False,database_changes=False,combined_register_changed=False,financial_rows_changed=False,history_rows_deleted=False)
    try:
        context=inspect(root);j=context['journal'];report.update(fee_guards=context['fee_guards'],reference_review=context['reference_review'],current_state=j['state'],canonical_ids=P.load(root)[0]['canonical_ids'],duplicate_ids=P.load(root)[0]['proposed_retire_ids'])
        restoring=None
        if action=='restore':
            if not receipt:raise ValueError('Restore requires the original --receipt path.')
            restoring=requested_receipt(root,receipt,j)
        no_change=(action=='retire' and j['state']=='retired') or (action=='restore' and j['state']=='restored')
        desired=P.target(root) if action=='retire' else P.original(root)
        actual=J.course_rows();report.update(before=actual,proposed_after=desired,changed_records=0 if no_change else 5,retired_duplicate_count=3 if j['state']=='retired' else 0,retained_bcu_fee_receipts=5,pending_bcu_fee_reviews=176 if j['state']=='retired' else 179)
        if no_change:
            report.update(state='already_retired' if action=='retire' else 'already_restored',recovery_receipt=str(root/(j['latest']['payload']['receipt_path'] if action=='retire' else restoring['payload']['receipt_path'])));save(folder/'reconciliation.json',report);return report
        if apply:
            needed={'canonical','subject','retirement'} if action=='retire' else {'restore'}
            if not needed<=set(acceptances or ()):raise ValueError('Explicit acceptance required: '+', '.join(sorted(needed-set(acceptances or ()))))
            require_atomic_tables()
        ev=collect_identity(folder/'sources',use_reviewed) if action=='retire' else restoring['payload']['identity_evidence']
        report['identity_evidence']=ev
        report['projected_active_courses']=181 if action=='retire' else 184
        report['projected_pending_bcu_fee_reviews']=176 if action=='retire' else 179
        if not apply:
            inputs_unchanged(root,context['reference_review']);fee_guards();J.journal(root);report['state']='preview';save(folder/'reconciliation.json',report);return report
        with transaction.atomic():
            list(Course.objects.select_for_update().filter(university_id='UK012').order_by('pk'));list(Tuition.objects.select_for_update().filter(course__university_id='UK012').order_by('pk'));list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK012').order_by('pk'));list(TuitionUpdateAudit.objects.select_for_update().filter(course_identifier__in=D.IDS).order_by('pk'))
            now=inspect(root)
            if now['journal']!=j or now['protected']!=context['protected'] or now['financial_fingerprint']!=context['financial_fingerprint']:raise ValueError('Database changed during preflight; retry against current state.')
            inputs_unchanged(root,context['reference_review'])
            save(folder/'intent.json',dict(owner=P.OWNER,proposal_sha256=P.PINS['proposal.json'],before=actual,proposed_after=desired,financial_fingerprint=context['financial_fingerprint'],reference_review=context['reference_review']))
            for expected in desired:
                c=Course.objects.get(pk=expected['course_id']);fields=[k for k in ['subject_id','is_active'] if getattr(c,k)!=expected[k]]
                for k in fields:setattr(c,k,expected[k])
                if fields:c.save(update_fields=[('subject' if k=='subject_id' else k) for k in fields]+['updated_at'])
            after=J.course_rows();rel=(folder/('retirement.json' if action=='retire' else 'restore.json')).relative_to(root).as_posix()
            body=dict(owner=P.OWNER,operation_id=uuid.uuid4().hex,action=action,proposal_sha256=P.PINS['proposal.json'],receipt_path=rel,parent_sha256=j['latest']['sha256'] if j['latest'] else None,restores_operation_id=restoring['payload']['operation_id'] if restoring else None,before=actual,after=after,financial_fingerprint=context['financial_fingerprint'],identity_evidence=ev,reference_review=context['reference_review'],accepted_changes=sorted(acceptances))
            anchor=Tuition.objects.get(course_id=J.ANCHOR,residency='INTL');audit=TuitionUpdateAudit.objects.create(tuition=anchor,course_identifier=J.ANCHOR,residency='INTL',before={'courses':actual},after={})
            audit.refresh_from_db();body.update(audit_id=audit.pk,audit_created_at=A.clean(audit.created_at));sha=P.digest(body)
            save(root/rel,dict(payload=body,sha256=sha));audit.after=dict(owner=P.OWNER,receipt_path=rel,receipt_sha256=sha,payload=body);audit.save(update_fields=['after'])
            latest=J.journal(root)
            if protection(latest)!=context['protected'] or J.finance(root,latest['audit_ids'])!=context['financial_fingerprint']:raise ValueError('Protected rows changed; rolling back retirement/recovery.')
            inputs_unchanged(root,context['reference_review']);fee_guards()
            report.update(applied=True,database_changes=True,state='retired' if action=='retire' else 'restored',after=after,recovery_receipt=str(root/rel),audit_id=audit.pk,retired_duplicate_count=3 if action=='retire' else 0,pending_bcu_fee_reviews=176 if action=='retire' else 179)
            save(folder/'reconciliation.json',report)
        return report
    except Exception as exc:
        report.update(applied=False,database_changes=False,error=str(exc),state='blocked_or_rolled_back');save(folder/'reconciliation.json',report);raise
