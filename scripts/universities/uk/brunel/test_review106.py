"""Read-only installed comparison endpoint check. Run through manage.py shell."""
import contextlib,io,json
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel.commands.review_brunel106 import reconcile
from app.scraping.uk.bournemouth import supported4_guard as PreviousGuard
before=stable_state();factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
connection.ensure_connection()
with connection.execute_wrapper(readonly):
    review=reconcile();assert review['assessed']==106 and review['bournemouth_retained_fee_scopes']==39
    courses=list(Course.objects.filter(university_id='UK015'));assert len(courses)==106
    for course in courses:
        for basis in ['annual','programme_total']:
            request=factory.get('/api/compare-tuition/',dict(destination='UK',programme=course.level,subject=course.title,comparison_basis=basis,intake_year='2027',intake_month='September'))
            request.session={'scholarship_eligibility':{'UK015':{course.pk:{'answers':{'applicant_award_confirmed':True,'confirmed_award_amount':'6000','confirmed_deposit_balance':'3000'}}}}}
            response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
            rows=[row for row in json.loads(response.content)['results'] if row['course_id']==course.pk];assert len(rows)==1
            row=rows[0];assert row['fee_available'] is False
            assert all(row.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation'])
    assert calls==212
    previous=Path(settings.BASE_DIR)/'scripts/universities/uk/bournemouth/test_supported4.py'
    namespace={'__file__':str(previous),'__name__':'brunel_previous_regression'}
    with contextlib.redirect_stdout(io.StringIO()):exec(compile(previous.read_text(encoding='utf-8'),str(previous),'exec'),namespace)
    # Its public verify() returns a documented result and is called once by the script.
    assert stable_state()==before
print('PASS:212 Brunel comparison calls plus the installed Bournemouth39-scope regression; all106 held,212 tuition rows and both legacy scholarships preserved. No database writes or live source refresh. Captured assessment7November2026; tests do not renew deadlines.')
