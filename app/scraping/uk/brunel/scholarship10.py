"""Prepared scholarship arithmetic; callers must verify applicant evidence upstream.
This module never writes an award, modifies legacy rows or authorises a fee quote.
"""
from datetime import date
from decimal import Decimal,InvalidOperation
from .guarded10_preparation import IDS,fresh,require

def money(value):
    require(not isinstance(value,bool),'Boolean is not money.')
    try:x=Decimal(str(value))
    except (InvalidOperation,ValueError):raise ValueError('Invalid money.')
    require(x.is_finite() and 0<=x<=Decimal('999999999999.99') and x==x.quantize(Decimal('.01')),'Invalid/sub-cent money.')
    return x

def assess(plan,course_id,scheme_id,profile,today,confirmation=None):
    """Single-scheme result, with exact scope. Not a live comparison quote.
    Missing eligibility keeps the deduction unknown. No probability or inferred equivalence.
    """
    require(course_id in IDS,'Course is outside the ten prepared routes.')
    require(isinstance(scheme_id,str) and scheme_id in plan['schemes'],'A single reviewed scheme is required; awards cannot be stacked.')
    row=next(r for r in plan['records'] if r['course_id']==course_id);scheme=plan['schemes'][scheme_id]
    gross=money(row['gross_annual_tuition_gbp']);base=dict(course_id=course_id,scheme=scheme_id,gross_annual_tuition_gbp=f'{gross:.2f}',scholarship_amount_gbp=None,net_tuition_gbp=f'{gross:.2f}',applicant_award_confirmed=False,scholarship_deduction_applied=False,is_applicant_quote=False,deposit_amount=None)
    def held(status,reason):return dict(base,status=status,reason=reason)
    if not fresh(plan,today):return held('evidence_recheck_required','Pinned evidence is expired or future dated.')
    if row['before_course']['level'] not in scheme['levels']:return held('scheme_not_for_course_level','Do not apply postgraduate awards to undergraduate routes or vice versa.')
    expected=dict(course_id=course_id,start_month='September',start_year=2027,academic_year='2027/28',study_year=1,study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],work_placement=row['work_placement'],fee_status='overseas',currency='GBP')
    if any(type(profile.get(k)) is not type(v) or profile.get(k)!=v for k,v in expected.items()):return held('applicant_scope_unconfirmed','Exact course, intake, year, duration, mode, fee status and delivery must match.')
    if profile.get('other_awards')!=[]:return held('stacking_not_authorised','No combined deduction is prepared; alumni/bursary/excellence terms conflict.')
    if not profile.get('offer_reference') or profile.get('offer_conditions_met') is not True or profile.get('offer_valid_on_assessment') is not True:return held('offer_scope_unconfirmed','Qualifying offer and its conditions must be verified.')
    if profile.get('pathway_entry_or_progression') is not False:return held('pathway_scope_unconfirmed','No Pathway College substitution.')
    if scheme_id.startswith('pg_'):
        if profile.get('self_funded') is not True or profile.get(scheme_id+'_academic_requirement_confirmed') is not True:return held('eligibility_unconfirmed','Self-funding and the relevant academic equivalence/alternative require verification.')
        try:
            received=money(profile.get('deposit_received_gbp'));day=date.fromisoformat(profile.get('deposit_received_on',''))
        except (ValueError,TypeError):return held('deposit_receipt_unconfirmed','Use actual received deposit evidence, not a guessed deposit or payment promise.')
        if not profile.get('deposit_receipt_reference') or received<Decimal('5000') or day>today:return held('deposit_receipt_unconfirmed','At leastGBP5000 must actually have been received, with dated evidence.')
        deadline=date(2027,9,1)
        if day>deadline:return held('scheme_advisory_date_missed','Received after the published September advisory date.')
        if day==deadline and not profile.get('deadline_day_timeliness_confirmation_reference'):return held('deadline_day_time_confirmation_required','Published deadline-day timing needs confirmation; do not assume end-of-day.')
    elif scheme_id=='eu_ug':
        if any(profile.get(k) is not True for k in ('eu_national','currently_living_uk_or_eu','requires_visa')):return held('eligibility_unconfirmed','EU nationality, UK/EU residence and visa requirement must be verified.')
        if gross==Decimal('22445'):return held('published_net_arithmetic_conflict_hold','Source prints17455 for22445 minus5000; arithmetic is17445. Clarify before applying this EU deduction.')
    elif scheme_id=='beaconhouse_ug':
        if profile.get('current_beaconhouse_student_in_pakistan') is not True or profile.get('direct_year_one_entry') is not True:return held('eligibility_unconfirmed','Current Beaconhouse Pakistan and direct year-one entry must be verified.')
    elif scheme_id=='graduate_standalone':
        if profile.get('brunel_alumni_intended_award_achieved') is not True or profile.get('self_funded') is not True:return held('eligibility_unconfirmed','Alumni award and self-funding evidence are required.')
    deduction=money(scheme['amount']) if scheme['kind']=='fixed' else (gross*Decimal(scheme['percentage'])/100).quantize(Decimal('.01'))
    require(deduction<=gross,'Deduction exceeds gross tuition.')
    result=dict(base,status='conditional_net_projection',reason='Published scheme arithmetic for confirmed input conditions; university allocation/enrolment requirements remain.',conditional_scholarship_amount_gbp=f'{deduction:.2f}',conditional_net_tuition_gbp=f'{gross-deduction:.2f}')
    if confirmation is None:return result
    # Confirmation fields are evidence supplied/verified by a future trusted caller,
    # not answers accepted directly from a comparison request or session.
    valid=dict(course_id=course_id,scheme=scheme_id,academic_year='2027/28',start_month='September',start_year=2027,study_year=1,currency='GBP',study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],work_placement=row['work_placement'],amount_gbp=f'{deduction:.2f}')
    if any(confirmation.get(k)!=v for k,v in valid.items()) or confirmation.get('verified') is not True or not confirmation.get('university_evidence_reference'):return held('award_confirmation_scope_mismatch','Award confirmation must bind the exact scheme, course, year, period and amount.')
    try:checked=date.fromisoformat(confirmation.get('verified_on',''));expiry=date.fromisoformat(confirmation.get('valid_until',''))
    except (ValueError,TypeError):return held('award_confirmation_date_unconfirmed','Dated confirmation required.')
    if not checked<=today<=expiry:return held('award_confirmation_expired_or_future','Award confirmation does not cover assessment date.')
    if scheme_id.startswith('pg_') and (profile.get('fully_enrolled') is not True or today<date(2027,9,1)):return result
    result.update(status='confirmed_award_deduction_prepared',reason='Exact verified award evidence and applicable input conditions match. Fee quote still requires a separate owned import receipt.',scholarship_amount_gbp=f'{deduction:.2f}',net_tuition_gbp=f'{gross-deduction:.2f}',applicant_award_confirmed=True,scholarship_deduction_applied=True)
    return result
