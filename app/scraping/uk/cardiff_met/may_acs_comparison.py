"""One-year course tuition; saved conditional examples are never personal awards."""
from datetime import date
from decimal import InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.db import DatabaseError
from django.utils import timezone
from .may_acs_import import read_receipt,verify_after
from .may_acs_preparation import load_plan,FEE
from .may3_review import load_review
from .may_acs_import_rules import CID,scope_error


def comparison_result(course,request,unavailable):
    try:
        if str(course.pk)!=CID or str(course.university_id)!='UK018':return unavailable('Course scope differs from the reviewed May MSc.')
        root=Path(settings.BASE_DIR);plan=load_plan(root,load_review(root))
        today=timezone.now().astimezone(ZoneInfo('Africa/Lagos')).date()
        if not date.fromisoformat(plan['reviewed_on'])<=today<=date.fromisoformat(plan['expires_on']):
            return unavailable('The May 2027 course fee evidence needs rechecking; its review date has not been renewed.')
        error=scope_error(request.GET)
        if error:return unavailable(error)
        if any(getattr(course,k)!=v for k,v in plan['after'].items()):return unavailable('The reviewed May course details changed.')
        if getattr(request,'_may_acs_fee_verified',False) is not True:
            verify_after(root,plan,read_receipt(root))
            request._may_acs_fee_verified=True
        note='Published course tuition before any confirmed scholarship. Conditional EU and Vice Chancellor examples are not applicant awards.'
        deposit_note=plan['deposit']['instruction']
        result=unavailable('')
        result.update(fee_available=True,fee_verified=True,fee_verification_status='verified',
            tuition_fee=17600.0,scholarship=0.0,net_tuition=17600.0,tuition_deposit=None,
            published_total=17600.0,currency='GBP',academic_year='2026/27',fee_basis='full_time_course_fee',
            comparison_period='programme_total',fee_scope='one_year_course',study_year=1,
            fee_label='One-year full-time international MSc course tuition',fee_note=note,
            residency=request.GET.get('residency','INTL').upper(),study_mode='full_time',delivery='on_campus',
            delivery_country='UK',campus='Llandaff Campus',qualification='MSc',duration_months=12,
            intake_year=2027,intake_month='May',fee_source_url=FEE,
            intake_status='may2027_application_availability_unconfirmed',application_status='unconfirmed',
            application_open_confirmed=False,capacity_confirmed=False,
            application_submission_deadline=plan['calendar']['application_deadline_uk'],
            scholarship_info=note,scholarship_url=next(s['url'] for s in plan['sources'] if s['kind']=='funding'),
            scholarship_status='conditional_offer_confirmation_required',applicant_award_confirmed=False,
            conditional_scholarship=True,conditional_funding=plan['funding'],
            eligibility_questions={'scholarship':[],'deposit':[]},
            scholarship_calculation={'gross':17600.0,'discount':0.0,'net':17600.0,'applicant_award_confirmed':False,
                'eligibility_location':'scholarship_page','notes':[note]},
            deposit_calculation={'available':False,'amount':None,'deadline':None,'note':deposit_note,
                'source_url':next(s['url'] for s in plan['sources'] if s['kind']=='deposit')})
        return result
    except (InvalidOperation,ValueError,KeyError,OSError,StopIteration,AttributeError,TypeError,ObjectDoesNotExist,DatabaseError):
        return unavailable('The guarded May MSc tuition receipt or course scope needs rechecking.')
