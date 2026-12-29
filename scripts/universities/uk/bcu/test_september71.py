"""Read-only installed comparison checks; no fresh sources or user database writes."""
import json
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,TuitionSource
from app.management.commands.review_bcu_september71_fees import reconcile
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
before=stable_state();factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
connection.ensure_connection()
with connection.execute_wrapper(readonly):
    report=reconcile();assert report['assessed']==71 and report['january_fee_guards_passed']==4;assert report['actionable_import_proposals']==0
    for s in report['records']:
        c=Course.objects.get(pk=s['course_id'])
        for basis in ['annual','programme_total']:
            req=factory.get('/api/compare-tuition/',dict(destination='UK',programme=c.level,subject=c.title,comparison_basis=basis,intake_year='2027',intake_month='September'));req.session={};response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
            found=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk];assert len(found)==1,(c.pk,found);r=found[0];assert r['fee_available'] is False
            assert all(r.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']);assert r['eligibility_questions']=={'scholarship':[],'deposit':[]}
    assert TuitionSource.objects.filter(tuition__course__university_id='UK012').count()==4
    # Keep all earlier installed January/funding/deadline and university regressions.
    path=Path(settings.BASE_DIR)/'scripts/universities/uk/bcu/test_guarded4.py'
    ns={'__name__':'september71_prior_regression','__file__':str(path)};exec(compile(path.read_text(encoding='utf-8'),str(path),'exec'),ns);assert ns['calls']==618;calls+=ns['calls']
assert stable_state()==before
print(f'PASS: {calls} real comparison API calls; all71 September routes remain quote-free, four imported January scopes and180 pending records preserved, 74 Birkbeck/55 BIMM receipt guards, missing tuition rows unchanged. No database writes. Captured evidence assessed3November2026; tests do not refresh sources.')
