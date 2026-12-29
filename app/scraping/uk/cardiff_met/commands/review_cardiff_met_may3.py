"""Read-only May lead review against the installed 47-fee Cardiff Met state."""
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
from ..mba_retirement import load_baseline, load_receipt, db_review, financial_state, expected_after
from .review_cardiff_met_remaining168 import snapshot
from .audit_cardiff_met import build_audit
from .import_cardiff_met_january4 import save_report


class Command(BaseCommand):
    help = 'Read-only review of three May 2027 leads. Uses dated evidence; no imports, live refresh or receipt renewal.'

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        now = timezone.now().astimezone(utc.utc)
        folder = root / 'logs/cardiff-met' / now.strftime('may3-review-%Y%m%dT%H%M%S%fZ')
        folder.mkdir(parents=True)
        path = folder / 'reconciliation.json'
        report = dict(university_id='UK018',run_at=now.isoformat(),source_review_mode='dated_public_evidence',
            live_source_refresh_performed=False,database_changes=False,csv_changes=False,comparison_changes=False,
            combined_register_changed=False,confirmed_applicant_awards_created=0,applicant_deposit_quotes_created=0,
            actionable_import_proposals=0,existing_receipt_dates_renewed=False)
        try:
            review = load_review(root)
            prior = load_prior(root)
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                before = snapshot()
                audit = build_audit(root,now)
                require(tuple(audit[k] for k in ('total_course_records','active_courses','inactive_courses',
                    'verified_international_fee_receipts','outstanding_active_fee_reviews')) == (209,208,1,47,161),
                    'Expected 209 total / 208 active / 1 inactive / 47 verified / 161 pending.')
                require(not audit['other_international_source_course_ids'], 'Unexpected international fee provenance requires review.')
                pending_rows = [r for r in audit['outstanding_records'] if r['is_active']]
                pending = {r['course_id'] for r in pending_rows}
                owned_rows = audit['verified_records']
                owned = {r['course_id'] for r in owned_rows}
                require(len(pending_rows) == len(pending) == 161 and len(owned_rows) == len(owned) == 47,
                    'Missing or duplicate audit scopes require review.')
                current = {r['course_id']:r for r in before['courses'] if r['course_id'] in pending}
                report.update(reconcile(review,prior,current,owned,now.astimezone(ZoneInfo('Africa/Lagos')).date()))
                baseline = load_baseline(root)
                receipt = load_receipt(root,baseline)
                pair,_,_ = db_review()
                require(receipt and financial_state(pair) == expected_after(baseline), 'The signed MBA retirement or retained financial history changed.')
                require(snapshot() == before, 'Cardiff Met data changed during the read-only review.')
            report.update(reviewed_on=review['reviewed_on'],evidence_expires_on=review['expires_on'],
                source_captures=review['source_captures'],calendar=review['calendar'],
                public_international_route=review['public_international_route'],
                public_applicant_login_url=review['public_applicant_login_url'],
                scholarship_page_questions=review['scholarship_page_questions'],
                calculator=review['calculator'],funding_eligibility=review['funding_eligibility'],
                funding_source_url=review['funding_source_url'],alumni_source_url=review['alumni_source_url'],
                deposit_source_url=review['deposit_source_url'],retired_duplicate_preserved=True,financial_snapshot_unchanged=True,
                status='reviewed_with_outstanding_cases_separate_preparation_required')
            if report['evidence_recheck_required'] or report['stored_course_drift_ids']:
                report['status'] = 'reviewed_with_source_or_record_rechecks_required'
        except (OSError,ValueError,KeyError,DatabaseError) as exc:
            report.update(status='blocked',reason=str(exc))
            save_report(path,report)
            raise CommandError(f'{exc} Report {path}') from exc
        save_report(path,report)
        self.stdout.write(f"Cardiff Met May3: 3 reviewed; {len(report['documentary_preparation_candidate_ids'])} documentary preparation candidate; 2 MBA pathway holds.")
        self.stdout.write('47 fee receipts / 161 pending and the signed MBA retirement retained; 158 other pending reasons preserved.')
        self.stdout.write('No imports, confirmed applicant awards, deposit quotes or register changes. Captured 8 December review; no live refresh or receipt renewal.')
        self.stdout.write(f'Report {path}')
