"""Installed read-only preparation, comparison holds and prior receipt regression."""
import json
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
from app.management.commands.prepare_bcu_corrections16 import reconcile
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
before=stable_state();factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
connection.ensure_connection()
with connection.execute_wrapper(readonly):
    report=reconcile();assert report['assessed']==16 and report['actionable_import_proposals']==0
    assert report['retained_bcu_fee_receipts']==4 and report['pending_bcu_fee_reviews']==180
    assert report['identity_preparation_counts']=={'stored_record_mapping_confirmation_required':9,'stronger_documentary_identity_basis':7}
    for x in report['records']:
        c=Course.objects.get(pk=x['course_id']);assert c.is_active
        assert not x['approved_for_import'] and not x['eligible_for_current_comparison']
        for basis in ['annual','programme_total']:
            req=factory.get('/api/compare-tuition/',dict(destination='UK',programme=c.level,subject=c.title,comparison_basis=basis));req.session={}
            response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
            rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk];assert len(rows)==1
            r=rows[0];assert r['fee_available'] is False
            assert all(r.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation'])
            assert r['eligibility_questions']=={'scholarship':[],'deposit':[]}
    path=Path(settings.BASE_DIR)/'scripts/universities/uk/bcu/test_remaining109.py'
    ns={'__name__':'corrections16_prior_regression','__file__':str(path)};exec(compile(path.read_text(encoding='utf-8'),str(path),'exec'),ns)
    assert ns['calls']==978;calls+=ns['calls']
assert stable_state()==before
print(f'PASS: {calls} real comparison API calls;16 pinned correction proposals remain held, four January receipts and180 pending scopes preserved,74 Birkbeck/55 BIMM guards, prior September/109 findings and duplicate references intact. No database writes. Captured-source preparation dated3November2026; tests do not refresh live sources.')
