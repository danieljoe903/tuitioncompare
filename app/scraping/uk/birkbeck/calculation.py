"""Use only exact-scope confirmations saved by the Scholarship page."""
from datetime import date
from decimal import Decimal,InvalidOperation
from types import SimpleNamespace
from urllib.parse import urlparse
from .core import comparison_manifest as manifest
from . import core as _core
def today_local():return _core.today_local()

NOTE='Scholarship applicability for the exact intake and confirmed applicant award is awaiting confirmation. No legacy or advertised maximum is deducted.'
def saved_profile(request,cid,academic_year):
    root=getattr(request,'session',{}).get('scholarship_eligibility',{})
    uni=root.get('UK011',{}) if isinstance(root,dict) else {}
    entry=uni.get(cid,{}) if isinstance(uni,dict) else {};s=manifest().get(cid)
    if not s or not isinstance(entry,dict):return {}
    expected={'academic_year':academic_year,'currency':'GBP','study_mode':s['study_mode'],'intake_year':s['intake_year'],'intake_month':s['intake_month'],'comparison_period':'annual','study_year':1,'qualification':s['qualification']}
    if s.get('application_scope') and entry.get('delivery')!=s['delivery']:return {}
    if any(entry.get(k)!=v for k,v in expected.items()) or not isinstance(entry.get('answers'),dict):return {}
    return {'birkbeck_saved':entry['answers']}
def confirmed_award(s,a):
    required=['offer_scope_confirmed','international_fee_status_confirmed','award_confirmed','tuition_reduction_confirmed','eligibility_confirmed','scheme_terms_confirmed_for_intake','comparison_period_confirmed']
    if not isinstance(a,dict) or not all(a.get(k) is True for k in required) or a.get('other_discount_or_scholarship') is not False:return None
    # A named prior-year scheme/rate cannot be inherited. Only an individually confirmed offer award is accepted.
    if a.get('award_key')!='individual_offer' or not str(a.get('award_letter_reference','')).strip():return None
    host=urlparse(str(a.get('confirmed_award_source_url','')))
    if host.scheme!='https' or not(host.hostname=='bbk.ac.uk' or (host.hostname or '').endswith('.bbk.ac.uk')):return None
    try:
        checked=date.fromisoformat(a['award_verified_on']);expires=date.fromisoformat(a['award_valid_until'])
        if not checked<=today_local()<=expires or (expires-checked).days>14:return None
        amount=Decimal(str(a['confirmed_award_amount']))
        if not amount.is_finite() or not 0<amount<=Decimal(s['amount']) or amount!=amount.quantize(Decimal('.01')):return None
    except (KeyError,TypeError,ValueError,InvalidOperation):return None
    return amount
def calculate(tuition,awards,profile,*,academic_year,study_year,allow_unverified_legacy=False):
    from app.scholarship_calculation import calculate_scholarships
    s=manifest().get(tuition.course.pk);a=profile.get('birkbeck_saved',{})
    amount=confirmed_award(s,a) if s and academic_year==s['academic_year'] and study_year==1 else None
    prepared=[]
    if amount is not None:
        rule=dict(benefit='tuition',kind='fixed',value=str(amount),currency='GBP',academic_year=academic_year,study_years=[1],conditions={'course_id':[s['course_id']],'fee_status':['INTL']},award_status='conditional',stacking='exclusive',compatible_ids=[],percentage_basis='original_tuition',fee_basis_confirmed=True)
        prepared=[SimpleNamespace(pk='birkbeck_individual_offer',name='Birkbeck confirmed offer award',deadline=None,calculation_rule=SimpleNamespace(verified=True,source_url=a['confirmed_award_source_url'],rules=rule))]
    result=calculate_scholarships(tuition,prepared,profile,academic_year=academic_year,study_year=study_year,allow_unverified_legacy=False)
    result['eligibility_location']='scholarship_page';result.setdefault('notes',[]).append('Individually confirmed tuition-only award deducted for this exact scope.' if amount is not None else NOTE)
    if amount is not None:result['label']='Net tuition after confirmed award'
    return result
def deposit(*,tuition,academic_year,profile):
    s=manifest().get(tuition.course.pk);a=profile.get('birkbeck_saved',{});amount=None;deadline=None
    required=['offer_scope_confirmed','student_visa_required','deposit_confirmed_for_offer','deposit_terms_confirmed_for_intake','deposit_deadline_confirmed']
    # Online and part-time CAS/deposit applicability is not established by this correction.
    if s and (s.get('delivery')=='online' or s.get('study_mode')=='part_time'):s=None
    full_award=bool(s and confirmed_award(s,a)==Decimal(s['amount']))
    if s and not full_award and academic_year==s['academic_year'] and all(a.get(k) is True for k in required) and a.get('full_funding_exemption_confirmed') is False:
        try:
            v=Decimal(str(a['confirmed_deposit_amount']));d=date.fromisoformat(a['confirmed_deposit_deadline'])
            if v==Decimal('5000') and d>=today_local():amount=v;deadline=d.isoformat()
        except (KeyError,TypeError,ValueError,InvalidOperation):pass
    return dict(available=amount is not None,amount=amount,currency='GBP',academic_year=academic_year,source_url='https://www.bbk.ac.uk/international/visa/deposit',policy_checked_at=None,rule='individual_offer_confirmation',is_estimate=False,included_in_tuition=True,label='Confirmed tuition deposit' if amount is not None else 'Confirm deposit amount, exemption and deadline',note='Current general Student visa CAS policy: GBP5,000, subject to published full-funding exemptions and current offer instructions. No universal 2027 payment deadline is assumed. A paid deposit is credited toward tuition; it is not an extra charge or scholarship deduction.',deadline=deadline,missing_facts=[] if amount is not None else ['Exact offer deposit requirement, exemption and deadline'])
def metadata(source,raw):
    s=manifest().get(raw.get('course_id'))
    if not s:return {}
    ev=raw.get('evidence',{})
    return dict(fee_label='Annual international tuition — foundation Year 1' if s['foundation_year'] else 'Annual international tuition',fee_basis='annual_tuition',comparison_period='annual',fee_study_year=1,fee_note=s['academic_year']+' entry-year annual tuition only. Continuing-year fees may increase; no whole-course total inferred.',study_mode=s['study_mode'],delivery=s['delivery'],delivery_country='UK',campus='Online' if s['delivery']=='online' else 'Birkbeck Campus, Central London',intake_year=s['intake_year'],intake_month=s['intake_month'],duration_months=s['duration_months'],qualification=s['qualification'],official_award=s['title'],scholarship_status='awaiting_confirmation',deposit_status='individual_confirmation_required',intake_status=s.get('application_scope','applications_advertised'),application_deadline='2026-11-09' if s['intake_month']=='January' else None,intake_assessed_on=ev.get('checked_on'),evidence_expires_on=ev.get('expires_on'),eligible_for_current_comparison=True)

# Birkbeck guarded corrections5 v1
