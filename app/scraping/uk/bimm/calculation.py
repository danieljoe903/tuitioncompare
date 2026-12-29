"""Read saved scholarship-page facts only; compare page never asks eligibility questions."""
from datetime import date
from decimal import Decimal,InvalidOperation
from types import SimpleNamespace
from .core import comparison_manifest as manifest,fee_error,expected_course
NOTE='Scholarship eligibility and award confirmation are saved on the scholarship page. No unconfirmed tuition reduction is deducted.'
def saved_profile(request,course_id,academic_year):
    root=getattr(request,'session',{}).get('scholarship_eligibility',{})
    u=root.get('UK010',{}) if isinstance(root,dict) else {};entry=u.get(str(course_id),{}) if isinstance(u,dict) else {}
    s=manifest().get(course_id);a=entry.get('answers',{}) if isinstance(entry,dict) else {}
    if not(s and entry.get('academic_year')==academic_year and entry.get('currency')==s['currency'] and entry.get('study_mode')==s['study_mode'] and entry.get('intake_year')==s['intake_year'] and entry.get('comparison_period')==s['comparison_period'] and isinstance(a,dict)):return {}
    return {'bimm_saved':a}
def award_amount(spec,answers):
    # BIMM three advertised routes v1
    if spec and spec["funding_scope"]=="berlin_documentary_2027":
        from .documentary2027 import award_amount as doc_award
        return doc_award(spec,answers)
    if spec and spec["funding_scope"]=="berlin_music_2026":
        from .remaining47 import award_amount as berlin_award
        return berlin_award(spec,answers)
    required=['offer_scope_confirmed','international_fee_status_confirmed','offer_accepted','award_confirmed','tuition_reduction_confirmed','comparison_period_confirmed']
    if not isinstance(answers,dict) or not all(answers.get(k) is True for k in required) or answers.get('other_discount_or_scholarship') is not False:return None
    kind=answers.get('award_key');scope=spec['funding_scope'];value=None
    if scope in ['music_2026','metstudios_2026','metstudios_design_2026']:
        if scope in ['music_2026','metstudios_design_2026'] and kind=='regional' and answers.get('eu_eea_swiss_passport_confirmed') is True and answers.get('deposit_requirement_satisfied') is True:value=Decimal('6000')
        elif kind=='early_acceptance' and answers.get('outside_eu_eea_confirmed') is True and answers.get('not_deferred') is True and answers.get('deposit_requirement_satisfied') is True:
            try:
                accepted=date.fromisoformat(answers.get('offer_accepted_on',''));paid=date.fromisoformat(answers.get('deposit_requirement_satisfied_on',''))
                if accepted<=date(2026,8,6) and paid<=date(2026,8,6) and accepted.year==2026 and paid.year==2026:value=Decimal('2000')
            except (TypeError,ValueError):pass
        elif scope=='music_2026' and kind=='creative_futures' and spec['qualification']=='MA' and answers.get('qualifying_bimm_award_completed') is True:value=Decimal('1000')
    elif scope=='metfilm_pg_2027' and kind=='creative_futures' and answers.get('qualifying_bimm_or_metfilm_award_completed') is True:value=Decimal('1000')
    # MetStudios regional maximum is not treated as a confirmed flat amount.
    try:
        confirmed=Decimal(str(answers.get('confirmed_award_amount')))
        if not confirmed.is_finite() or confirmed!=value or confirmed<=0 or confirmed>Decimal(spec['amount']):return None
    except (InvalidOperation,TypeError,ValueError):return None
    return value

