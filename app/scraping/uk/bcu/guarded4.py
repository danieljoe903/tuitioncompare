"""Four owned annual January fee scopes. Every unknown/expired scope stays quote-free."""
import hashlib,json,re
from datetime import date,timedelta
from decimal import Decimal,InvalidOperation
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
from django.conf import settings
from django.utils import timezone
from . import january4 as J
OWNER='bcu_guarded_january4_v1'
IDS=frozenset({'C_UK012_116','C_UK012_119','C_UK012_123','C_UK012_124'})
def today_local():return timezone.now().astimezone(ZoneInfo('Africa/Lagos')).date()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def money(v):
    n=Decimal(str(v))
    if not n.is_finite():raise ValueError('Non-finite money.')
    return str(n.quantize(Decimal('.01')))
_review_cached=None
_review_stamp=None
def _stamp(root,r):
    paths=[root/J.REL/'review.json',root/J.REL/'funding-review.json']
    if r:
        paths += [root/J.REL/v[f] for v in r['sources'].values() for f in ['file','text_file','ocr_text_file'] if f in v]
    result=[]
    for p in paths:
        st=p.stat();result.append((str(p.resolve()),st.st_mtime_ns,st.st_ctime_ns,st.st_size,st.st_ino,p.is_symlink()))
    return tuple(result)
def review():
    global _review_cached,_review_stamp
    root=Path(settings.BASE_DIR)
    if _review_cached is not None and _stamp(root,_review_cached[0])==_review_stamp:return _review_cached
    loaded=J.load_review(root);stamp=_stamp(root,loaded[0])
    validated=J.load_review(root)
    if _stamp(root,validated[0])!=stamp:raise ValueError('BCU evidence files changed during validation.')
    _review_cached=validated;_review_stamp=stamp
    return validated
def manifest():return {s['course_id']:s for s in review()[0]['records']}
def expected_course(s):return {**{k:v for k,v in s['original_course'].items() if k not in {'created_at','updated_at'}},**s['proposed_course_changes']}
def required_sources(r):return {k:v for k,v in r['sources'].items() if not '/Download/' in v['url']}
def source_defaults(s,ev):
    raw=dict(importer=OWNER,verified=True,course_id=s['course_id'],proposal_sha256=digest(s),funding_sha256=review()[0]['funding_review_sha256'],funding_file=J.REL+'/funding-review.json',qualification='MSc',amount=s['amount'],currency='GBP',academic_year='2026/27',intake_month='January',intake_year=2027,study_mode='full_time',delivery='on_campus',duration_months=12,study_year=1,fee_basis='annual_tuition',comparison_period='annual',continuing_year_fees_guaranteed=False,course_total_verified=False,applicant_award_verified=False,deposit_quote_verified=False,evidence=ev)
    return dict(academic_year='2026/27',source_url=s['source_url'],source_course_code=s['application_form']['hidden_fields']['mcr'],source_course_name=s['source_heading'],fee_basis='annual_tuition',student_contribution=None,published_total=None,raw_fees=raw)
def evidence_error(s,ev,today=None):
    now=today or today_local()
    try:
        r,_=review();required=required_sources(r)
        if not isinstance(ev,dict) or ev.get('proposal_sha256')!=digest(s):return 'BCU proposal receipt changed.'
        checked=date.fromisoformat(ev['checked_on']);expires=date.fromisoformat(ev['expires_on'])
        if expires!=checked+timedelta(days=r['evidence_max_age_days']):return 'BCU receipt expiry scope changed.'
        if set(ev['sources'])!=set(required):return 'BCU exact source dependencies changed.'
        dates=[]
        for k,src in required.items():
            x=ev['sources'][k];d=date.fromisoformat(x['checked_on']);dates.append(d)
            if x['url']!=src['url'] or not re.fullmatch('[0-9a-f]{64}',x.get('sha256','')):return 'BCU source receipt changed.'
            if x['method']=='reviewed_capture_after_http_failure':
                if d.isoformat()!=r['assessment_date'] or x['sha256']!=src['sha256']:return 'BCU reviewed source/date changed.'
            elif x['method']!='live_http_validated':return 'BCU receipt source method unknown.'
        if checked!=min(dates) or any(d>now for d in dates):return 'BCU receipt check dates invalid.'
        if not checked<=now<=expires:return 'BCU exact fee/application evidence expired or is future-dated; recheck sources.'
        if now>=date(2027,1,1):return 'January intake start month reached; no continued application scope confirmed.'
    except (OSError,ValueError,KeyError,TypeError):return 'BCU receipt evidence unavailable or invalid.'
    return None

