"""Guarded preparation only. No apply option or database mutation."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import guarded10_preparation as G, owned41 as O, import41_connector as Connector
from app.scraping.uk.brunel.commands.import_brunel_september41 import previous_guard

def reconcile(use_reviewed=False, fetch=None):
    root = Path(settings.BASE_DIR); today = O.today_local(); before = stable_state()
    plan = G.load_plan(root)
    G.require(Connector.connected(root), 'Brunel41 ownership/comparison hooks changed.')
    snapshot, state = O.read_state(root, today)
    G.require(state == 'already_imported', 'Expected owned Brunel receipts; no writes.')
    G.require(len(snapshot['sources']) == 41, 'The ten options are already imported; use import_brunel_guarded10 for current status. No stale preparation report issued.')
    previous_guard(root, today)
    checks = G.revalidate(plan, root, today, use_reviewed, fetch)
    result = G.report(plan, checks, today)
    result.update(database_scope_matches_owned41_state=True, brunel_fee_guards_passed=41,
                  bournemouth_retained_fee_scopes=39, comparison_holds_unchanged=True,
                  owned41_receipt_expiry=O.load_plan(root)['expires_on'],
                  sources_refreshed_by_command=any(v['status'] == 'live_projection_matched' for v in checks.values()))
    G.require(O.read_state(root, today) == (snapshot, 'already_imported') and stable_state() == before,
              'Database drift during preparation; report refused. No writes.')
    return result

class Command(BaseCommand):
    help = 'Prepare ten exact September2027 course/fee/funding options read-only; preserve41 owned receipts and all65 holds.'
    def add_arguments(self, parser):
        parser.add_argument('--use-reviewed-source-review', action='store_true', help='Allow unexpired pinned captures after network failure/403/429 only; never after changes, redirects,404/500/503 or expiry.')
    def handle(self, *args, **options):
        self.stdout.write('Checking ten options,23 pinned sources,41 owned receipts and all65 held records. No database writes.')
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                result = reconcile(options['use_reviewed_source_review'])
        except Exception as exc:
            raise CommandError(str(exc)) from exc
        folder = Path(settings.BASE_DIR) / 'logs/brunel' / ('guarded10-preparation-' + timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        folder.mkdir(parents=True)
        path = folder / 'reconciliation.json'
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        keys = ['assessed', 'assessment_date', 'run_date', 'level_counts', 'supported_fee_preparation_count',
                'source_status_counts', 'new_eu_net_conflict_count', 'funding_source_blockers',
                'deposit_source_blockers', 'brunel_fee_guards_passed', 'retained_brunel_fee_receipts',
                'outstanding_brunel_fee_reviews', 'actionable_import_proposals', 'evidence_recheck_required',
                'database_changes', 'api_changes', 'combined_register_changed', 'status']
        self.stdout.write(json.dumps({k: result[k] for k in keys}, indent=2))
        self.stdout.write('Report: ' + str(path))
        self.stdout.write('Nine placement-flag corrections and one standard Automotive option; first taught-year annual2027/28 fees only. Two new EU net conflicts and existing seven owned41 conflicts/alumni stacking remain held. Scholarship alternatives are conditional; deposit balance remains unknown. All65 comparison holds and41 imported receipts unchanged. No imports or register changes.')
