"""Six owned one-year PGT fees; quotes require exact current offer/application scope."""
import copy,hashlib,json,re
from datetime import date,timedelta
from decimal import Decimal,InvalidOperation
from pathlib import Path
from urllib.parse import urlparse
from django.conf import settings
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.scraping.uk.birkbeck import retirement_audit as A
from . import review126 as N
OWNER='newman_january6_v1'
REL='data/universities/uk/newman/guarded6'
PLAN_SHA='07626918153dc473f1c7d99d44a0f15b530182e20d44cf00211af27ff6b33377'
IDS=N.PGT_IDS
_cache=None
_stamp=None

def plan():
    global _cache,_stamp
    p=Path(settings.BASE_DIR)/REL/'plan.json';paths=[p]+[Path(settings.BASE_DIR)/N.REL/name for name in N.PINS]
    stamp=tuple((str(x),x.stat().st_mtime_ns,x.stat().st_ctime_ns,x.stat().st_size,x.is_symlink()) for x in paths)
    if _cache is not None and stamp==_stamp:return _cache
    raw=p.read_bytes()
    if p.is_symlink() or hashlib.sha256(raw).hexdigest()!=PLAN_SHA:raise ValueError('Newman guarded plan changed.')
    v=json.loads(raw);N.load_review(settings.BASE_DIR)
    if len(v['records'])!=6 or {x['course_id'] for x in v['records']}!=IDS:raise ValueError('Expected exact six January PGT scopes.')
    _cache=v;_stamp=stamp
    return v
def manifest():return {r['course_id']:r for r in plan()['records']}
def money(v):
    d=Decimal(str(v))
    if not d.is_finite():raise ValueError('Non-finite money.')
    if d!=d.quantize(Decimal('.01')):raise ValueError('Unsupported sub-cent amount; no rounding allowed.')
    return format(d.quantize(Decimal('.01')),'.2f')
def expected_course(r):return {k:v for k,v in r['after_course'].items() if k not in {'created_at','updated_at'}}
def source_defaults(r,ev):
    raw=dict(importer=OWNER,verified=True,plan_sha256=PLAN_SHA,course_id=r['course_id'],amount='13500.00',currency='GBP',academic_year='2026/27',qualification=r['qualification'],study_mode='full_time',duration_months=12,intake_month='January',intake_year=2027,intake_start=r['intake_start'],fee_basis='full_time_course_fee',comparison_period='programme_total',delivery='offer_confirmation_required',location_not_independently_verified=True,automatic_award_policy='5500.00',award_requires_confirmed_scope=True,numeric_deposit_inferred=False,funding_file=N.REL+'/funding-review.json',evidence=ev)
    return dict(academic_year='2026/27',source_url=r['course_url'],source_course_code=r['portal_selection']['code'],source_course_name=r['portal_selection']['title'],fee_basis='full_time_course_fee',student_contribution=None,published_total=None,raw_fees=raw)
def evidence_error(ev,today=None):
    now=today or N.today_local()
    try:
        p=plan();checked=date.fromisoformat(ev['checked_on']);expires=date.fromisoformat(ev['expires_on']);cutoff=date.fromisoformat(p['cutoff'])
        if ev['plan_sha256']!=PLAN_SHA or set(ev['sources'])!=set(p['sources']) or expires!=min(checked+timedelta(days=14),cutoff):return 'Receipt evidence scope/expiry changed.'
        dates=[]
        for k,s in p['sources'].items():
            x=ev['sources'][k];day=date.fromisoformat(x['checked_on']);dates.append(day)
            if x['url']!=s['url'] or x['final_url']!=s['final_url'] or x['facts_sha256']!=N.digest(s['facts']) or not re.fullmatch('[0-9a-f]{64}',x['sha256']):return 'Official source receipt binding changed.'
            if x['method']=='reviewed_fact_snapshot_after_http_failure':
                if day.isoformat()!=s['checked_on'] or x['sha256']!=s['raw_sha256']:return 'Fallback changed the captured date or evidence.'
            elif x['method']!='live_http_validated':return 'Unknown source verification method.'
        if checked!=min(dates) or max(dates)>now or not checked<=now<=expires:return 'Newman fee evidence expired or future-dated.'
        if now>=cutoff:return 'January deposits/conditions cutoff reached; current continuation is not confirmed.'
    except (KeyError,ValueError,TypeError,OSError):return 'Invalid Newman exact-scope evidence.'
    return None
