"""Seven exact fees plus a published conditional EU price category, never a personal award."""
import copy
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core import signing
from django.db import connection
from django.db.models import Q
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.scraping.uk.bcu.duplicate_references import readonly
from .guarded7_preparation import IDS,PLAN_SHA256,load_plan
from .mba_retirement import atomic_json,database_binding,load_baseline,load_receipt,db_review,financial_state,expected_after
from .commands.review_cardiff_met_remaining168 import snapshot

OWNER='cardiff_met_september_ug7_eu_v1'
RECEIPT='logs/cardiff-met/september-ug7-eu-import-receipt.json'
SALT='tuitioncompare.cardiff_met.ug7.eu.import.v1'
MONEY_FIELDS=('id','course_id','residency','tuition_fee','scholarship','tuition_deposit','currency','scholarship_source_id')
SOURCE_FIELDS=('academic_year','source_url','source_course_code','source_course_name','fee_basis','student_contribution','published_total','raw_fees')


def clean(value):
    return json.loads(json.dumps(value,default=str))


def digest(value):
    return hashlib.sha256(json.dumps(clean(value),sort_keys=True,separators=(',',':')).encode()).hexdigest()


def require(condition,message):
    if not condition:raise ValueError(message)


def read_receipt(root):
    path=Path(root)/RECEIPT
    if not path.exists():return None
    require(not path.is_symlink(),'Import receipt is a symlink.')
    try:payload=signing.loads(json.loads(path.read_text())['signed_receipt'],salt=SALT)
    except (ValueError,KeyError,signing.BadSignature) as exc:raise ValueError('Import receipt signature is invalid.') from exc
    require(isinstance(payload,dict),'Malformed seven-course receipt payload.')
    require(payload.get('owner')==OWNER and payload.get('plan_sha256')==PLAN_SHA256 and payload.get('database_binding')==database_binding(),'Import receipt database, owner or plan differs.')
    require(payload.get('phase') in ('prepared','applied'),'Unrecognised import receipt phase.')
    return payload


def write_receipt(root,payload):
    atomic_json(Path(root)/RECEIPT,{'signed_receipt':signing.dumps(clean(payload),salt=SALT,compress=True)})


def split_snapshot(state):
    ids={r['id'] for r in state['tuitions'] if r['course_id'] in IDS}
    return {'courses':[r for r in state['courses'] if r['course_id'] not in IDS],
        'tuitions':[r for r in state['tuitions'] if r['course_id'] not in IDS],
        'sources':[r for r in state['sources'] if r['tuition_id'] not in ids],
        'audits':[r for r in state['audits'] if r['tuition_id'] not in ids]}


def check_mba(root):
    base=load_baseline(root)
    require(load_receipt(root,base) and financial_state(db_review()[0])==expected_after(base),
        'The signed MBA retirement or four retained MBA tuition rows changed.')


def before_rows(plan,state):
    rows=[]
    require(len(state['courses'])==209 and sum(r['is_active'] for r in state['courses'])==208,'Cardiff Met inventory differs from 209 total / 208 active.')
    for saved in plan['records']:
        cid=saved['course_id'];current=[r for r in state['courses'] if r['course_id']==cid]
        require(len(current)==1 and current[0]['is_active'],'Missing or inactive candidate: '+cid)
        require(all(current[0].get(k)==v for k,v in saved['before'].items()),'Stored course fields changed: '+cid)
        fees=[r for r in state['tuitions'] if r['course_id']==cid]
        require(len(fees)==2 and {r['residency'] for r in fees}=={'INTL','EU'},'Expected one INTL and one EU tuition row: '+cid)
        feeids={r['id'] for r in fees}
        require(all(r.get('scholarship_source_id') is None for r in fees),'Existing scholarship provenance requires review: '+cid)
        require(all(r['currency']=='GBP' for r in fees),'Review a non-GBP baseline before applying: '+cid)
        require(not any(r['tuition_id'] in feeids for r in state['sources']+state['audits']),'Candidate has existing provenance or audits: '+cid)
        require(not TuitionUpdateAudit.objects.filter(Q(course_identifier=cid)|Q(tuition_id__in=feeids)).exists(),'Candidate has linked or text-identified financial audits: '+cid)
        rows.append({'course_id':cid,'before_course':current[0],'before_tuitions':fees})
    return rows


