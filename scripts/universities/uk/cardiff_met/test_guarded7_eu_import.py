"""Run through manage.py shell after applying: real read-only comparison API checks."""
import json
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from django.utils import timezone
from app.models import Course
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.cardiff_met.guarded7_preparation import IDS,load_plan
from app.scraping.uk.cardiff_met.guarded7_eu_import import read_receipt,verify_after,digest
from app.scraping.uk.cardiff_met.guarded7_eu_patch import patch_views,patch_audit
from app.scraping.uk.cardiff_met.commands.review_cardiff_met_remaining168 import snapshot
from app.scraping.uk.cardiff_met.commands.audit_cardiff_met import build_audit

root=Path(settings.BASE_DIR)
plan=load_plan(root)
factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
assert patch_views((root/'app/views.py').read_bytes())==(root/'app/views.py').read_bytes()
path=root/'app/scraping/uk/cardiff_met/commands/audit_cardiff_met.py'
assert patch_audit(path.read_bytes())==path.read_bytes()


def compare(course,**changes):
    global calls
    query={'destination':'UK','programme':course.level,'subject':course.title,'intake_year':'2027',
        'intake_month':'September','academic_year':'2027/28','comparison_basis':'annual','study_year':'1',**changes}
    request=factory.get('/api/compare-tuition/',query);request.session={}
    response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
    assert response.status_code==200,(course.pk,response.status_code)
    calls+=1
    rows=[r for r in json.loads(response.content)['results'] if r['course_id']==course.pk]
    assert len(rows)<=1,(course.pk,rows)
    return rows[0] if rows else None


connection.ensure_connection()
with connection.execute_wrapper(readonly):
    before=digest(snapshot())
    receipt=read_receipt(root)
    verify_after(root,plan,receipt)
    audit=build_audit(root,timezone.now())
    assert audit['verified_international_fee_receipts']==47 and audit['outstanding_active_fee_reviews']==161
    for course in Course.objects.filter(pk__in=IDS).order_by('pk'):
        for query,net,deduction in (({},16000,0),({'residency':'EU'},9790,6210),
            ({'residency':'EU','applicant_country':'DE'},9790,6210),
            ({'residency':'EU','applicant_country':'Ireland'},16000,0),
            ({'residency':'INTL','applicant_country':'France'},16000,0)):
            row=compare(course,**query)
            assert row and row['fee_available'] is True,(course.pk,row)
            assert (row['tuition_fee'],row['scholarship'],row['net_tuition'])==(16000,deduction,net),(course.pk,row)
            assert row['tuition_deposit'] is None and row['applicant_award_confirmed'] is False
            assert row['published_total'] is None and row['fee_basis']=='annual_tuition'
            assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
        for mismatch in ({'study_year':'2'},{'academic_year':'2026/27'},{'comparison_basis':'programme_total'},
            {'residency':'EU','scholarship':'6210'},{'residency':'EU','applicant_country':['DE','IE']},{'residency':['EU','INTL']}):
            row=compare(course,**mismatch)
            assert row is None or (not row['fee_available'] and row.get('tuition_fee') is None),(course.pk,row)
    assert digest(snapshot())==before,'API verification changed database rows.'
print(f'PASS: {calls} comparison API calls; seven annual international fees with conditional eligible-EU pricing; 47 verified / 161 pending; prior40 audit and signed MBA retirement passed. No writes or live source refresh. Expired evidence requires review.')