def fee_error(t,src,today=None):
    try:
        r=manifest().get(str(t.course_id))
        if not r:return 'Newman route remains under review.'
        if any(getattr(t.course,k)!=v for k,v in expected_course(r).items()):return 'Course identity/intake/duration/site record changed.'
        if t.residency!='INTL' or t.currency!='GBP' or money(t.tuition_fee)!='13500.00' or money(t.scholarship)!='0.00' or t.tuition_deposit is not None or t.scholarship_source_id is not None or src is None:return 'Fee or inherited funding differs from the owned scope.'
        want=source_defaults(r,{})
        if any(getattr(src,k)!=v for k,v in want.items() if k!='raw_fees'):return 'Fee provenance changed.'
        raw=src.raw_fees
        if not isinstance(raw,dict) or set(raw)!=set(want['raw_fees']) or any(raw[k]!=v for k,v in want['raw_fees'].items() if k!='evidence'):return 'Newman receipt/funding scope changed.'
        return evidence_error(raw.get('evidence'),today)
    except (KeyError,ValueError,TypeError,OSError,AttributeError,InvalidOperation):return 'Newman fee receipt needs recheck.'
def state(r,t,src):
    return A.clean(dict(course={k:getattr(t.course,k) for k in expected_course(r)},tuition_fee=money(t.tuition_fee),scholarship=money(t.scholarship),tuition_deposit=None if t.tuition_deposit is None else money(t.tuition_deposit),currency=t.currency,scholarship_source_id=t.scholarship_source_id,source={k:getattr(src,k) for k in source_defaults(r,{})} if src else None))
def wanted(r,ev):return dict(course=expected_course(r),tuition_fee='13500.00',scholarship='0.00',tuition_deposit=None,currency='GBP',scholarship_source_id=None,source=source_defaults(r,ev))
def semantic(v):
    v=copy.deepcopy(v)
    if v.get('source'):v['source']['raw_fees'].pop('evidence',None)
    return v