def after_course(saved,before):
    return {**before,**saved['after']}


def after_fee(before):
    return {**before,'tuition_fee':'16000.00','scholarship':'6210.00' if before['residency']=='EU' else '0.00',
        'tuition_deposit':None,'currency':'GBP','scholarship_source_id':None}


def source_fields(plan,saved,fee,payload):
    eu=fee['residency']=='EU'
    relevant=set(saved['fee_source_urls'])|{plan['funding_source_url'],plan['deposit_source_url']}
    return {'academic_year':'2027/28','source_url':saved['exact_ucas_option']['url'],
        'source_course_code':saved['after']['ucas_cao_code'],'source_course_name':saved['after']['title'],
        'fee_basis':'annual_tuition','student_contribution':None,'published_total':None,
        'raw_fees':{'importer':OWNER,'plan_sha256':PLAN_SHA256,'course_id':saved['course_id'],
            'intake_year':2027,'intake_month':'September','study_mode':'full_time','duration_months':36,
            'delivery':'on_campus','campus':saved['after']['location'],'fee_scope':'entry_year_annual',
            'residency':fee['residency'],'conditional_eu_price_category':eu,
            'scheme_status':'published_conditional_eligible_eu_price' if eu else 'general_international_no_verified_2027_28_deduction',
            'scholarship_is_applicant_award':False,'confirmed_applicant_award_gbp':None,
            'country_scope':plan['funding']['conditional_eu']['country_scope'] if eu else [],
            'conditional_funding':plan['funding'],'deposit':plan['deposit'],
            'reviewed_on':plan['reviewed_on'],'expires_on':plan['expires_on'],
            'source_checks':[c for c in payload['source_checks'] if c['url'] in relevant]}}


def normal_money(fee):
    row=clean(fee)
    for field in ('tuition_fee','scholarship','tuition_deposit'):
        if row.get(field) is not None:row[field]=str(Decimal(str(row[field])).quantize(Decimal('.01')))
    return row


def candidate_snapshot(state):
    tids={r['id'] for r in state['tuitions'] if r['course_id'] in IDS}
    return {'courses':[r for r in state['courses'] if r['course_id'] in IDS],
        'tuitions':[r for r in state['tuitions'] if r['course_id'] in IDS],
        'sources':[r for r in state['sources'] if r['tuition_id'] in tids],
        'audits':[r for r in state['audits'] if r['tuition_id'] in tids]}


def verify_after(root,plan,payload,allow_prepared=False,preserve_others=False):
    require(payload and (allow_prepared or payload['phase']=='applied'),'No applied signed seven-course import receipt.')
    current=snapshot();before=payload['before_snapshot']
    if preserve_others:require(digest(split_snapshot(current))==digest(split_snapshot(before)),'Other Cardiff Met courses, 40 prior fee scopes or MBA history changed.')
    mapped={s['course_id']:s for s in plan['records']}
    for row in payload['rows']:
        cid=row['course_id'];saved=mapped[cid]
        stored=Course.objects.get(pk=cid)
        actual=next(r for r in current['courses'] if r['course_id']==cid)
        require(clean(actual)==clean(after_course(saved,row['before_course'])),'Imported course fields changed: '+cid)
        for previous in row['before_tuitions']:
            target=after_fee(previous);fee=Tuition.objects.get(pk=previous['id'])
            require(normal_money({k:getattr(fee,k) for k in MONEY_FIELDS})==normal_money({k:target[k] for k in MONEY_FIELDS}),'Imported tuition or EU rule changed: '+cid)
            sources=list(TuitionSource.objects.filter(tuition_id=fee.pk))
            require(len(sources)==1,'Missing or duplicate seven-course source: '+cid)
            expected=source_fields(plan,saved,target,payload)
            require(all(clean(getattr(sources[0],k))==clean(v) for k,v in expected.items()),'Seven-course receipt metadata changed: '+cid)
            require(sources[0].checked_at<=timezone.now(),'Future-dated seven-course receipt.')
            audits=list(TuitionUpdateAudit.objects.filter(Q(tuition_id=fee.pk)|Q(course_identifier=cid,residency=fee.residency)))
            require(len(audits)==1 and audits[0].tuition_id==fee.pk and audits[0].course_identifier==cid,'Seven-course audit scope changed: '+cid)
            require(clean(audits[0].before)==clean({'course':row['before_course'],'tuition':previous}) and clean(audits[0].after)==clean({'course':after_course(saved,row['before_course']),'tuition':target}),'Seven-course audit values changed: '+cid)
    require(len([s for s in current['sources'] if s['tuition_id'] in {f['id'] for f in current['tuitions'] if f['course_id'] in IDS}])==14,'Unexpected seven-course source count.')
    if payload.get('after_snapshot_sha256'):require(digest(candidate_snapshot(current))==payload['after_snapshot_sha256'],'The imported database snapshot differs from its signed receipt.')
    check_mba(root)
    return current


