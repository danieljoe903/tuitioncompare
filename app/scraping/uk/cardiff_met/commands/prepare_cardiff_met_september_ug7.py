"""Read-only preparation for seven exact September 2027 undergraduate options."""
import csv
from datetime import timezone as utc
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.utils import timezone

from app.scraping.uk.bcu.duplicate_references import readonly
from ..remaining168_review import load_review, reconcile
from ..guarded7_preparation import load_plan, prepare
from ..guarded7_access_review import checked_sources
from ..mba_retirement import load_baseline, load_receipt, db_review, financial_state, expected_after
from .review_cardiff_met_remaining168 import snapshot
from .audit_cardiff_met import build_audit
from .import_cardiff_met_january4 import save_report


def validate_database(root, now, review):
    audit = build_audit(root, now)
    actual = tuple(audit[key] for key in ('total_course_records','active_courses','inactive_courses',
        'verified_international_fee_receipts','outstanding_active_fee_reviews'))
    if actual != (209,208,1,40,168) or audit['other_international_source_course_ids']:
        raise ValueError('Expected 209 total / 208 active / 40 owned / 168 pending, with no unexpected fee source.')
    state = snapshot()
    pending = {r['course_id'] for r in audit['outstanding_records'] if r['is_active']}
    owned = {r['course_id'] for r in audit['verified_records']}
    current = {r['course_id']:r for r in state['courses'] if r['course_id'] in pending}
    assessed = reconcile(review,current,owned,now.astimezone(ZoneInfo('Africa/Lagos')).date())
    baseline = load_baseline(root)
    receipt = load_receipt(root,baseline)
    if not receipt or financial_state(db_review()[0]) != expected_after(baseline):
        raise ValueError('Signed MBA retirement or retained financial history changed.')
    return state, assessed


class Command(BaseCommand):
    help = 'Guarded read-only preparation: seven existing September 2027 undergraduate records; no import.'

    def add_arguments(self, parser):
        parser.add_argument('--use-reviewed-ucas-access-review',action='store_true',help='Use the separately pinned seven-option UCAS review after HTTP403 only, without extending evidence dates.')
        parser.add_argument('--use-reviewed-source-review',action='store_true',
            help='Allow unexpired 7 December captured evidence only after two network/access failures; never after HTTP errors, redirects or changed pages.')

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        now = timezone.now().astimezone(utc.utc)
        today = now.astimezone(ZoneInfo('Africa/Lagos')).date()
        folder = root/'logs/cardiff-met'/now.strftime('september-ug7-preparation-%Y%m%dT%H%M%S%fZ')
        folder.mkdir(parents=True)
        path = folder/'reconciliation.json'
        report = {'university_id':'UK018','run_at':now.isoformat(),'database_changes':False,
            'comparison_changes':False,'combined_register_changed':False,'actionable_import_proposals':0,
            'imports_authorised':False,'confirmed_applicant_awards_created':0,'applicant_deposit_quotes_created':0,
            'reviewed_access_fallback_requested':options['use_reviewed_source_review'],
            'reviewed_ucas_http403_review_requested':options['use_reviewed_ucas_access_review']}
        try:
            plan, review = load_plan(root), load_review(root)
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                before, assessment = validate_database(root,now,review)
            self.stdout.write('Checking seven exact options, 16 pinned sources, 40 owned fee scopes and the signed MBA retirement. No database writes.')
            checks = checked_sources(root,plan,today,options['use_reviewed_source_review'],options['use_reviewed_ucas_access_review'])
            finished_at = timezone.now().astimezone(utc.utc)
            with connection.execute_wrapper(readonly):
                after, final_assessment = validate_database(root,finished_at,review)
                if after != before:
                    raise ValueError('Cardiff Met records changed during source checking; rerun the preparation.')
                report.update(prepare(plan,review,final_assessment,checks,finished_at.astimezone(ZoneInfo('Africa/Lagos')).date()))
            report['finished_at'] = finished_at.isoformat()
            for row in report['records']:
                cid = row['course_id']
                row['current_tuition_rows_preserved'] = [r for r in before['tuitions'] if r['course_id'] == cid]
                tids = {r['id'] for r in row['current_tuition_rows_preserved']}
                row['current_tuition_sources_preserved'] = [r for r in before['sources'] if r['tuition_id'] in tids]
                row['current_tuition_audits_preserved'] = [r for r in before['audits'] if r['tuition_id'] in tids]
            report.update(financial_snapshot_unchanged=True,retired_duplicate_preserved=True,
                prior_fee_receipt_dates_unchanged=True,source_count=len(plan['sources']),
                source_reviews_renewed=False,capacity_guaranteed=False)
        except (ValueError,KeyError,OSError,DatabaseError) as exc:
            report.update(status='blocked',reason=str(exc))
            save_report(path,report)
            raise CommandError(f'{exc} Report {path}') from exc
        save_report(path,report)
        with (folder/'prepared-records.csv').open('w',newline='',encoding='utf-8-sig') as stream:
            writer = csv.writer(stream)
            writer.writerow(['course_id','before_title','prepared_month','prepared_year','duration','campus',
                'gross_annual_fee_gbp','fee_preparation_supported','deposit_amount','confirmed_award'])
            for row in report['records']:
                after = row['after']
                writer.writerow([row['course_id'],row['before']['title'],after['start_month'],after['start_year'],
                    after['duration'],after['location'],row['prepared_fee']['amount'] if row['prepared_fee'] else '',
                    row['fee_preparation_supported'],'',''])
        self.stdout.write(f"Cardiff Met September UG7: {report['status']}. Prepared {report['supported_fee_preparation_count']}/7; 40 retained fee receipts / 168 pending unchanged.")
        self.stdout.write('Annual 2027/28 international fee GBP16,000; Media and Communications campus correction prepared. Conditional EU reduction only; general 2026/27 awards and deposit percentages not carried forward.')
        self.stdout.write('No imports, applicant awards, deposit amounts, comparison or register changes. Original evidence expires 14 December 2026; checks do not renew it.')
        self.stdout.write(f'Report {path}')