def owned_ids():return set(TuitionSource.objects.filter(tuition__course_id__in=IDS,raw_fees__importer=OWNER).values_list('tuition__course_id',flat=True))
def normalise_owned(current,baseline):
    normalized=copy.deepcopy(current);owned=set();specs=manifest();oldcourses={c['course_id']:c for c in baseline['courses']};oldts={t['id']:t for t in baseline['tuitions']};tids=set()
    for cid,r in specs.items():
        t=Tuition.objects.select_related('course').get(course_id=cid,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first()
        if src is None:continue
        if not isinstance(src.raw_fees,dict) or src.raw_fees.get('importer')!=OWNER:raise ValueError('Newman provenance belongs to another workflow.')
        checked=date.fromisoformat(src.raw_fees['evidence']['checked_on'])
        if checked>N.today_local() or fee_error(t,src,today=checked):raise ValueError('Owned Newman scope or original receipt changed.')
        if A.clean(t.course.created_at)!=oldcourses[cid]['created_at']:raise ValueError('Owned course creation history changed.')
        owned.add(cid);tids.add(t.pk)
    if len(owned) not in {0,6}:raise ValueError('Partial Newman batch ownership; no automatic repair.')
    normalized['courses']=[copy.deepcopy(oldcourses[c['course_id']]) if c['course_id'] in owned else c for c in normalized['courses']]
    normalized['tuitions']=[copy.deepcopy(oldts[t['id']]) if t['id'] in tids else t for t in normalized['tuitions']]
    normalized['sources']=[s for s in normalized['sources'] if s['tuition_id'] not in tids]
    kept=[];audited=set()
    for a in normalized['tuition_update_audits']:
        cid=a['course_identifier'];is_owned=cid in owned and a['residency']=='INTL' and a.get('tuition_id') in tids and a.get('after',{}).get('source',{}).get('raw_fees',{}).get('importer')==OWNER
        if is_owned:
            r=specs[cid];old=next(x for x in baseline['tuitions'] if x['id']==a['tuition_id'])
            before=dict(course={k:v for k,v in oldcourses[cid].items() if k not in {'created_at','updated_at'}},tuition_fee=money(old['tuition_fee']),scholarship=money(old['scholarship']),tuition_deposit=None if old['tuition_deposit'] is None else money(old['tuition_deposit']),currency=old['currency'],scholarship_source_id=old['scholarship_source_id'],source=None)
            if cid in audited or semantic(a['after'])!=semantic(wanted(r,{})) or a['before']!=before:raise ValueError('Owned import recovery/audit history changed.')
            audited.add(cid)
        else:kept.append(a)
    if audited!=owned:raise ValueError('Owned Newman audit history missing.')
    normalized['tuition_update_audits']=kept
    return normalized

def fresh(a,prefix,today):
    try:
        start=date.fromisoformat(a[prefix+'_verified_on']);end=date.fromisoformat(a[prefix+'_valid_until']);return start<=today<=end and 0<=(end-start).days<=14
    except (KeyError,ValueError,TypeError):return False
def official(url):
    try:return urlparse(url).scheme=='https' and urlparse(url).hostname in {'newman.ac.uk','www.newman.ac.uk','my.newman.ac.uk'}
    except (ValueError,TypeError):return False
def saved_answers(request,r):
    all_=getattr(request,'session',{}).get('scholarship_eligibility',{});entry=all_.get('UK013',{}).get(r['course_id'],{}) if isinstance(all_,dict) and isinstance(all_.get('UK013',{}),dict) else {}
    expected=dict(academic_year='2026/27',currency='GBP',study_mode='full_time',comparison_period='programme_total',qualification=r['qualification'],duration_months=12,intake_year=2027,intake_month='January',intake_start=r['intake_start'])
    return entry['answers'] if isinstance(entry,dict) and all(entry.get(k)==v for k,v in expected.items()) and isinstance(entry.get('answers'),dict) else {}
def selection_error(request,r,a,today=None):
    now=today or N.today_local()
    if now>=date(2026,11,30):return 'The published January deposits/conditions cutoff has been reached; recheck continuation.'
    if request.GET.get('comparison_basis','annual')!='programme_total':return 'Select the exact one-year full-time programme fee; no annualisation inferred.'
    expected=dict(academic_year='2026/27',intake_year='2027',start_year='2027',intake_month='January',start_month='January',intake_start=r['intake_start'],study_mode='full_time',qualification=r['qualification'],duration_months='12',duration='1 Year',work_placement='false')
    for k,v in expected.items():
        if k in request.GET and str(request.GET[k]).strip().casefold()!=v.casefold():return 'Select the exact Newman '+k.replace('_',' ')+': '+v+'.'
    required=['exact_offer_scope_confirmed','application_route_open_confirmed','remaining_capacity_confirmed','offer_conditions_deadline_confirmed','delivery_and_site_confirmed','international_fee_status_confirmed','full_time_offer_confirmed','academic_year_confirmed','full_course_fee_period_confirmed']
    if not fresh(a,'scope',now) or any(a.get(k) is not True for k in required) or not official(a.get('offer_source_url')) or not str(a.get('offer_reference','')).strip():return 'Confirm the current exact offer/application/delivery scope on the Scholarship page.'
    if a.get('confirmed_location')!=r['after_course']['location'] or a.get('confirmed_delivery') not in {'on_campus','blended_with_campus_attendance'}:return 'Exact offer site and campus attendance/delivery need confirmation; no online scope inferred.'
    if request.GET.get('delivery',a['confirmed_delivery'])!=a['confirmed_delivery'] or request.GET.get('campus',a['confirmed_location'])!=a['confirmed_location']:return 'Requested delivery/site differs from the confirmed offer.'
    if not str(a.get('applying_from_country','')).strip() or not isinstance(a.get('requires_student_visa'),bool):return 'Confirm applicant country and current sponsorship/right-to-study scope.'
    if a['requires_student_visa'] and a['applying_from_country'].strip().casefold() in {'cameroon','sudan','myanmar','afghanistan'}:return 'The current university sponsorship notice restricts this applicant scope; seek official confirmation.'
    return None
def award(a):return Decimal('5500') if a.get('other_funding_present') is False and a.get('automatic_excellence_offer_conflict') is not True else Decimal('0')
def deposit(a,net,today=None):
    now=today or N.today_local();result=dict(available=False,amount=None,deadline=None,included_in_tuition=True,is_estimate=False,rule='confirmed_offer_remaining_balance',note='Confirm the actual offer deposit, deadline, credited payments and any gross/net basis conflict; enrolment50% is not a universal CAS quote.')
    needed=['deposit_balance_confirmed','credited_payments_confirmed','deposit_deadline_confirmed','deposit_conflicts_resolved']
    try:
        amount=Decimal(str(a['confirmed_remaining_deposit_balance']));due=date.fromisoformat(a['confirmed_deposit_deadline']);basis=a['deposit_fee_basis'];ceiling=Decimal('13500') if basis=='gross' else net if basis=='net' else Decimal('0')
        if all(a.get(k) is True for k in needed) and fresh(a,'deposit',now) and official(a.get('deposit_source_url')) and str(a.get('deposit_offer_reference','')).strip() and amount.is_finite() and amount==amount.quantize(Decimal('.01')) and 0<amount<=ceiling and now<=due<=date(2026,11,30):result.update(available=True,amount=float(amount),deadline=due.isoformat())
    except (ValueError,TypeError,KeyError,InvalidOperation):pass
    return result
def comparison_result(course,request,unavailable,*,public_catalogue=False):
    try:
        r=manifest().get(str(course.pk))
        if not r:return unavailable('Newman exact course/intake and funding remain under review; no legacy monetary quote authorised.')
        rows=[t for t in course.tuitions.all() if t.residency=='INTL']
        if len(rows)!=1:return unavailable('A unique Newman international tuition row is required.')
        t=rows[0];src=TuitionSource.objects.filter(tuition=t).first()
        checked_date = None
        if public_catalogue and src and isinstance(src.raw_fees, dict):
            checked_on = src.raw_fees.get('evidence', {}).get('checked_on')
            if checked_on:
                checked_date = date.fromisoformat(checked_on)
        reason=fee_error(t,src,today=checked_date)
        if reason:return unavailable(reason)
        if public_catalogue:
            gross=Decimal('13500.00');row=unavailable('')
            note='Verified 2026/27 programme tuition for the January 2027 route. The application/offer window, delivery site and applicant eligibility need confirmation; no scholarship or deposit is inferred.'
            row.update(fee_available=True,fee_verified=True,fee_verification_status='verified',fee_label='One-year full-time international programme fee',academic_year='2026/27',currency='GBP',tuition_fee=float(gross),scholarship=0.0,net_tuition=float(gross),tuition_deposit=None,deposit_calculation=dict(available=False,amount=None,deadline=None,note='Confirm any deposit amount and deadline in the individual offer.'),scholarship_calculation=dict(gross=float(gross),discount=0.0,net=float(gross),eligibility_location='scholarship_page',notes=['No applicant-specific award was confirmed; no deduction was made.']),scholarship_info='No applicant-specific award confirmed. Visit the scholarship page for eligibility and confirmation.',eligibility_questions={'scholarship':[],'deposit':[]},qualification=r['qualification'],duration_months=12,study_mode='full_time',delivery='offer_confirmation_required',campus=course.location,fee_basis='full_time_course_fee',comparison_period='programme_total',intake_year=2027,intake_month='January',intake_start=r['intake_start'],fee_source_url=r['course_url'],intake_status='application_availability_needs_recheck',fee_note=note,evidence_expires_on=src.raw_fees['evidence']['expires_on'])
            return row
        a=saved_answers(request,r);reason=selection_error(request,r,a)
        if reason:return unavailable(reason)
        gross=Decimal('13500');discount=award(a);net=gross-discount;dep=deposit(a,net);row=unavailable('')
        row.update(fee_available=True,fee_verified=True,fee_verification_status='verified',fee_label='One-year full-time international PGT course fee',academic_year='2026/27',currency='GBP',tuition_fee=float(gross),scholarship=float(discount),net_tuition=float(net),tuition_deposit=dep['amount'],deposit_calculation=dep,scholarship_calculation=dict(gross=float(gross),discount=float(discount),net=float(net),rule='automatic_excellence_2026_27' if discount else 'funding_conflict_or_overlap_confirmation_pending',eligibility_location='scholarship_page'),eligibility_questions={'scholarship':[],'deposit':[]},qualification=r['qualification'],duration_months=12,study_mode='full_time',delivery=a['confirmed_delivery'],campus=a['confirmed_location'],fee_basis='full_time_course_fee',comparison_period='programme_total',intake_year=2027,intake_month='January',intake_start=r['intake_start'],fee_source_url=r['course_url'],eligible_for_current_comparison=True,deposits_and_conditions_due='2026-11-30',application_submission_deadline=None,evidence_expires_on=src.raw_fees['evidence']['expires_on'],fee_note='Exact current offer/capacity and site confirmed. Public November date concerns deposits/conditions, not a verified separate application-submission cutoff. No annualisation or inherited award/deposit.')
        return row
    except (KeyError,ValueError,TypeError,OSError,AttributeError,InvalidOperation):return unavailable('Newman exact-scope evidence or applicant confirmation needs recheck.')