def fee_error(t,source,today=None):
    try:
        s=manifest().get(str(t.course_id))
        if not s:return 'BCU exact route remains under review; no legacy quote is authorised.'
        if any(getattr(t.course,k,None)!=v for k,v in expected_course(s).items()):return 'BCU course identity/intake/duration/placement scope changed.'
        if t.residency!='INTL' or t.currency!='GBP' or money(t.tuition_fee)!=s['amount'] or money(t.scholarship)!='0.00' or t.tuition_deposit is not None or t.scholarship_source_id is not None or source is None:return 'BCU tuition or inherited funding differs from the owned proposal.'
        want=source_defaults(s,{})
        if any(getattr(source,k,None)!=v for k,v in want.items() if k!='raw_fees'):return 'BCU provenance scope changed.'
        raw=source.raw_fees
        if not isinstance(raw,dict) or set(raw)!=set(want['raw_fees']) or any(raw.get(k)!=v for k,v in want['raw_fees'].items() if k!='evidence'):return 'BCU fee/funding receipt changed.'
        return evidence_error(s,raw.get('evidence'),today)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,InvalidOperation):return 'BCU reviewed evidence needs review.'

def saved_answers(request,s):
    root=getattr(request,'session',{}).get('scholarship_eligibility',{})
    uni=root.get('UK012',{}) if isinstance(root,dict) else {};entry=uni.get(s['course_id'],{}) if isinstance(uni,dict) else {}
    scope=dict(academic_year='2026/27',currency='GBP',study_mode='full_time',delivery='on_campus',intake_year=2027,intake_month='January',comparison_period='annual',study_year=1,qualification='MSc',duration_months=12)
    if not isinstance(entry,dict) or any(entry.get(k)!=v for k,v in scope.items()) or not isinstance(entry.get('answers'),dict):return {}
    return entry['answers']
def fresh(a,prefix,today):
    try:
        checked=date.fromisoformat(a[prefix+'_verified_on']);expires=date.fromisoformat(a[prefix+'_valid_until'])
        return checked<=today<=expires and 0<=(expires-checked).days<=14
    except (ValueError,TypeError,KeyError):return False
def deadline_group(a):
    if a.get('application_domicile_confirmed') is not True or a.get('application_route_confirmed') is not True:return None
    country=str(a.get('domicile_country','')).strip().casefold()
    if not country:return None
    if country in {'sri lanka','sri_lanka'}:return 'Sri_Lanka'
    if country in {'pakistan','bangladesh'}:return 'Pakistan_and_Bangladesh'
    if country in {'ghana','india','iran','nepal','nigeria','sierra leone','somalia'}:return 'Ghana_India_Iran_Nepal_Nigeria_Sierra_Leone_Somalia'
    if a.get('other_country_category_confirmed') is not True:return None
    return 'all_other_countries'
def selection_error(request,s,a,ev,today=None):
    now=today or today_local();r,_=review()
    expected=dict(academic_year='2026/27',intake_year='2027',start_year='2027',intake_month='January',start_month='January',study_mode='full_time',delivery='on_campus',study_year='1',comparison_basis='annual',qualification='MSc',duration_months='12',duration=s['original_course']['duration'],work_placement='false',campus=s['original_course']['location'])
    for k,v in expected.items():
        if k in request.GET and request.GET[k].strip().casefold()!=v.casefold():return 'Select the exact BCU '+k.replace('_',' ')+': '+v+'.'
    if not fresh(a,'application_scope',now):return 'Confirm current applicant domicile and exact January application scope on the Scholarship page.'
    group=deadline_group(a)
    if group is None:return 'Applicant domicile deadline category requires confirmation; no default 4 December deadline.'
    if group=='Sri_Lanka':return 'BCU currently restricts applications from Sri Lanka.'
    deadline=date.fromisoformat(r['application_windows'][group]['applications_close'])
    if now>deadline:return 'BCU application deadline passed for the confirmed domicile category.'
    if now==deadline:return 'BCU deadline is today; cut-off time and available capacity require fresh confirmation.'
    # Receipt freshness is enforced separately using the actual import check date.
    return None

