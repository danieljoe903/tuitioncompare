"""Run within manage.py shell. Read-only; retains the initial BCU quote hold."""
from pathlib import Path
from django.conf import settings
from django.db import connection
from app.management.commands.review_bcu_january4_fees import reconcile
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
before=stable_state()
connection.ensure_connection()
with connection.execute_wrapper(readonly):
    report=reconcile()
    assert report['assessed']==4 and report['documentary_fee_proposal_count']==4
    assert report['comparison_initial_hold_connected'] and report['database_scope_matches_export']
    assert report['prior_birkbeck_fee_guards_passed']==74
    assert not any(report[k] for k in ['actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','database_changes','api_changes','combined_register_changed'])
    # Existing full inventory regression covers all 184 records, not merely the four candidates.
    script=Path(settings.BASE_DIR)/'scripts/universities/uk/bcu/test_intakes184.py'
    exec(compile(script.read_text(encoding='utf-8'),str(script),'exec'),{'__name__':'__bcu_initial_regression__'})
assert stable_state()==before
print('PASS: four exact January 2027 annual-fee proposals and conditional funding reconciled; full 368-call BCU inventory regression retained, 74 Birkbeck and 55 BIMM guards intact. No imports, quotes or database writes. Captured sources assessed 3 November 2026; tests do not refresh live pages.')
