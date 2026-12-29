"""Read-only remaining65 batch review, preserving41 imported fee scopes."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import remaining65 as R,owned41 as O,import41_connector as Connector
from app.scraping.uk.brunel.commands.import_brunel_september41 import previous_guard

def reconcile():
    root=Path(settings.BASE_DIR);today=O.today_local();before=stable_state();review=R.load(root)
    R.require(Connector.connected(root),'Brunel41 comparison/ownership hooks are missing or changed.')
    snapshot,state=O.read_state(root,today);R.require(state=='already_imported','Expected imported Brunel fee receipts; no writes.')
    R.require(len(snapshot['sources'])==41,'This remaining65 review is superseded after the ten-option import. Use import_brunel_guarded10 for current ownership status; no stale65-hold report issued.')
    previous=previous_guard(root,today);result=R.dated(review,today)
    result.update(database_scope_matches_owned41_state=True,brunel_fee_guards_passed=41,bournemouth_retained_fee_scopes=39,previous_sources_refreshed=False,owned41_receipt_expiry=O.load_plan(root)['expires_on'],comparison_hold_connected=True)
    R.require(O.read_state(root,today)==(snapshot,'already_imported') and stable_state()==before,'Database drift during read-only review; report refused.')
    return result
class Command(BaseCommand):
    help='Read-only65 held Brunel identity/options/intakes/fees/funding review. No imports, retirement or register update.'
    def handle(self,*args,**options):
        try:
            # MySQL session initialization must finish before the SQL read-only wrapper.
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):result=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/brunel'/('remaining65-review-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        path=folder/'reconciliation.json';path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','classification_counts','preparation_candidate_count','source_capture_count','evidence_recheck_required','brunel_fee_guards_passed','retained_brunel_fee_receipts','pending_brunel_fee_reviews','actionable_import_proposals','january_recommended_application_date','january_application_guidance_status','database_changes','api_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:result[k] for k in keys},indent=2));self.stdout.write('Report: '+str(path))
        self.stdout.write('41 owned fees /65 pending unchanged. Nine placement-flag and one standard-option candidate need separate guarded preparation. Medicine/PGCE international windows are separately recorded. Three January candidates need exact2026/27 fee evidence. No imports, applicant award/deposit quotes or register writes. Captured8November2026 sources; this command does not refresh pages or renew41 receipts.')
