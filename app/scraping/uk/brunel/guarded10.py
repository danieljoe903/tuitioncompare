"""Owned annual entry-year comparison quotes. Other55 remain on the original hold."""
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from app.models import TuitionSource,TuitionUpdateAudit
from . import owned10 as O,guarded10_preparation as E,awards10
FUNDING_NOTE='Scholarship applicability awaiting confirmation. No scholarship deduction applied yet.'
DEPOSIT_NOTE='Confirm the deposit amount and deadline in your Brunel offer; no personal deposit balance is established.'
def comparison_result(course,request,unavailable,*,public_catalogue=False):
    try:
        root=Path(settings.BASE_DIR)
        cache=getattr(request,'_brunel10_context',None)
        if cache is None:cache=(O.load_plan(root),O.Prior.baseline(root));request._brunel10_context=cache
        plan,base=cache;row=next(r for r in plan['records'] if r['course_id']==str(course.pk));expected=row['proposed_course']
        for key in ['university_id','title','level','duration','location','start_year','start_month','intake_months','course_url','is_active','work_placement']:
            if getattr(course,key)!=expected[key]:return unavailable('Brunel imported course scope needs rechecking.')
        tuition,=[t for t in course.tuitions.all() if t.residency=='INTL'];wanted=O.wanted_tuition(row,base);gross=Decimal(wanted['tuition_fee'])
        if tuition.pk!=wanted['id'] or tuition.tuition_fee!=gross or tuition.currency!='GBP' or tuition.scholarship!=0 or tuition.tuition_deposit is not None or tuition.scholarship_source_id is not None:return unavailable('Brunel owned tuition has changed or is not imported.')
        source=tuition.source_metadata;fields={k:getattr(source,k) for k in O.SOURCE_FIELDS};ev=source.raw_fees.get('evidence')
        if not O.evidence_valid(plan,ev,O.today_local(),fresh=True) or fields!=O.source_defaults(plan,row,ev):return unavailable('Brunel fee evidence expired or changed; recheck the exact intake.')
        audits=list(TuitionUpdateAudit.objects.filter(tuition_id=tuition.pk))
        if len(audits)!=1 or audits[0].course_identifier!=course.pk or audits[0].residency!='INTL' or audits[0].before!=O.before_state(row,base) or audits[0].after!=O.after_state(plan,row,base,ev):return unavailable('Brunel owned import audit needs rechecking.')
        expected_query=dict(academic_year='2027/28',start_year='2027',intake_year='2027',start_month='September',intake_month='September',comparison_basis='annual',study_year='1',study_period='year_one',study_mode='full_time',delivery='on_campus',work_placement='true' if row['work_placement'] else 'false',residency='INTL',currency='GBP',campus=course.location,duration=course.duration,duration_months=str(int(course.duration.split()[0])*12),course_id=str(course.pk))
        for key,value in expected_query.items():
            if key in request.GET and any(v.strip().casefold()!=value.casefold() for v in request.GET.getlist(key)):return unavailable('Select the reviewed September2027 full-time campus entry-year annual option.')
        if request.GET.get('intake_start') or request.GET.get('application_status')=='guaranteed':return unavailable('An exact dated start/admission guarantee is not verified by this receipt.')
        result=unavailable('');result.update(fee_available=True,fee_verified=True,fee_verification_status='verified',tuition_fee=float(gross),scholarship=0.0,net_tuition=float(gross),tuition_deposit=None,currency='GBP',academic_year='2027/28',fee_basis='tuition_year_1',fee_label='International annual entry-year tuition',fee_study_year=1,study_period='year_one',comparison_period='annual',study_mode='full_time',delivery='on_campus',delivery_country='UK',campus=course.location,intake_year=2027,intake_month='September',duration_months=int(course.duration.split()[0])*12,evidence_expires_on=ev['expires_on'],fee_source_url=source.source_url,work_placement=row['work_placement'],intake_status='application_option_advertised_individual_availability_unconfirmed',fee_note='Gross annual tuition for the reviewed entry year only. Confirm individual application availability, offer and visa requirements.',scholarship_info=FUNDING_NOTE,eligibility_questions={'scholarship':[],'deposit':[]},scholarship_calculation=dict(gross=float(gross),discount=0.0,net=float(gross),status='awaiting_confirmation',eligibility_location='scholarship_page',notes=[FUNDING_NOTE]),deposit_calculation=dict(available=False,amount=None,deadline=None,note=DEPOSIT_NOTE))
        assessment=awards10.calculation(plan,row,tuition,source,request,O.today_local())
        if assessment:
            result['scholarship_calculation']['assessment']=assessment
            if assessment.get('scholarship_deduction_applied'):
                discount=Decimal(assessment['scholarship_amount_gbp']);net=Decimal(assessment['net_tuition_gbp'])
                result.update(scholarship=float(discount),net_tuition=float(net),scholarship_info='Exact verified university award evidence matched to this receipt.')
                result['scholarship_calculation'].update(discount=float(discount),net=float(net),status='confirmed_verified_award')
            elif assessment.get('conditional_net_tuition_gbp'):
                result['scholarship_calculation'].update(status='conditional_estimate_not_awarded',conditional_discount=float(assessment['conditional_scholarship_amount_gbp']),conditional_net=float(assessment['conditional_net_tuition_gbp']))
        return result
    except (OSError,KeyError,ValueError,TypeError,AttributeError,StopIteration,TuitionSource.DoesNotExist):return unavailable('The Brunel owned fee scope needs rechecking.')
