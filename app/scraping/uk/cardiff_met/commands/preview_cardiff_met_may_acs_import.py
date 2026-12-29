"""Preview one May MSc import without changing courses, fees or comparison."""
from datetime import timezone as utc
from pathlib import Path
from zoneinfo import ZoneInfo
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.utils import timezone
from ..audit_select_guard import read_only
from ..may3_review import load_review, require
from ..remaining168_review import load_review as load_prior
from ..may_acs_preparation import load_plan, CID
from ..may_acs_access_review import checked_sources
from ..may_acs_import_preview import import_preview
from .prepare_cardiff_met_may_acs import validate_database
from .import_cardiff_met_january4 import save_report


class Command(BaseCommand):
    help='Read-only May 2027 MSc course/tuition import preview, with conditional funding and unconfirmed application availability.'

    def add_arguments(self,parser):
        parser.add_argument('--use-reviewed-ucas-access-review',action='store_true',
            help='Use the unexpired exact-May UCAS capture only after local HTTP403, preserving its date and status.')
        parser.add_argument('--use-reviewed-source-review',action='store_true',
            help='Allow unexpired captures after two network failures only; other HTTP errors or changed sources remain blocked.')

    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR).resolve()
        now=timezone.now().astimezone(utc.utc)
        folder=root/'logs/cardiff-met'/now.strftime('may-acs-import-preview-%Y%m%dT%H%M%S%fZ')
        folder.mkdir(parents=True);path=folder/'reconciliation.json'
        report={'university_id':'UK018','course_id':CID,'mode':'read_only_guarded_import_preview','run_at':now.isoformat(),
            'database_changes':False,'csv_changes':False,'comparison_changes':False,'combined_register_changed':False,
            'source_reviews_renewed':False,'imports_authorised':False,'actionable_import_proposals':0,
            'reviewed_ucas_access_requested':options['use_reviewed_ucas_access_review'],
            'reviewed_network_fallback_requested':options['use_reviewed_source_review']}
        try:
            review=load_review(root);prior=load_prior(root);plan=load_plan(root,review)
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                before,_=validate_database(root,now,review,prior)
            self.stdout.write('Checking nine exact sources, the 47 existing fee scopes and signed MBA retirement. Read-only preview; no imports.')
            checks=checked_sources(root,plan,now.astimezone(ZoneInfo('Africa/Lagos')).date(),
                use_reviewed=options['use_reviewed_source_review'],use_ucas_review=options['use_reviewed_ucas_access_review'])
            finished=timezone.now().astimezone(utc.utc)
            with connection.execute_wrapper(read_only):
                after,assessment=validate_database(root,finished,review,prior)
                require(after==before,'Cardiff Met records changed during preview source checking; repeat the preview.')
                report.update(import_preview(plan,review,assessment,before,checks,finished))
            report.update(finished_at=finished.isoformat(),financial_snapshot_unchanged=True,retired_duplicate_preserved=True,
                prior_fee_receipt_dates_unchanged=True,
                reviewed_ucas_capture_used=any(c['status']=='reviewed_ucas_capture_after_http403' for c in checks))
        except (OSError,ValueError,KeyError,DatabaseError) as exc:
            report.update(status='blocked',reason=str(exc))
            save_report(path,report)
            raise CommandError(f'{exc} Report {path}') from exc
        save_report(path,report)
        self.stdout.write(f"Cardiff Met May MSc import preview: {report['status']}. Proposed {report['proposed_import_candidate_count']} course, {report['proposed_tuition_rows']} existing tuition rows; changed 0.")
        self.stdout.write('Current state retained: 47 verified fee scopes / 161 pending. Two MBA holds and 158 other pending reasons preserved.')
        self.stdout.write('May 2027, 12 months, Llandaff, GBP17,600 full-time course fee. Conditional scholarship scenarios only; offer-specific deposit and application availability unconfirmed.')
        self.stdout.write('No comparison, CSV, progress-register or receipt changes. Evidence expiry remains 15 December 2026.')
        self.stdout.write(f'Report {path}')
