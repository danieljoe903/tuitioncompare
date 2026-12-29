"""Prepare41 exact September options and conditional funding; no apply mode."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel.commands.review_brunel106 import reconcile as initial_reconcile
from app.scraping.uk.brunel import september41 as E
from datetime import datetime
from zoneinfo import ZoneInfo
def today_local():return datetime.now(ZoneInfo("Africa/Lagos")).date()

def reconcile(use_reviewed=False,fetch=None):
    root=Path(settings.BASE_DIR);before=stable_state();initial=initial_reconcile();plan=E.load_plan(root)
    E.require(initial['assessed']==106 and initial['retained_brunel_fee_receipts'] in (0,41) and initial['bournemouth_retained_fee_scopes']==39,'Expected initial106 hold and39 Bournemouth fee scopes.')
    E.require({r['course_id'] for r in initial['records'] if r['documentary_next_intake_candidate']}==E.IDS,'Initial41 candidate partition changed.')
    checks=E.revalidate(plan,root,today_local(),use_reviewed,fetch=fetch)
    result=E.report(plan,checks,today_local())
    result.update(retained_brunel_fee_receipts=initial['retained_brunel_fee_receipts'],outstanding_brunel_fee_reviews=106-initial['retained_brunel_fee_receipts'],fee_import_state='already_imported' if initial['retained_brunel_fee_receipts'] else 'import_pending')
    result.update(database_scope_matches_initial_review=True,comparison_initial_hold_connected=initial['comparison_initial_hold_connected'],bournemouth_retained_fee_scopes=39,other65_outstanding_reasons=[dict(course_id=r['course_id'],classification=r['classification'],reason=r['reason']) for r in initial['records'] if r['course_id'] not in E.IDS])
    E.require(len(result['other65_outstanding_reasons'])==65,'Remaining65 scope changed.')
    E.require(stable_state()==before,'Database changed during preparation; no report issued.')
    return result
class Command(BaseCommand):
    help='Read-only41-route September2027 fee and conditional scholarship preparation. No imports, comparison activation or register update.'
    def add_arguments(self,parser):parser.add_argument('--use-reviewed-source-review',action='store_true',help='Permit unexpired captures only after network unavailability/403/429. Never bypass observed changes, redirects,404/500 or expiry.')
    def handle(self,*args,**options):
        self.stdout.write('Checking106-course ownership,41 exact options and54 pinned official sources. No database writes.')
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):result=reconcile(options['use_reviewed_source_review'])
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/brunel'/('september41-preparation-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        path=folder/'reconciliation.json';path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        summary={k:result[k] for k in ['assessed','assessment_date','run_date','level_counts','supported_fee_preparation_count','source_status_counts','eu_ug_arithmetic_conflict_count','funding_preparation_status','funding_source_blockers','deposit_source_blockers','retained_brunel_fee_receipts','outstanding_brunel_fee_reviews','actionable_import_proposals','evidence_recheck_required','bournemouth_retained_fee_scopes','database_changes','api_changes','combined_register_changed','status']}
        self.stdout.write(json.dumps(summary,indent=2));self.stdout.write('Report: '+str(path))
        self.stdout.write('PG: separateGBP6000/GBP4000 conditional reductions; UG: eligibleEU GBP5000 or Beaconhouse20%, never summed. Seven EU high-band net amounts and alumni stacking remain held for source conflicts. No applicant award, deposit balance or imported quote created. Imported scopes and remaining comparison holds are preserved.')