def official(url):
    p=urlparse(str(url));return p.scheme=='https' and (p.hostname=='bcu.ac.uk' or (p.hostname or '').endswith('.bcu.ac.uk')) and not p.username and not p.password

def award(s,a,today=None):
    now=today or today_local()
    common=['offer_scope_confirmed','self_funded_confirmed','international_fee_status_confirmed','individual_award_confirmed','tuition_reduction_confirmed','scheme_terms_confirmed_for_intake','enrolment_conditions_confirmed']
    if not all(a.get(k) is True for k in common) or a.get('other_discount_or_scholarship') is not False or a.get('excluded_course_or_partner_scope') is not False:return Decimal('0')
    if not fresh(a,'award',now) or not official(a.get('confirmed_award_source_url')) or not str(a.get('award_letter_reference','')).strip():return Decimal('0')
    key=a.get('award_key')
    if key=='international_pg_3000' and a.get('first_time_joining_confirmed') is True and a.get('bcuic_pre_masters_progression') is False:value=Decimal('3000')
    elif key=='graduate_20' and a.get('eligible_full_bcu_award_confirmed') is True and a.get('first_eligible_postgraduate_enrolment_confirmed') is True and a.get('graduate_processing_confirmed') is True:value=Decimal(s['amount'])*Decimal('.20')
    else:return Decimal('0')
    try:
        if Decimal(str(a['confirmed_award_amount']))!=value:return Decimal('0')
    except (ValueError,TypeError,KeyError,InvalidOperation):return Decimal('0')
    return value.quantize(Decimal('.01'))
def deposit(s,a,group,today=None):
    now=today or today_local();amount=None;deadline=None
    needed=['offer_scope_confirmed','offer_deposit_balance_confirmed','gross_fee_basis_confirmed','credited_payments_confirmed','payment_category_confirmed','deposit_conflicts_resolved','deposit_deadline_confirmed']
    if all(a.get(k) is True for k in needed) and fresh(a,'deposit',now) and official(a.get('confirmed_deposit_source_url')) and str(a.get('deposit_letter_reference','')).strip() and str(a.get('applying_from_country','')).strip() and str(a.get('applying_from_region','')).strip() and group in review()[0]['application_windows']:
        try:
            value=Decimal(str(a['confirmed_deposit_balance']));due=date.fromisoformat(a['confirmed_deposit_deadline']);published=date.fromisoformat(review()[0]['application_windows'][group]['CAS_deposit_due'])
            if value.is_finite() and value==value.quantize(Decimal('.01')) and 0<value<=Decimal(s['amount']) and now<=due<=published:amount=float(value);deadline=due.isoformat()
        except (ValueError,TypeError,KeyError,InvalidOperation):pass
    return dict(available=amount is not None,amount=amount,currency='GBP',academic_year='2026/27',included_in_tuition=True,is_estimate=False,rule='individually_confirmed_offer_balance',deadline=deadline,label='Confirmed remaining tuition deposit' if amount is not None else 'Confirm offer deposit amount and deadline',note='Regional pre-CAS requirements use gross tuition. Credit actual prior payments; scholarships after enrolment do not automatically reduce the gross requirement. Conflicting wording must be resolved for this offer. No blanket deposit or refund amount is inferred.')

