"""Guarded preparation of one existing May 2027 MSc record; no import."""
from datetime import timezone as utc
from pathlib import Path
from zoneinfo import ZoneInfo
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.utils import timezone
from ..audit_select_guard import read_only
from ..may3_review import load_review, reconcile, require
from ..remaining168_review import load_review as load_prior
from ..may_acs_preparation import load_plan, prepare, CID
from ..may_acs_access_review import checked_sources
from .prepare_cardiff_met_may_acs import validate_database
from ..mba_retirement import load_baseline, load_receipt, db_review, financial_state, expected_after
from .review_cardiff_met_remaining168 import snapshot
from .audit_cardiff_met import build_audit
from .import_cardiff_met_january4 import save_report


class Command(BaseCommand):
    help = 'Separate read-only May MSc preparation with an explicit, dated UCAS HTTP403 capture-review option.'

    def add_arguments(self, parser):
        parser.add_argument('--use-reviewed-ucas-access-review',action='store_true',
            help='Use the pinned exact May UCAS capture only after local HTTP403, through 15 December. This does not confirm application opening.')
        parser.add_argument('--use-reviewed-source-review',action='store_true',
            help='Use unexpired 8 December captures only after two network failures. HTTP errors, redirects and changed pages remain blocked.')

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        now = timezone.now().astimezone(utc.utc)
        folder = root/'logs/cardiff-met'/now.strftime('may-acs-access-preparation-%Y%m%dT%H%M%S%fZ')
        folder.mkdir(parents=True)
        path = folder/'reconciliation.json'
        report = {'university_id':'UK018','course_id':CID,'run_at':now.isoformat(),
            'database_changes':False,'csv_changes':False,'comparison_changes':False,'combined_register_changed':False,
            'imports_authorised':False,'actionable_import_proposals':0,'confirmed_applicant_awards_created':0,
            'applicant_deposit_quotes_created':0,'source_reviews_renewed':False,'prior_fee_receipt_dates_unchanged':True,
            'reviewed_access_fallback_requested':options['use_reviewed_source_review'],
            'reviewed_ucas_access_requested':options['use_reviewed_ucas_access_review']}
        try:
            review, prior = load_review(root), load_prior(root)
            plan = load_plan(root,review)
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                before, _ = validate_database(root,now,review,prior)
            self.stdout.write('Checking the exact May MSc option, nine pinned sources, 47 fee receipts and the signed MBA retirement. No database writes.')
            checks = checked_sources(root,plan,now.astimezone(ZoneInfo('Africa/Lagos')).date(),
                use_reviewed=options['use_reviewed_source_review'],use_ucas_review=options['use_reviewed_ucas_access_review'])
            finished = timezone.now().astimezone(utc.utc)
            with connection.execute_wrapper(read_only):
                after, assessment = validate_database(root,finished,review,prior)
                require(before == after, 'Cardiff Met records changed during source checking; repeat preparation.')
                report.update(prepare(plan,review,assessment,checks,finished))
            row = report['records'][0]
            row['current_tuition_rows_preserved'] = [r for r in before['tuitions'] if r['course_id'] == CID]
            tids = {r['id'] for r in row['current_tuition_rows_preserved']}
            row['current_tuition_sources_preserved'] = [r for r in before['sources'] if r['tuition_id'] in tids]
            row['current_tuition_audits_preserved'] = [r for r in before['audits'] if r['tuition_id'] in tids]
            report.update(reviewed_ucas_capture_used=any(c['status']=='reviewed_ucas_capture_after_http403' for c in checks),
                finished_at=finished.isoformat(),financial_snapshot_unchanged=True,
                retired_duplicate_preserved=True,source_count=len(plan['sources']))
        except (OSError,ValueError,KeyError,DatabaseError) as exc:
            report.update(status='blocked',reason=str(exc))
            save_report(path,report)
            raise CommandError(f'{exc} Report {path}') from exc
        save_report(path,report)
        self.stdout.write(f"Cardiff Met May MSc: {report['status']}. Prepared {report['supported_fee_preparation_count']}/1; 47 retained fees / 161 pending unchanged.")
        self.stdout.write('May 2027, 12 months full time, Llandaff; documentary course fee GBP17,600 for 2026/27. Exact international May portal option and capacity remain unconfirmed.')
        self.stdout.write('Conditional scholarships only; personal award, net tuition and deposit remain unconfirmed. No imports, comparison changes or receipt renewal.')
        if report['reviewed_ucas_capture_used']:
            self.stdout.write('Used the dated UCAS capture for documentary support; local HTTP403 remains recorded.')
        self.stdout.write('Original May evidence expires 15 December 2026. The two MBA holds and 158 other pending reasons remain retained.')
        self.stdout.write(f'Report {path}')
