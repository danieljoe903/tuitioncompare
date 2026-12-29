"""Read-only all106 Brunel course/intake/fee/funding reconciliation."""
import copy,json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.management.commands.audit_birkbeck_handoff import export_school,stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bournemouth import supported4_evidence as PreviousE
from app.scraping.uk.bournemouth.commands import import_bournemouth_supported4 as PreviousM
from app.scraping.uk.brunel import review106 as R
from app.scraping.uk.brunel.connector import connected

from app.scraping.uk.brunel import owned41 as Owned

def reconcile():
    root=Path(settings.BASE_DIR);before=stable_state();review,baseline=R.load_review(root)
    R.require(connected(root),'Install the Brunel initial quote hold first.')
    R.require(R.normalise_snapshot(Owned.normalize_snapshot(root,export_school('UK015'),R.today_local()))==R.normalise_snapshot(baseline),'Brunel database/export scope drift; re-export before any import. Nothing overwritten.')
    previous,previous_state=PreviousM.read_state(PreviousE.load_plan(root),PreviousE.load_plan(root)['records'],root,R.today_local())
    R.require(previous_state=='already_imported','Expected39 retained Bournemouth fee scopes.')
    result=copy.deepcopy(review);result.update(R.dated_status(review,R.today_local()))
    result.update(database_scope_matches_export=True,comparison_initial_hold_connected=True,source_capture_count=len(review['sources']),bournemouth_retained_fee_scopes=len(previous['sources']),previous_sources_refreshed=False)
    retained=Owned.retained_count(root,R.today_local());result.update(retained_brunel_fee_receipts=retained,pending_brunel_fee_reviews=106-retained,imported_fee_scopes=retained)
    R.require(stable_state()==before,'Database changed during read-only review; report refused.')
    R.require(R.normalise_snapshot(Owned.normalize_snapshot(root,export_school('UK015'),R.today_local()))==R.normalise_snapshot(baseline),'Brunel scope changed during review; report refused.')
    return result
class Command(BaseCommand):
    help='Read-only106-course Brunel identity, exact option, intake, international fee, scholarship and deposit assessment. No apply option.'
    def handle(self,*args,**options):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):result=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/brunel'/('review106-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        path=folder/'reconciliation.json';path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','classification_counts','documentary_next_intake_candidate_count','retained_brunel_fee_receipts','pending_brunel_fee_reviews','actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','database_scope_matches_export','bournemouth_retained_fee_scopes','source_capture_count','evidence_recheck_required','january_recommended_application_date','january_application_guidance_status','database_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:result[k] for k in keys},indent=2));self.stdout.write('Report: '+str(path))
        self.stdout.write('41 documentary September2027 candidates; imported scopes and remaining holds reconciled. January2027 recommended apply-by13November2026 is not a capacity guarantee. No imports, award deductions, applicant deposit quotes or register changes. Captured-source review only; this command does not refresh live pages.')
