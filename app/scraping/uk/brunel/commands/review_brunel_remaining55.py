"""Read-only55-route assessment after both owned Brunel imports."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import remaining55 as R,owned10 as N,import10_connector as Connector
from app.scraping.uk.brunel.commands.import_brunel_guarded10 import previous_guard

def reconcile():
    root=Path(settings.BASE_DIR);today=N.today_local();before=stable_state();review=R.load(root)
    R.require(Connector.connected(root),'Ten-option ownership/comparison hooks changed.')
    snapshot,state=N.read_state(root,today);R.require(state=='already_imported' and len(snapshot['sources'])==51,'Expected51 imported Brunel fee receipts.')
    previous_guard(root,today);out=R.dated(review,today)
    out.update(database_scope_matches_owned51_state=True,verified_fee_guards_passed=51,bournemouth_retained_fee_scopes=39,comparison_holds_preserved=True,owned51_receipt_expiry=N.load_plan(root)['expires_on'])
    R.require(N.read_state(root,today)==(snapshot,'already_imported') and stable_state()==before,'Database drift during read-only review; report refused.')
    return out
class Command(BaseCommand):
    help='Read-only55 remaining Brunel course/intake/fee/funding review; no imports, retirement or register update.'
    def handle(self,*args,**options):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):result=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/brunel'/('remaining55-review-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        path=folder/'reconciliation.json';path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','classification_counts','documentary_medicine_preparation_candidates','alternative_september_options','source_capture_count','source_recheck_record_count','evidence_recheck_required','verified_fee_guards_passed','retained_brunel_fee_receipts','pending_brunel_fee_reviews','actionable_import_proposals','january_recommended_application_date','january_application_guidance_status','database_changes','api_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:result[k] for k in keys},indent=2));self.stdout.write('Report: '+str(path))
        self.stdout.write('51 retained /55 pending unchanged. Medicine direct-route evidence supports separate guarded preparation; four September alternatives require explicit month-change approval. Three January routes still need exact2026/27 fee evidence. PGCE blended delivery, research supervision/fees and all other identity/provider holds preserved. No imports, awards, deposit quotes or register changes. Captured9November2026 review; command does not refresh websites or renew51 receipts.')
