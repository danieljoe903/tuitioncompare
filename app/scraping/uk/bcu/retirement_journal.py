"""Validate append-only DB ownership against sealed local recovery receipts."""
import copy,json,re
from pathlib import Path
from django.conf import settings
from django.db.models import Q
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.scraping.uk.birkbeck import retirement_audit as A
from . import retirement_plan as P
ANCHOR='C_BCU012_RES_02'
def course_rows():return A.clean(list(Course.objects.filter(pk__in=P.P.IDS).order_by('pk').values()))
def audit_query():return TuitionUpdateAudit.objects.filter(after__owner=P.OWNER).order_by('pk')
def receipt_path(root,rel):
    if not re.fullmatch(r'logs/bcu/duplicate-(?:retirement|restoration)-[A-Za-z0-9_-]+/(?:retirement|restore)\.json',rel):raise ValueError('Receipt path is outside the owned recovery folders.')
    return P.safe_path(root,rel)
def read_receipt(root,rel):
    v=json.loads(receipt_path(root,rel).read_text(encoding='utf-8-sig'))
    if set(v)!={'payload','sha256'} or P.digest(v['payload'])!=v['sha256']:raise ValueError('Recovery receipt seal changed.')
    return v
def finance(root,owned_audit_ids=()):
    result={};plan,_=P.load(root)
    for cid in sorted(P.P.IDS):
        ts=Tuition.objects.filter(course_id=cid);tids=list(ts.values_list('pk',flat=True));sources=TuitionSource.objects.filter(tuition_id__in=tids)
        audit=TuitionUpdateAudit.objects.filter(Q(tuition_id__in=tids)|Q(course_identifier=cid)).exclude(pk__in=owned_audit_ids)
        result[cid]=dict(tuition_hash=A.table_hash(ts),source_hash=A.table_hash(sources),history_hash=A.table_hash(audit))
    expected={cid:dict(tuition_hash=f['tuition_hash'],source_hash=f['source_hash'],history_hash=f['all_linked_or_identifier_history_hash']) for x in plan['records'] for cid,f in x['financial_preservation'].items()}
    if result!=expected:raise ValueError('Paired financial/source/history rows changed; no inheritance, deletion or overwrite allowed.')
    if set(Tuition.objects.filter(course_id__in=P.P.IDS).values_list('pk',flat=True))!=set(plan['preserved_tuition_ids']):raise ValueError('The twelve preserved tuition IDs changed.')
    return result
def journal(root=None,check_current=True):
    root=Path(root or settings.BASE_DIR);baseline=P.original(root);retired=P.target(root);state='original';previous=None;rows=baseline;events=[];ids=[];anchor=Tuition.objects.get(course_id=ANCHOR,residency='INTL').pk
    fields={'owner','operation_id','action','proposal_sha256','receipt_path','parent_sha256','restores_operation_id','before','after','financial_fingerprint','identity_evidence','reference_review','audit_id','audit_created_at','accepted_changes'}
    for a in audit_query():
        v=a.after
        if not isinstance(v,dict) or set(v)!={'owner','receipt_path','receipt_sha256','payload'} or v['owner']!=P.OWNER:raise ValueError('Malformed owned retirement audit.')
        seal=read_receipt(root,v['receipt_path']);p=seal['payload']
        if seal['sha256']!=v['receipt_sha256'] or p!=v['payload'] or set(p)!=fields or p['receipt_path']!=v['receipt_path'] or p['owner']!=P.OWNER or p['proposal_sha256']!=P.PINS['proposal.json']:raise ValueError('DB audit and recovery receipt do not agree.')
        if a.course_identifier!=ANCHOR or a.tuition_id!=anchor or a.residency!='INTL' or a.before!={'courses':p['before']}:raise ValueError('Owned retirement audit anchor/before-state changed.')
        if p['audit_id']!=a.pk or p['audit_created_at']!=A.clean(a.created_at):raise ValueError('Owned audit identity/timestamp changed.')
        if not re.fullmatch('[0-9a-f]{32}',p['operation_id']) or p['parent_sha256']!=previous:raise ValueError('Owned recovery chain changed.')
        if p['before']!=rows:raise ValueError('Recovery chain before-state differs from its predecessor.')
        after=p['after']
        if p['action']=='retire':
            if p['accepted_changes']!=['canonical','retirement','subject']:raise ValueError('Retirement acceptance record changed.')
            if state=='retired' or p['restores_operation_id'] is not None or P.semantic(p['before'])!=P.semantic(baseline) or P.semantic(after)!=P.semantic(retired):raise ValueError('Retirement exceeds exact accepted subject/active scope.')
            state='retired'
        elif p['action']=='restore':
            if p['accepted_changes']!=['restore']:raise ValueError('Restore acceptance record changed.')
            if state!='retired' or not events or p['restores_operation_id']!=events[-1]['payload']['operation_id'] or P.semantic(after)!=P.semantic(baseline):raise ValueError('Restoration does not match the current owned retirement.')
            state='restored'
        else:raise ValueError('Unknown recovery action.')
        if len(after)!=6 or {c['course_id'] for c in after}!=P.P.IDS:raise ValueError('Recovery receipt changed six-ID scope.')
        previous=seal['sha256'];rows=after;ids.append(a.pk);events.append(dict(audit_id=a.pk,sha256=seal['sha256'],payload=p))
    if check_current and course_rows()!=rows:raise ValueError('Six course rows differ from their exact owned baseline/post-state.')
    return dict(state=state,events=events,audit_ids=ids,latest=events[-1] if events else None,expected_courses=rows)
def normalize_owned(normalized,current,baseline):
    j=journal()
    if not j['events']:return normalized
    for event in j['events']:
        if event['payload']['financial_fingerprint']!=finance(settings.BASE_DIR,j['audit_ids']):raise ValueError('Owned financial preservation receipt changed.')
    normalized=copy.deepcopy(normalized);originals={c['course_id']:c for c in baseline['courses']}
    normalized['courses']=[copy.deepcopy(originals[c['course_id']]) if c['course_id'] in P.P.IDS else c for c in normalized['courses']]
    normalized['tuition_update_audits']=[a for a in normalized['tuition_update_audits'] if a['id'] not in j['audit_ids']]
    return normalized
