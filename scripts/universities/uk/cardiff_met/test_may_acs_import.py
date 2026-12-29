"""Run with manage.py shell after apply: real read-only endpoint checks."""
import json
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from django.utils import timezone
from app.models import Course
from app.scraping.uk.cardiff_met.audit_select_guard import read_only
from app.scraping.uk.cardiff_met.may3_review import load_review
from app.scraping.uk.cardiff_met.may_acs_preparation import load_plan,CID
from app.scraping.uk.cardiff_met.may_acs_import import read_receipt,verify_after,snapshot,digest
from app.scraping.uk.cardiff_met.may_acs_patch import checked_files
from app.scraping.uk.cardiff_met.commands.audit_cardiff_met import build_audit
root=Path(settings.BASE_DIR);plan=load_plan(root,load_review(root));factory=RequestFactory()
endpoint=resolve('/api/compare-tuition/');calls=0
original,staged=checked_files(root)
assert original==staged,'May comparison/audit hooks are not installed'

def compare(course,**changes):
    global calls
    query={'destination':'UK','programme':course.level,'subject':course.title,'intake_year':'2027','intake_month':'May',
        'academic_year':'2026/27','comparison_basis':'programme_total','study_year':'1',**changes}
    request=factory.get('/api/compare-tuition/',query);request.session={}
    response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
    assert response.status_code==200,(course.pk,response.status_code)
    calls+=1
    rows=[r for r in json.loads(response.content)['results'] if r['course_id']==course.pk]
    assert len(rows)<=1,(course.pk,rows)
    return rows[0] if rows else None

connection.ensure_connection()
with connection.execute_wrapper(read_only):
    before=digest(snapshot());receipt=read_receipt(root)
    verify_after(root,plan,receipt,preserve_others=True)
    audit=build_audit(root,timezone.now())
    assert (audit['verified_international_fee_receipts'],audit['outstanding_active_fee_reviews'])==(48,160)
    course=Course.objects.get(pk=CID)
    today=timezone.now().astimezone(ZoneInfo('Africa/Lagos')).date()
    current=date.fromisoformat(plan['reviewed_on'])<=today<=date.fromisoformat(plan['expires_on'])
    for query in ({},{'residency':'EU'},{'residency':'EU','applicant_country':'France'},
        {'residency':'INTL','applicant_country':'Nigeria'}):
        row=compare(course,**query)
        if current:
            assert row and row['fee_available'] is True,row
            assert (row['tuition_fee'],row['scholarship'],row['net_tuition'])==(17600,0,17600),row
            assert row['fee_basis']=='full_time_course_fee' and row['comparison_period']=='programme_total'
            assert row['tuition_deposit'] is None and row['applicant_award_confirmed'] is False
            assert row['application_status']=='unconfirmed' and row['application_open_confirmed'] is False
            assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
            assert 'offer letter' in row['deposit_calculation']['note']
        else:assert row is None or not row['fee_available'],'Expired evidence produced a quote'
    for mismatch in ({'comparison_basis':'annual'},{'academic_year':'2027/28'},{'intake_month':'September'},
        {'duration_months':'18'},{'study_year':'2'},{'residency':['INTL','EU']},{'scholarship':'3500'},
        {'eu_scholarship_confirmed':'true'},{'tuition_deposit':'8800'},{'intake_start':'2027-05-17'}):
        row=compare(course,**mismatch)
        assert row is None or (not row['fee_available'] and row.get('tuition_fee') is None),row
    assert digest(snapshot())==before,'The API verification wrote database rows'
print(f'PASS: {calls} comparison API calls; one May MSc signed fee scope, 48 verified/160 pending, prior47 audit and MBA retirement passed. No writes or live refresh; expired evidence cannot quote.')
