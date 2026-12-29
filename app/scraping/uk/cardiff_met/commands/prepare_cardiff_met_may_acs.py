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
from ..may_acs_preparation import load_plan, check_sources, prepare, CID
from ..mba_retirement import load_baseline, load_receipt, db_review, financial_state, expected_after
from .review_cardiff_met_remaining168 import snapshot
from .audit_cardiff_met import build_audit
from .import_cardiff_met_january4 import save_report


def validate_database(root, now, review, prior):
    state = snapshot()
    audit = build_audit(root,now)
    require(tuple(audit[k] for k in ('total_course_records','active_courses','inactive_courses',
        'verified_international_fee_receipts','outstanding_active_fee_reviews')) == (209,208,1,47,161),
        'Expected 209 total / 208 active / 1 inactive / 47 verified / 161 pending.')
    require(not audit['other_international_source_course_ids'], 'Unexpected international fee provenance requires review.')
    pending_rows = [r for r in audit['outstanding_records'] if r['is_active']]
    pending = {r['course_id'] for r in pending_rows}
    owned_rows = audit['verified_records'];owned = {r['course_id'] for r in owned_rows}
    require(len(pending_rows) == len(pending) == 161 and len(owned_rows) == len(owned) == 47,
        'Missing or duplicate audit scopes require review.')
    current = {r['course_id']:r for r in state['courses'] if r['course_id'] in pending}
    assessment = reconcile(review,prior,current,owned,now.astimezone(ZoneInfo('Africa/Lagos')).date())
    baseline = load_baseline(root)
    receipt = load_receipt(root,baseline)
    require(receipt and financial_state(db_review()[0]) == expected_after(baseline), 'The signed MBA retirement or retained financial history changed.')
    require(snapshot() == state, 'Cardiff Met data changed during database validation.')
    return state, assessment


class Command(BaseCommand):
    help = 'Read-only guarded May 2027 MSc Advanced Computer Science preparation. No fee import or application submission.'

    def add_arguments(self, parser):
        parser.add_argument('--use-reviewed-source-review',action='store_true',
            help='Use unexpired 8 December captures only after two network failures. HTTP errors, redirects and changed pages remain blocked.')

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        now = timezone.now().astimezone(utc.utc)
        folder = root/'logs/cardiff-met'/now.strftime('may-acs-preparation-%Y%m%dT%H%M%S%fZ')
        folder.mkdir(parents=True)
        path = folder/'reconciliation.json'
        report = {'university_id':'UK018','course_id':CID,'run_at':now.isoformat(),
            'database_changes':False,'csv_changes':False,'comparison_changes':False,'combined_register_changed':False,
            'imports_authorised':False,'actionable_import_proposals':0,'confirmed_applicant_awards_created':0,
            'applicant_deposit_quotes_created':0,'source_reviews_renewed':False,'prior_fee_receipt_dates_unchanged':True,
            'reviewed_access_fallback_requested':options['use_reviewed_source_review']}
        try:
            review, prior = load_review(root), load_prior(root)
            plan = load_plan(root,review)
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                before, _ = validate_database(root,now,review,prior)
            self.stdout.write('Checking the exact May MSc option, nine pinned sources, 47 fee receipts and the signed MBA retirement. No database writes.')
            checks = check_sources(plan,now.astimezone(ZoneInfo('Africa/Lagos')).date(),options['use_reviewed_source_review'])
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
            report.update(finished_at=finished.isoformat(),financial_snapshot_unchanged=True,
                retired_duplicate_preserved=True,source_count=len(plan['sources']))
        except (OSError,ValueError,KeyError,DatabaseError) as exc:
            report.update(status='blocked',reason=str(exc))
            save_report(path,report)
            raise CommandError(f'{exc} Report {path}') from exc
        save_report(path,report)
        self.stdout.write(f"Cardiff Met May MSc: {report['status']}. Prepared {report['supported_fee_preparation_count']}/1; 47 retained fees / 161 pending unchanged.")
        self.stdout.write('May 2027, 12 months full time, Llandaff; documentary course fee GBP17,600 for 2026/27. Exact international May portal option and capacity remain unconfirmed.')
        self.stdout.write('Conditional scholarships only; personal award, net tuition and deposit remain unconfirmed. No imports, comparison changes or receipt renewal.')
        self.stdout.write('Original May evidence expires 15 December 2026. The two MBA holds and 158 other pending reasons remain retained.')
        self.stdout.write(f'Report {path}')
