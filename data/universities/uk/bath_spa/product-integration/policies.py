"""Confirmed first-year IRO tuition reduction and individual deposit information."""
from decimal import Decimal,InvalidOperation
from types import SimpleNamespace
from app.scraping.uk.bath_spa.evidence import normal
OWNER='bath_spa_policy_scope_v1'
YEAR='2027/28'
AWARD_SOURCE='https://www.bathspa.ac.uk/students/student-finance/scholarships-and-bursaries/international-recruitment-office-scholarship/'
PAYMENT_SOURCE='https://www.bathspa.ac.uk/students/student-finance/how-to-pay/'
FINANCE_SOURCE='https://www.bathspa.ac.uk/students/student-finance/international-finance/'
NAME='International Recruitment Office Scholarship — Bath — confirmed first year 2027/28'
TRUE_KEYS=['bath_spa_outside_uk_eligible','bath_spa_offer_accepted','bath_spa_full_international_fees','bath_spa_full_time_confirmed','bath_spa_bath_campus_confirmed','bath_spa_iro_award_confirmed','bath_spa_tuition_reduction_confirmed','bath_spa_first_year_2027_confirmed']
QUESTIONS=[{'key':k,'type':'boolean','label':label} for k,label in zip(TRUE_KEYS,[
'Has Bath Spa confirmed your eligibility as an international applicant from outside the UK?',
'Have you accepted your offer for this exact course and September 2027 intake?',
'Has Bath Spa confirmed that you pay full international fees?',
'Is your confirmed offer for the reviewed full-time programme?',
'Does Bath Spa confirm that your programme is based at an eligible Bath campus? For mixed-location courses, obtain explicit confirmation.',
'Has Bath Spa confirmed your International Recruitment Office Scholarship for this exact course and intake?',
'Does Bath Spa confirm that this award reduces tuition rather than being a cash or living-cost payment?',
'Does Bath Spa confirm the amount applies to your first comparison year, 2027/28, rather than another year or the whole programme?'])]
for question in QUESTIONS:question['answer_effects']={'true':'Pass this condition; remaining conditions still required.','false_or_missing':'No deduction.'}
QUESTIONS += [{'key':'bath_spa_education_bursary','type':'boolean','label':'Are you receiving an Institute for Education bursary covering tuition?'},{'key':'bath_spa_iro_amount','type':'money','currency':'GBP','label':'What first-year IRO tuition reduction has Bath Spa confirmed? The reviewed Bath-campus amount is GBP 2,000.'}]
QUESTIONS[-2]['answer_effects']={'true':'Excluded from reviewed IRO scheme.','false':'Continue remaining conditions.','missing':'Eligibility unknown; no deduction.'}
QUESTIONS[-1]['answer_effects']={'2000.00':'Apply only with all conditions and matching first-year university confirmation.','other_or_invalid':'No deduction under this reviewed rule.'}
NOTE='Published IRO eligibility reviewed; the page is undated and does not establish an automatic annual 2027/28 award. Deduct only a confirmed GBP 2,000 tuition reduction for the exact first year, with all conditions satisfied. No stacking, recurrence, London amount, cash award or legacy deduction inferred.'
def scope():
    from app.scraping.uk.bath_spa.calculation import all_manifest as manifest
    return sorted(cid for cid,s in manifest().items() if s['location']!='Distance learning' and s['expected_level'] in ('UG','PG') and s['course_changes']['duration'] in ('3 Years','1 Year') and 'Bath' in s['location'])
def make_rule(level):
    from app.scraping.uk.bath_spa.calculation import all_manifest as manifest
    ids=[cid for cid in scope() if manifest()[cid]['expected_level']==level]
    return dict(importer=OWNER,benefit='tuition',kind='confirmed_amount',value='0',currency='GBP',academic_year=YEAR,study_years=[1],conditions={'course_id':ids,'fee_status':['INTL']},award_status='conditional',stacking='exclusive',compatible_ids=[],percentage_basis='original_tuition',fee_basis_confirmed=True,fee_basis='annual_tuition',published_bath_amount='2000.00',cohort_basis='explicit_applicant_university_confirmation_required',recurrence_verified=False,eligibility_questions=QUESTIONS,questions_location='scholarship_page',note=NOTE)
def legacy_scope():
    from app.scraping.uk.bath_spa.calculation import manifest
    return sorted(cid for cid,s in manifest().items() if s['location']!='Distance learning' and s['expected_level'] in ('UG','PG') and s['course_changes']['duration'] in ('3 Years','1 Year') and 'Bath' in s['location'])
def accepted_rules(level):
    from app.scraping.uk.bath_spa.calculation import manifest
    current=make_rule(level);old={**current,'conditions':{**current['conditions'],'course_id':[cid for cid in legacy_scope() if manifest()[cid]['expected_level']==level]}}
    prior={**current,'conditions':{**current['conditions'],'course_id':[cid for cid in current['conditions']['course_id'] if cid not in {'C_UK009_46','C_UK009_93'}]}}
    previous={**current,"conditions":{**current["conditions"],"course_id":[cid for cid in current["conditions"]["course_id"] if cid!="C_UK009_89"]}}
    return [current,old,prior,previous]