def calculate(tuition,awards,profile,*,academic_year,study_year,allow_unverified_legacy=False):
    from app.scholarship_calculation import calculate_scholarships
    s=manifest().get(tuition.course.pk);a=profile.get('bimm_saved',{});amount=award_amount(s,a) if s and academic_year==s['academic_year'] and study_year==1 else None
    prepared=[]
    if amount is not None:
        rules={'benefit':'tuition','kind':'fixed','value':str(amount),'currency':s['currency'],'academic_year':academic_year,'study_years':[1],'conditions':{'course_id':[s['course_id']],'fee_status':['INTL']},'award_status':'conditional','stacking':'exclusive','compatible_ids':[],'percentage_basis':'original_tuition','fee_basis_confirmed':True}
        prepared=[SimpleNamespace(pk='bimm_'+a['award_key'],name='BIMM confirmed '+a['award_key'].replace('_',' '),deadline=None,calculation_rule=SimpleNamespace(verified=True,source_url=s['fee_url'],rules=rules))]
    result=calculate_scholarships(tuition,prepared,profile,academic_year=academic_year,study_year=study_year,allow_unverified_legacy=False)
    
    if amount is not None:result['label']='Net tuition after confirmed award'
    # BIMM W410 guarded year-one v1
    if s and s['funding_scope']=='w410_2027_pending':
        result.setdefault('notes',[]).append('Scholarship applicability awaiting confirmation; no deduction approved for September 2027 W410.')
    result.setdefault('notes',[]).append(NOTE);result['eligibility_location']='scholarship_page';return result

def deposit(*,tuition,academic_year,profile):
    s=manifest().get(tuition.course.pk);a=profile.get('bimm_saved',{});amount=None
    if s and s["funding_scope"]=="berlin_music_2026":
        from .remaining47 import deposit as berlin_deposit
        return berlin_deposit(s,academic_year,a)
    if s and s['funding_scope']=='berlin_documentary_2027':
        from .documentary2027 import deposit as doc_deposit
        return doc_deposit(s,academic_year)
    music=bool(s and s['funding_scope'] in ['music_2026','metstudios_2026','metstudios_design_2026'] and academic_year==s['academic_year'])
    if music and a.get('offer_scope_confirmed') is True and a.get('deposit_confirmed_for_offer') is True and a.get('deposit_deadline_confirmed') is True:
        kind=a.get('funding_type');expected=Decimal('4000') if kind=='self_funded' else Decimal('1000') if kind=='government_loan_or_grant' else None
        try:
            v=Decimal(str(a.get('confirmed_deposit_amount')));date.fromisoformat(a.get('confirmed_deposit_deadline',''))
            if v.is_finite() and v==expected:amount=v
        except (InvalidOperation,ValueError,TypeError):pass
    note=('Published 2026/27 deposit: GBP 4,000 self-funded or GBP 1,000 with a government loan/grant; a personal loan does not qualify. Confirm your exact amount and deadline in your offer. Deposit is credited against tuition.' if music else 'Confirm deposit applicability, amount and deadline with the school for this exact route and cohort. Published 2026 terms are not automatically applied to a 2027 intake.')
    return dict(available=amount is not None,amount=amount,currency='GBP',academic_year=academic_year,source_url=s['fee_url'] if music else None,policy_checked_at=None,rule='confirmed_offer_and_funding_status' if amount is not None else 'individual_confirmation',is_estimate=False,included_in_tuition=True,label='Confirmed tuition deposit' if amount is not None else 'Confirm deposit amount and deadline',note=note,deadline=a.get('confirmed_deposit_deadline') if amount is not None else None,missing_facts=[] if amount is not None else ['Exact deposit requirement and deadline'])
def metadata(source,raw):
    s=manifest().get(raw.get('course_id'))
    if not s:return {}
    return dict(**({'scholarship_status':'awaiting_confirmation','deposit_status':'awaiting_confirmation','fee_study_year':1,'second_year_fee_verified':False} if s['course_id']=='C_UK010_29' else {}),fee_label='Full-time programme tuition' if s['fee_basis']=='full_time_course_fee' else 'Annual tuition fee',fee_basis=s['fee_basis'],comparison_period=s['comparison_period'],fee_note=s['fee_note'],study_mode=s['study_mode'],delivery_country=s['delivery_country'],school=s['school'],campus=s['campus'],intake_year=s['intake_year'],duration_months=s['duration_months'],qualification=s['qualification'],official_award=s['official_award'],published_provisional=s.get('published_provisional',False),exact_start_date_status='Confirm induction and teaching dates; official pages differ within September.' if s['intake_year']==2027 else 'Historical September 2026 cohort; application availability not inferred.')
