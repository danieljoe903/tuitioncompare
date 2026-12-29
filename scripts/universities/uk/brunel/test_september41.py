"""Read-only current database/API preservation check. No source refresh or award writes."""
import json,contextlib,io
from pathlib import Path
from django.conf import settings
from django.db import connection
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import september41 as E
from app.scraping.uk.brunel.commands.review_brunel106 import reconcile
root=Path(settings.BASE_DIR);before=stable_state();connection.ensure_connection()
with connection.execute_wrapper(readonly):
    initial=reconcile();plan=E.load_plan(root)
    assert initial['assessed']==106 and initial['retained_brunel_fee_receipts']==0 and initial['bournemouth_retained_fee_scopes']==39
    assert {r['course_id'] for r in initial['records'] if r['documentary_next_intake_candidate']}==E.IDS
    assert all(not r['import_authorized'] and not r['scholarship_quote_approved'] for r in plan['records'])
    previous=root/'scripts/universities/uk/brunel/test_review106.py';namespace={'__name__':'brunel41_prior_inventory_regression','__file__':str(previous)}
    with contextlib.redirect_stdout(io.StringIO()):exec(compile(previous.read_text(encoding='utf-8'),str(previous),'exec'),namespace)
    assert namespace['calls']==212
    assert stable_state()==before
print('PASS:212 Brunel comparison calls plus the installed Bournemouth regression;41 prepared/65 other reasons retained,all106 remain held,212 tuition rows and legacy funding preserved. No imports,award deductions,deposit quotes,database/register writes or live source refresh.')