def comparison_result(course,request,unavailable,*,public_catalogue=False):
    try:
        if str(course.pk) not in IDS:return unavailable('BCU exact course, intake and fee remain under review. No legacy scholarship or deposit quote is authorised.')
        s=manifest().get(str(course.pk))
        if not s:return unavailable('BCU exact course, intake and fee remain under review. No legacy scholarship or deposit quote is authorised.')
        ts=[t for t in course.tuitions.all() if t.residency=='INTL']
        if len(ts)!=1:return unavailable('A unique BCU international tuition row is required.')
        t=ts[0]
        from app.models import TuitionSource
        try:src=t.source_metadata
        except TuitionSource.DoesNotExist:src=None
        # The fee receipt may outlive the applicant-specific January window.
        # In the verified catalogue, validate it as it stood when reviewed,
        # then show the dated fee with no personal award or deposit inferred.
        evidence_checked_on = None
        if public_catalogue and src and isinstance(src.raw_fees, dict):
            evidence_checked_on = src.raw_fees.get('evidence', {}).get('checked_on')
        checked_date = date.fromisoformat(evidence_checked_on) if evidence_checked_on else None
        reason=fee_error(t,src,today=checked_date)
        if reason:return unavailable(reason)
        gross=Decimal(s['amount'])
        if public_catalogue:
            row=unavailable('')
            note='Verified 2026/27 entry-year tuition. The January application window and personal offer status are not confirmed here; check current availability with BCU.'
            row.update(fee_available=True,fee_verified=True,fee_verification_status='verified',fee_label='Annual international tuition',fee_note=note,academic_year='2026/27',currency='GBP',source_fee_category='International',fee_source_url=s['source_url'],tuition_fee=float(gross),scholarship=0.0,net_tuition=float(gross),tuition_deposit=None,deposit_calculation=dict(available=False,amount=None,deadline=None,note='Confirm any deposit amount and deadline in the individual offer.'),scholarship_calculation=dict(gross=float(gross),discount=0.0,net=float(gross),eligibility_location='scholarship_page',notes=['No applicant-specific award was confirmed; no deduction was made.']),scholarship_info='No applicant-specific award confirmed. Visit the scholarship page for eligibility and confirmation.',eligibility_questions={'scholarship':[],'deposit':[]},fee_basis='annual_tuition',comparison_period='annual',fee_study_year=1,study_mode='full_time',delivery='on_campus',delivery_country='UK',intake_year=2027,intake_month='January',duration_months=12,qualification='MSc',intake_status='application_availability_needs_recheck',evidence_expires_on=src.raw_fees['evidence']['expires_on'])
            return row
        a=saved_answers(request,s);ev=src.raw_fees['evidence'];reason=selection_error(request,s,a,ev)
        if reason:return unavailable(reason)
        discount=award(s,a);dep=deposit(s,a,deadline_group(a));row=unavailable('')
        row.update(fee_available=True,fee_verified=True,fee_verification_status='verified',fee_label='Annual international tuition',fee_note='2026/27 entry-year tuition, standard one-year January MSc only. No placement or all-inclusive programme total inferred.',academic_year='2026/27',currency='GBP',source_fee_category='International',fee_source_url=s['source_url'],tuition_fee=float(gross),scholarship=float(discount),net_tuition=float(gross-discount),tuition_deposit=dep['amount'],deposit_calculation=dep,scholarship_calculation=dict(gross=float(gross),discount=float(discount),net=float(gross-discount),applied=[dict(id=a['award_key'],amount=float(discount))] if discount else [],eligibility_location='scholarship_page',notes=['One individually confirmed BCU award only; no stacking.' if discount else 'Scholarship applicability and applicant award awaiting confirmation.']),scholarship_info='Confirmed applicant tuition award deducted.' if discount else 'Scholarship applicability and award confirmation required. Visit the scholarship page.',eligibility_questions={'scholarship':[],'deposit':[]},fee_basis='annual_tuition',comparison_period='annual',fee_study_year=1,study_mode='full_time',delivery='on_campus',delivery_country='UK',intake_year=2027,intake_month='January',duration_months=12,qualification='MSc',intake_status='applications_advertised_for_confirmed_domicile_category',application_deadline=review()[0]['application_windows'][deadline_group(a)]['applications_close'],intake_assessed_on=ev['checked_on'],evidence_expires_on=ev['expires_on'],eligible_for_current_comparison=True)
        return row
    except (OSError,KeyError,ValueError,TypeError,AttributeError,InvalidOperation):return unavailable('BCU exact scope/evidence needs review; monetary quotes are withheld.')
