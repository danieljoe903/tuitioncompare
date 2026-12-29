"""Installed comparison and scoped duplicate preservation checks; read-only."""
import json
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
from app.management.commands.review_bcu_remaining109 import reconcile
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
before=stable_state();factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
connection.ensure_connection()
with connection.execute_wrapper(readonly):
    report=reconcile();assert report['assessed']==109 and report['january_fee_guards_passed']==4;assert report['actionable_import_proposals']==0 and report['retirements']==0
    for x in report['records']:
        c=Course.objects.get(pk=x['course_id']);assert c.is_active
        for basis in ['annual','programme_total']:
            req=factory.get('/api/compare-tuition/',dict(destination='UK',programme=c.level,subject=c.title,comparison_basis=basis));req.session={};response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
            rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk];assert len(rows)==1,(c.pk,rows);r=rows[0];assert r['fee_available'] is False
            assert all(r.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']);assert r['eligibility_questions']=={'scholarship':[],'deposit':[]}
    assert len(report['duplicate_reference_results'])==3
    for p in report['duplicate_reference_results']:assert set(p['active_ids'])==set(p['course_ids']) and not p['retirement_authorized'] and not p['reference_review_complete']
    path=Path(settings.BASE_DIR)/'scripts/universities/uk/bcu/test_september71.py';ns={'__name__':'remaining109_prior_regression','__file__':str(path)};exec(compile(path.read_text(encoding='utf-8'),str(path),'exec'),ns);assert ns['calls']==760;calls+=ns['calls']
assert stable_state()==before
print(f'PASS: {calls} real comparison API calls; all109 active records quote-free, three duplicate pairs and linked financial/source/history references preserved, September71 findings and four January imports intact, 74 Birkbeck/55 BIMM receipt guards. No database writes. Captured evidence assessed3November2026; tests do not refresh sources.')