def apply_rows(plan,payload):
    for row in payload['rows']:
        cid=row['course_id'];saved=next(s for s in plan['records'] if s['course_id']==cid)
        require(Course.objects.filter(pk=cid,university_id='UK018').update(**saved['after'])==1,'Course update count differs: '+cid)
        for previous in row['before_tuitions']:
            target=after_fee(previous)
            fields={k:target[k] for k in ('tuition_fee','scholarship','tuition_deposit','currency','scholarship_source_id')}
            require(Tuition.objects.filter(pk=previous['id'],course_id=cid,residency=previous['residency']).update(**fields)==1,'Tuition update count differs: '+cid)
            TuitionSource.objects.create(tuition_id=previous['id'],**source_fields(plan,saved,target,payload))
            TuitionUpdateAudit.objects.create(tuition_id=previous['id'],course_identifier=cid,residency=previous['residency'],
                before=clean({'course':row['before_course'],'tuition':previous}),
                after=clean({'course':after_course(saved,row['before_course']),'tuition':target}))


def lock_inventory():
    ids=list(Course.objects.select_for_update().filter(university_id='UK018').order_by('pk').values_list('pk',flat=True))
    tids=list(Tuition.objects.select_for_update().filter(course_id__in=ids).order_by('pk').values_list('pk',flat=True))
    list(TuitionSource.objects.select_for_update().filter(tuition_id__in=tids).order_by('pk'))
    list(TuitionUpdateAudit.objects.select_for_update().filter(tuition_id__in=tids).order_by('pk'))


def augment_audit(root,now,base):
    sources=TuitionSource.objects.filter(tuition__course_id__in=IDS)
    if not sources.exists():return base
    plan=load_plan(root);payload=read_receipt(root)
    verify_after(root,plan,payload,allow_prepared=True)
    require(set(base['other_international_source_course_ids'])==IDS,'Unexpected extra international fee sources in audit.')
    report=copy.deepcopy(base)
    records=[]
    for saved in plan['records']:
        cid=saved['course_id'];fee=Tuition.objects.get(course_id=cid,residency='INTL');src=TuitionSource.objects.get(tuition=fee)
        records.append({'course_id':cid,'title':saved['after']['title'],'is_active':True,
            'tuition_id':fee.pk,'source_id':src.pk,'fee_amount_gbp':fee.tuition_fee,'academic_year':'2027/28',
            'fee_basis':'annual_tuition','fee_source_url':src.source_url,'fee_receipt_checked_at':src.checked_at.isoformat(),
            'application':{'status':'september2027_ucas_route_published_capacity_unconfirmed'},
            'eu_price':{'gross_gbp':'16000.00','conditional_deduction_gbp':'6210.00','conditional_net_gbp':'9790.00','applicant_award_confirmed':False}})
    report['verified_records']+=records
    report['verified_international_fee_receipts']=47
    report['outstanding_records']=[r for r in report['outstanding_records'] if r['course_id'] not in IDS]
    report['outstanding_fee_reviews']=len(report['outstanding_records'])
    active=[r for r in report['outstanding_records'] if r['is_active']]
    report['outstanding_active_fee_reviews']=len(active)
    from collections import Counter
    report['outstanding_active_reason_counts']=dict(Counter(r['review_category'] for r in active))
    report['other_international_source_course_ids']=[]
    report['receipt_counts']['september_ug7_eu']=7
    require(len(active)==161,'Expected 161 remaining active fee reviews.')
    return report
