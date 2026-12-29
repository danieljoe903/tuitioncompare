"""Public conditional eligible-EU price; no eligibility questions or applicant award."""
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from app.models import TuitionSource
from .guarded7_preparation import IDS,load_plan
from .guarded7_eu_import import read_receipt,verify_after

MARKER='        # Cardiff Met September UG7 conditional EU price v1\n'
from .guarded7_eu_pricing import NOTE,quote


def comparison_result(course,request,unavailable):
    try:
        root=Path(settings.BASE_DIR);plan=load_plan(root)
        today=timezone.now().astimezone(ZoneInfo('Africa/Lagos')).date()
        if not date.fromisoformat(plan['reviewed_on'])<=today<=date.fromisoformat(plan['expires_on']):
            return unavailable('The seven-course September 2027 fee and EU scheme evidence needs rechecking.')
        saved=next(r for r in plan['records'] if r['course_id']==course.pk)
        residency=request.GET.get('residency','INTL').strip().upper()
        if residency not in {'INTL','EU'}:return unavailable('Select the reviewed international or eligible-EU price category.')
        scope={'academic_year':'2027/28','comparison_basis':'annual','comparison_period':'annual',
            'study_period':'entry_year','study_year':'1','intake_year':'2027','start_year':'2027',
            'intake_month':'September','start_month':'September','study_mode':'full_time','delivery':'on_campus',
            'work_placement':'false','campus':saved['after']['location'],'residency':residency,
            'duration_months':'36','duration':'3 Years','currency':'GBP'}
        if request.GET.get('intake_start') or any(any(v.strip().casefold()!=value.casefold() for v in request.GET.getlist(key)) for key,value in scope.items() if key in request.GET):
            return unavailable('Select the reviewed three-year full-time September 2027 entry-year option.')
        if any(getattr(course,k)!=v for k,v in saved['after'].items()):return unavailable('The reviewed undergraduate course scope changed.')
        for key in ('applicant_country','scholarship','scholarship_amount','discount','eu_scholarship_confirmed'):
            if key!='applicant_country' and key in request.GET:
                return unavailable('An arbitrary scholarship amount or confirmation cannot override the published pricing rule.')
        countries=request.GET.getlist('applicant_country')
        if len(set(c.strip().casefold() for c in countries))>1:return unavailable('Conflicting applicant-country scope.')
        cache=getattr(request,'_cardiff_ug7_eu_verified',None)
        if cache is not True:
            payload=read_receipt(root);verify_after(root,plan,payload)
            request._cardiff_ug7_eu_verified=True
        calculation=quote(residency,countries[0] if countries else None)
        result=unavailable('')
        result.update(fee_available=True,fee_verified=True,fee_verification_status='verified',
            tuition_fee=calculation['gross'],scholarship=calculation['discount'],net_tuition=calculation['net'],
            tuition_deposit=None,published_total=None,currency='GBP',academic_year='2027/28',fee_basis='annual_tuition',
            comparison_period='annual',fee_scope='entry_year_annual',study_year=1,fee_label='Entry-year annual tuition',
            residency=residency,study_mode='full_time',delivery='on_campus',delivery_country='UK',
            campus=saved['after']['location'],qualification='BA (Hons)',duration_months=36,
            intake_year=2027,intake_month='September',fee_source_url=saved['exact_ucas_option']['url'],
            fee_note=NOTE if calculation['conditional_eu_category'] else 'Published annual international tuition; no confirmed general 2027/28 deduction.',
            intake_status='september2027_ucas_route_published_capacity_unconfirmed',application_open_confirmed=False,
            scholarship_info=NOTE,scholarship_url=plan['funding_source_url'],
            scholarship_status='published_conditional_eligible_eu_price' if calculation['conditional_eu_category'] else 'general_2027_28_deduction_unconfirmed',
            applicant_award_confirmed=False,conditional_scholarship=calculation['conditional_eu_category'],
            eligibility_questions={'scholarship':[],'deposit':[]},scholarship_calculation=calculation,
            deposit_calculation={'available':False,'amount':None,'deadline':None,'source_url':plan['deposit_source_url'],
                'note':'Confirm your exact deposit amount and deadline in the Cardiff Met offer letter.'})
        return result
    except (ValueError,KeyError,OSError,StopIteration,AttributeError,TypeError,ObjectDoesNotExist):
        return unavailable('The guarded seven-course tuition or EU pricing evidence needs rechecking.')
