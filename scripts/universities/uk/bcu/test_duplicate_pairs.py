"""Read-only pair/reference preservation plus the existing MBA comparison suite."""
from pathlib import Path
import json
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
from app.management.commands.review_bcu_duplicate_pairs import reconcile
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu import duplicate_pairs as P,duplicate_references as D
before=stable_state();calls=0;factory=RequestFactory();endpoint=resolve('/api/compare-tuition/')
connection.ensure_connection()
with connection.execute_wrapper(D.readonly):
    r=reconcile();assert r['pairs_assessed']==3 and r['records_assessed']==6
    assert r['retained_bcu_fee_receipts']==5 and r['pending_bcu_fee_reviews']==179
    assert r['fee_guards']['bcu_fee_receipts_passed']==5 and r['fee_guards']['full_bcu_scope_guard_passed']
    assert r['fee_guards']['birkbeck_receipt_guards']==74 and r['fee_guards']['bimm_receipt_guards']==55
    assert not r['canonical_selection_approved'] and not r['retirement_proposal_ready'] and r['retirements']==0
    for p in r['pairs']:
        assert not p['retirement_authorized'] and p['canonical_id'] is None and p['retire_id'] is None
        assert p['baseline_tuition_ids_preserved'] and 'level' in p['field_differences']
        for cid in p['course_ids']:
            c=Course.objects.get(pk=cid);assert c.is_active
            financial=p['financial_review'][cid];targets=r['linked_reference_targets'][cid]
            assert set(targets['tuition'])=={t['tuition_id'] for t in financial['tuition_rows']}
            assert set(targets['source'])=={s['source_id'] for t in financial['tuition_rows'] for s in t['source_records']}
            assert set(targets['audit'])=={a['audit_id'] for a in financial['history_records']}
            for basis in ['annual','programme_total']:
                req=factory.get('/api/compare-tuition/',dict(destination='UK',programme=c.level,subject=c.title,comparison_basis=basis));req.session={};response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
                rows=[x for x in json.loads(response.content)['results'] if x['course_id']==cid];assert len(rows)==1
                row=rows[0];assert row['fee_available'] is False
                assert all(row.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']);assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
    path=Path(settings.BASE_DIR)/'scripts/universities/uk/bcu/test_supported_mba.py';ns={'__name__':'duplicate_prior_regression','__file__':str(path)}
    exec(compile(path.read_text(encoding='utf-8'),str(path),'exec'),ns);assert ns['calls']==393;calls+=ns['calls']
assert stable_state()==before
print(f'PASS: {calls} real comparison API calls; three MRes pairs/six active rows, linked tuition/source/history inventories and five BCU/74 Birkbeck/55 BIMM receipts preserved. No canonical choice, retirement, database or register writes. Captured evidence dated3November2026; tests do not refresh live pages.')