def accepted_policies():
    current=make_policy();previous={**current,'course_ids':[cid for cid in current['course_ids'] if cid!='C_UK009_89']};return [previous,current,{**current,'course_ids':legacy_scope()},{**current,'course_ids':[cid for cid in current['course_ids'] if cid not in {'C_UK009_46','C_UK009_93'}]}]
def make_policy():
    return dict(importer=OWNER,kind='individual_confirmation',academic_year=YEAR,currency='GBP',course_ids=scope(),amount=None,included_in_tuition=True,comparison_period='first_year',requires_cas_confirmation=True,published_minimum_information_gbp='3000.00',published_maximum_information='100% of tuition',amount_verified_for_applicant=False,deadline=None,deadline_status='conflicting_undated_or_older_public_dates_confirm_individually',year_basis='confirm_exact_2027_offer_terms',note='Published deposit range is informational, not an individual or universal 2027/28 quote. Confirm exact requirement, CAS applicability, waivers and deadline with Bath Spa; balance is credited against first-year tuition. No numeric deposit calculated.')
def saved_profile(request,course_id,academic_year):
    root=getattr(request,'session',{}).get('scholarship_eligibility',{});u=root.get('UK009',{}) if isinstance(root,dict) else {};entry=u.get(str(course_id),{}) if isinstance(u,dict) else {}
    a=entry.get('answers',{}) if isinstance(entry,dict) and entry.get('academic_year')==academic_year else {}
    return {k:a.get(k) for k in [*TRUE_KEYS,'bath_spa_education_bursary','bath_spa_iro_amount']} if isinstance(a,dict) and a else {}
def confirmed_amount(tuition,profile,academic_year,study_year):
    if academic_year!=YEAR or study_year!=1 or tuition.course.course_id not in scope() or not all(profile.get(k) is True for k in TRUE_KEYS) or profile.get('bath_spa_education_bursary') is not False:return None
    try:
        amount=Decimal(str(profile.get('bath_spa_iro_amount')))
        if not amount.is_finite() or amount!=Decimal('2000') or amount>Decimal(str(tuition.tuition_fee)) or amount!=amount.quantize(Decimal('.01')):return None
    except (InvalidOperation,ValueError,TypeError):return None
    return amount

def calculate(tuition,awards,profile,*,academic_year,study_year,allow_unverified_legacy=False):
    from app.scholarship_calculation import calculate_scholarships
    amount=confirmed_amount(tuition,profile,academic_year,study_year);prepared=[]
    if amount is not None:
        for award in awards:
            try:rule=award.calculation_rule
            except AttributeError:continue
            if not(rule.verified and rule.source_url==AWARD_SOURCE and rule.rules in accepted_rules(tuition.course.level) and tuition.course.course_id in rule.rules.get('conditions',{}).get('course_id',[])):continue
            r={**rule.rules,'kind':'fixed','value':str(amount),'conditions':{'course_id':[tuition.course.course_id],'fee_status':['INTL']}}
            prepared.append(SimpleNamespace(pk=award.pk,name=award.name,deadline=None,calculation_rule=SimpleNamespace(verified=True,source_url=AWARD_SOURCE,rules=r)))
    result=calculate_scholarships(tuition,prepared,profile,academic_year=academic_year,study_year=study_year,allow_unverified_legacy=False)
    result.setdefault('notes',[]).append(NOTE if tuition.course.course_id in scope() else 'This route is outside the reviewed standard three-year undergraduate / one-year postgraduate Bath IRO scope. No conclusion is made about other scholarships.')
    result['eligibility_location']='scholarship_page';return result

def deposit(*,tuition,academic_year):
    from app.models import DepositPolicy
    cid=tuition.course.course_id
    p=DepositPolicy.objects.filter(university_id='UK009',academic_year=academic_year,currency='GBP',verified=True).first()
    ok=bool(p and p.source_url==PAYMENT_SOURCE and p.rules in accepted_policies() and cid in p.rules.get('course_ids',[]) and academic_year==YEAR)
    return dict(available=False,amount=None,currency='GBP',academic_year=academic_year,source_url=PAYMENT_SOURCE if ok else None,policy_checked_at=p.checked_at.isoformat() if ok and p.checked_at else None,rule='individual_confirmation' if ok else None,is_estimate=False,included_in_tuition=True,label='Confirm Bath Spa deposit',note=(make_policy()['note'] if ok else 'This route is outside the reviewed campus deposit scope; confirm exact applicability for this mode, duration and course before quoting a deposit.'),missing_facts=['Exact university-confirmed deposit requirement and deadline for this course/intake; CAS and waiver applicability.'] if ok else [])

def validate_policy_sources(pages):
    from bs4 import BeautifulSoup
    texts={u:normal(BeautifulSoup(raw,'html.parser').get_text(' ',strip=True)) for u,raw in pages.items()}
    required={AWARD_SOURCE:['2,000','4,000','three year undergraduate','one year postgraduate','full-time','accepted your offer','full international fees','Institute for Education bursaries covering tuition'],PAYMENT_SOURCE:['minimum of £3,000 rising to 100%','prior to the issue of a Certificate of Acceptance for Studies','remaining balance','before arrival'],FINANCE_SOURCE:['allocated against your student account','prior to your arrival']}
    for u,terms in required.items():
        if not all(normal(term) in texts.get(u,'') for term in terms):raise ValueError('Policy source wording requires re-review: '+u)
    return True
