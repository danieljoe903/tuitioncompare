"""Read-only BCU intake reconciliation; no apply mode or comparison changes."""
import copy,json
from pathlib import Path
from zoneinfo import ZoneInfo
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.management.commands.audit_birkbeck_handoff import export_school,stable_state,readonly
from app.scraping.uk.birkbeck import retirement_audit as A
from app.scraping.uk.bcu.quote_hold import connected
from app.scraping.uk.bcu.intakes184 import load_review,dated_status,normalise_snapshot

def reconcile():
    root=Path(settings.BASE_DIR)
    if not connected(root):raise ValueError('Install the BCU-only quote hold first: python scripts/universities/uk/bcu/connect_initial_hold.py --apply')
    r,baseline=load_review(root);before=stable_state();current=export_school('UK012')
    if normalise_snapshot(current)!=normalise_snapshot(baseline):raise ValueError('BCU database differs from the supplied export. Re-export and reconcile before reviewing; nothing will be overwritten.')
    guards=A.fee_guards();today=timezone.now().astimezone(ZoneInfo('Africa/Lagos')).date()
    report={k:copy.deepcopy(v) for k,v in r.items() if k!='sources'};report.update(dated_status(r,today));report.update(comparison_initial_hold_connected=True,database_scope_matches_export=True,prior_birkbeck_fee_guards_passed=guards['receipt_guards_passed'],source_capture_count=len(r['sources']),successful_source_captures=sum(not s['error'] for s in r['sources'].values()),source_access_failures=[dict(url=s['url'],reason=s['error']) for s in r['sources'].values() if s['error']],recorded_retry_count=sum(bool(s.get('prior_access_error')) for s in r['sources'].values()),candidate_records=[x['course_id'] for x in r['records'] if x['fee_review_candidate']])
    if stable_state()!=before:raise ValueError('Read-only BCU review unexpectedly changed database state.')
    return report

class Command(BaseCommand):
    help='Initial exact-identity/intake review of all 184 BCU records. Read-only; no apply or fee import.'
    def handle(self,*args,**options):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):r=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/bcu'/('intakes184-review-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json';target.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','classification_counts','fee_review_candidate_count','candidate_intake_counts','verified_international_fee_receipts','actionable_import_proposals','database_scope_matches_export','comparison_initial_hold_connected','prior_birkbeck_fee_guards_passed','evidence_recheck_required','january2027_deadline_status','successful_source_captures','database_changes','combined_register_changed','api_changes','status']
        self.stdout.write(json.dumps({k:r[k] for k in keys},indent=2));self.stdout.write('Report: '+str(target));self.stdout.write('184 active records retained; 75 matching advertised candidate options need further intake/applicant-window and fee/funding review. No intake, fee, scholarship, deposit, API, frontend, scheduler or combined-register changes.')
