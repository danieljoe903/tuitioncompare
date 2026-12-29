"""Signed, exact-scope ownership for the May 2027 Computer Science fee."""
import copy
import json
from decimal import Decimal
from pathlib import Path
from django.core import signing
from django.db.models import Q
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from .guarded7_eu_import import clean,digest,normal_money,check_mba,lock_inventory,MONEY_FIELDS
from .mba_retirement import atomic_json,database_binding
from .may3_review import load_review,require
from .may_acs_preparation import load_plan,PLAN_SHA256,FEE,UCAS
from .may_acs_import_rules import CID,OWNER,after_fee
from .commands.review_cardiff_met_remaining168 import snapshot

RECEIPT='logs/cardiff-met/may-acs-import-receipt.json'
SALT='tuitioncompare.cardiff_met.may_acs.import.v1'


def read_receipt(root):
    root=Path(root).resolve();p=root/RECEIPT
    if not p.exists():
        require(not p.is_symlink(),'May import receipt is a symlink.')
        return None
    require(not p.is_symlink() and root in p.resolve().parents,'May import receipt path differs.')
    try:payload=signing.loads(json.loads(p.read_text())['signed_receipt'],salt=SALT)
    except (ValueError,KeyError,signing.BadSignature) as exc:raise ValueError('The May import receipt signature is invalid.') from exc
    require(isinstance(payload,dict) and payload.get('owner')==OWNER and payload.get('course_id')==CID
        and payload.get('plan_sha256')==PLAN_SHA256 and payload.get('database_binding')==database_binding(),
        'The May receipt owner, course, plan or database differs.')
    require(payload.get('phase') in {'prepared','applied'},'The May receipt phase differs.')
    return payload


def write_receipt(root,payload):
    atomic_json(Path(root)/RECEIPT,{'signed_receipt':signing.dumps(clean(payload),salt=SALT,compress=True)})


def candidate_snapshot(state):
    tids={r['id'] for r in state['tuitions'] if r['course_id']==CID}
    return {'courses':[r for r in state['courses'] if r['course_id']==CID],
        'tuitions':[r for r in state['tuitions'] if r['course_id']==CID],
        'sources':[r for r in state['sources'] if r['tuition_id'] in tids],
        'audits':[r for r in state['audits'] if r['tuition_id'] in tids]}


def other_snapshot(state):
    scoped=candidate_snapshot(state)
    return {k:[r for r in state[k] if r not in scoped[k]] for k in state}


def before_rows(plan,state):
    course=[r for r in state['courses'] if r['course_id']==CID]
    require(len(course)==1 and course[0]['is_active'] and course[0]['university_id']=='UK018','May course missing or inactive.')
    require(all(course[0].get(k)==v for k,v in plan['before'].items()),'The May course before-state changed.')
    fees=[r for r in state['tuitions'] if r['course_id']==CID and r['residency'] in ('INTL','EU')]
    require(len([r for r in fees if r['residency']=='INTL'])==1 and len({r['residency'] for r in fees})==len(fees),
        'Expected unique existing international/EU tuition rows.')
    ids={r['id'] for r in fees}
    require(all(r['currency']=='GBP' and r.get('scholarship_source_id') is None for r in fees),'May baseline currency or scholarship provenance changed.')
    require(not any(r['tuition_id'] in ids for r in state['sources']+state['audits']),'May candidate has existing fee provenance or audits.')
    require(not TuitionUpdateAudit.objects.filter(Q(course_identifier=CID)|Q(tuition_id__in=ids)).exists(),'May candidate has identified financial audit history.')
    return {'before_course':course[0],'before_tuitions':fees}


def source_fields(plan,fee,payload):
    return {'academic_year':'2026/27','source_url':FEE,'source_course_code':CID,
        'source_course_name':plan['after']['title'],'fee_basis':'full_time_course_fee',
        'student_contribution':None,'published_total':'17600.00',
        'raw_fees':{'importer':OWNER,'verified':True,'plan_sha256':PLAN_SHA256,'course_id':CID,
            'academic_year':'2026/27','currency':'GBP','source_fee_category':'International',
            'course_fee':'17600.00','course_url':plan['after']['course_url'],'exact_ucas_option_url':UCAS,
            'intake_year':2027,'intake_month':'May','duration_months':12,'study_mode':'full_time',
            'campus':'Llandaff Campus','residency':fee['residency'],'comparison_period':'programme_total',
            'automatic_scholarship_deduction_gbp':'0.00','scholarship_is_applicant_award':False,
            'conditional_funding':plan['funding'],'funding_eligibility':plan['funding_eligibility'],
            'scholarship_page_questions':plan['scholarship_page_questions'],
            'confirmed_applicant_award_gbp':None,'deposit':plan['deposit'],
            'application_status':'unconfirmed','application_open_confirmed':False,'capacity_confirmed':False,
            'reviewed_on':plan['reviewed_on'],'expires_on':plan['expires_on'],'source_checks':payload['source_checks']}}


def after_course(plan,payload):return {**payload['rows']['before_course'],**plan['after']}


