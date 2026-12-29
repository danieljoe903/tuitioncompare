"""Read-only identity/intake and documentary fee/funding review for all126 Newman rows."""
import copy,json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.management.commands.audit_birkbeck_handoff import export_school,stable_state
from app.scraping.uk.bcu import retirement_service as Previous,duplicate_references as Ref
from app.scraping.uk.newman import review126 as N
from app.scraping.uk.newman.guarded_connector import connected
from app.scraping.uk.newman.guarded6 import normalise_owned,owned_ids
# Newman guarded-six owned scope v1

def reconcile():
    root=Path(settings.BASE_DIR);before=stable_state();r,baseline,funding,observations=N.load_review(root)
    if not connected(root):raise ValueError('Install the Newman initial quote hold first.')
    current=export_school('UK013');current=normalise_owned(current,baseline)
    if N.normalise_snapshot(current)!=N.normalise_snapshot(baseline):raise ValueError('Newman database/export scope drift; re-export and review before any import. Nothing overwritten.')
    guards=Previous.fee_guards()
    # Full prior BCU ownership/inventory remains checked, including retirements.
    previous=Previous.inspect(root)
    if previous['journal']['state']!='retired':raise ValueError('Expected the preserved BCU three-alias retirement.')
    result=copy.deepcopy(r);result.update(N.dated_status(r,N.today_local()))
    result.update(database_scope_matches_export=True,comparison_initial_hold_connected=True,prior_fee_guards=guards,retained_newman_fee_receipts=len(owned_ids()),pending_newman_fee_reviews=126-len(owned_ids()),current_owned_import_ids=sorted(owned_ids()),original_review_findings_are_historical=True,funding_review=funding,legacy_scholarship_source_conflict_count=1,source_capture_count=len(r['source_receipts']),successful_source_captures=sum(not x.get('error') for x in r['source_receipts'].values()))
    if stable_state()!=before or N.normalise_snapshot(normalise_owned(export_school('UK013'),baseline))!=N.normalise_snapshot(baseline):raise ValueError('Read-only review changed or raced database state; report refused.')
    return result
class Command(BaseCommand):
    help='Read-only126-course Newman identity/intake, exact option, fee, scholarship and deposit review. No apply option.'
    def handle(self,*args,**options):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(Ref.readonly):r=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/newman'/('review126-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);path=folder/'reconciliation.json';path.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','classification_counts','documentary_january_PGT_candidate_ids','documentary_fee_proposal_count','actionable_import_proposals','verified_international_fee_receipts','legacy_scholarship_source_conflict_count','prior_fee_guards','database_scope_matches_export','source_capture_count','evidence_recheck_required','database_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:r[k] for k in keys if k in r},indent=2));self.stdout.write('Report: '+str(path));self.stdout.write('Original126-record assessment retained; current owned import IDs/counts are reported separately. Historical candidate findings do not renew imports or open applications. Scholarship106 source conflict retained; deposit is offer-specific, not automatically50%. No imports, database/register changes, scheduler or frontend changes. Captured factual/source-JSON review; sources are not refreshed by this command.')