def verify_after(root,plan,payload,allow_prepared=False,preserve_others=False):
    require(payload and (allow_prepared or payload['phase']=='applied'),'No applied signed May fee receipt.')
    current=snapshot();previous=payload['before_snapshot']
    require(len(current['courses'])==209 and sum(r['is_active'] for r in current['courses'])==208,'May inventory differs from 209 total/208 active.')
    if preserve_others:require(digest(other_snapshot(current))==digest(other_snapshot(previous)),'Other Cardiff Met records or prior47 fee history changed.')
    actual=[r for r in current['courses'] if r['course_id']==CID]
    require(len(actual)==1 and clean(actual[0])==clean(after_course(plan,payload)),'The imported May course changed.')
    targets=payload['rows']['before_tuitions'];ids={r['id'] for r in targets}
    require(len(ids)==len(targets) and len([r for r in targets if r['residency']=='INTL'])==1
        and {r['course_id'] for r in targets}=={CID},'The signed May tuition scope differs.')
    before_fees=[r for r in previous['tuitions'] if r['course_id']==CID]
    expected_fees=[after_fee(r) if r['id'] in ids else r for r in before_fees]
    actual_fees=[r for r in current['tuitions'] if r['course_id']==CID]
    require([normal_money(r) for r in actual_fees]==[normal_money(r) for r in expected_fees],'May imported tuition or other residency row changed.')
    for old in targets:
        fee=Tuition.objects.get(pk=old['id']);sources=list(TuitionSource.objects.filter(tuition_id=fee.pk))
        require(len(sources)==1,'Missing/duplicate May fee source.')
        expected=source_fields(plan,after_fee(old),payload)
        for key,value in expected.items():
            actual_value=getattr(sources[0],key)
            require((Decimal(str(actual_value))==Decimal(str(value)) if key=='published_total' else clean(actual_value)==clean(value)),
                'May fee receipt metadata changed: '+key)
        require(sources[0].checked_at<=timezone.now(),'A May fee source is future-dated.')
        audits=list(TuitionUpdateAudit.objects.filter(Q(tuition_id=fee.pk)|Q(course_identifier=CID,residency=old['residency'])))
        require(len(audits)==1 and audits[0].tuition_id==fee.pk and audits[0].course_identifier==CID,'May fee audit scope differs.')
        require(clean(audits[0].before)==clean({'course':payload['rows']['before_course'],'tuition':old})
            and clean(audits[0].after)==clean({'course':after_course(plan,payload),'tuition':after_fee(old)}),'May fee audit values changed.')
    require(set(TuitionUpdateAudit.objects.filter(course_identifier=CID).values_list('tuition_id',flat=True))==ids,'Extra May identified audit history.')
    for key in ('sources','audits'):
        before_other=[r for r in candidate_snapshot(previous)[key] if r['tuition_id'] not in ids]
        after_other=[r for r in candidate_snapshot(current)[key] if r['tuition_id'] not in ids]
        require(clean(before_other)==clean(after_other),'Other May residency history changed.')
    if payload.get('after_snapshot_sha256'):
        require(digest(candidate_snapshot(current))==payload['after_snapshot_sha256'],'The May state differs from its signed receipt.')
    check_mba(root)
    return current


def apply_rows(plan,payload):
    require(Course.objects.filter(pk=CID,university_id='UK018').update(**plan['after'])==1,'May course update count differs.')
    for old in payload['rows']['before_tuitions']:
        target=after_fee(old)
        fields={k:target[k] for k in ('tuition_fee','scholarship','tuition_deposit','currency','scholarship_source_id')}
        require(Tuition.objects.filter(pk=old['id'],course_id=CID,residency=old['residency']).update(**fields)==1,'May tuition update count differs.')
        TuitionSource.objects.create(tuition_id=old['id'],**source_fields(plan,target,payload))
        TuitionUpdateAudit.objects.create(tuition_id=old['id'],course_identifier=CID,residency=old['residency'],
            before=clean({'course':payload['rows']['before_course'],'tuition':old}),
            after=clean({'course':after_course(plan,payload),'tuition':target}))


def augment_audit(root,now,prior40):
    from .guarded7_eu_import import augment_audit as prior47_audit
    owned=TuitionSource.objects.filter(tuition__course_id=CID).exists()
    payload=read_receipt(root)
    if not owned:
        require(not payload or payload['phase']=='prepared','An applied May receipt has lost its source rows.')
        return prior47_audit(root,now,prior40)
    plan=load_plan(root,load_review(root))
    verify_after(root,plan,payload,allow_prepared=True)
    base=copy.deepcopy(prior40)
    require(CID in base['other_international_source_course_ids'],'The May international source is absent from the audit.')
    base['other_international_source_course_ids']=[c for c in base['other_international_source_course_ids'] if c!=CID]
    result=prior47_audit(root,now,base)
    require(result['verified_international_fee_receipts']==47 and result['outstanding_active_fee_reviews']==161,'Prior47 audit partition changed.')
    fee=Tuition.objects.get(course_id=CID,residency='INTL');src=TuitionSource.objects.get(tuition=fee)
    result['verified_records'].append({'course_id':CID,'title':plan['after']['title'],'is_active':True,
        'tuition_id':fee.pk,'source_id':src.pk,'fee_amount_gbp':fee.tuition_fee,'academic_year':'2026/27',
        'fee_basis':'full_time_course_fee','fee_source_url':FEE,'fee_receipt_checked_at':src.checked_at.isoformat(),
        'application':{'status':'unconfirmed','application_open_confirmed':False,'capacity_confirmed':False}})
    result['outstanding_records']=[r for r in result['outstanding_records'] if r['course_id']!=CID]
    result['verified_international_fee_receipts']=48
    result['outstanding_fee_reviews']=len(result['outstanding_records'])
    active=[r for r in result['outstanding_records'] if r['is_active']]
    require(len(active)==160,'Expected160 active pending fee reviews.')
    result['outstanding_active_fee_reviews']=len(active)
    from collections import Counter
    result['outstanding_active_reason_counts']=dict(Counter(r['review_category'] for r in active))
    result['receipt_counts']['may_acs']=1
    return result
