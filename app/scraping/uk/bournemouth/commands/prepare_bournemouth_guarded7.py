"""Prepare seven Bournemouth entry-year fee proposals without database writes."""
from collections import Counter
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.utils import timezone

from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import save
from app.scraping.uk.bournemouth import guarded7, september35_connector, september45
from app.scraping.uk.bournemouth.commands import import_bournemouth_september35 as imported
from app.scraping.uk.bournemouth.commands.review_bournemouth_september45 import check_inventory
from app.scraping.uk.newman.review126 import today_local


def read_baseline(plan, root, today):
    september = september45.load_plan(root)
    proposals = [row for row in september['records'] if row['documentary_proposal']]
    with connection.execute_wrapper(readonly):
        snapshot, state = imported.read_state(september, proposals, root, today)
        if len(proposals) != 35 or state != 'already_imported':
            raise ValueError('The 35 September fees and original receipts must reconcile as already imported.')
        # Bournemouth supported4 preparation normalization v1
        from app.scraping.uk.bournemouth.commands.import_bournemouth_supported4 import normalize_owned
        check_inventory(plan['records'], normalize_owned(snapshot, root, today))
    return snapshot


def candidate(row, receipts, today):
    cid = row['course_id']
    fee = row['proposal']
    source_rechecks = [url for url in row['required_source_urls'] if receipts[url]['method'] == 'blocked']
    january = fee['intake'] == 'January 2027'
    intake_start = date(2027, 1 if january else 9, 1)
    remaining = []
    if row['application_check'] == 'independent_UCAS_listing_recheck_required':
        remaining.append('Recheck the exact 2027 UCAS listing independently before import.')
    if january:
        remaining.append('Confirm the current applicant application window and offer conditions before quoting.')
    if cid == 'C_UK014_28':
        remaining.append('Limit the published one-year course amount to the entry year in this proposal.')
    if today >= intake_start:
        remaining.append('The intake month has arrived. Obtain a fresh dated route review.')
    if source_rechecks:
        status = 'source_recheck_required'
    elif today >= intake_start:
        status = 'intake_recheck_required'
    else:
        status = 'documentary_preview'
    tuition, = [item for item in row['legacy_tuition_rows'] if item['id'] == row['intl_tuition_id']]
    return dict(
        course_id=cid, status=status, previous_course=row['before_course'],
        proposed_course_changes=row['proposed_course_changes'], previous_intl_tuition=tuition,
        proposed_intl_tuition=dict(
            id=tuition['id'], tuition_fee=f"{fee['gross_gbp']:.2f}", currency='GBP',
            scholarship='0.00', scholarship_source_id=None, tuition_deposit=None,
        ),
        fee_evidence=fee, source_rechecks=source_rechecks, remaining_conditions=remaining,
        applicant_window_confirmed=False, approved_for_import=False, review_reason=row['reason'],
    )


class Command(BaseCommand):
    help = 'Read-only preparation for seven reviewed Bournemouth January and September 2027 fees.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--use-reviewed-source-review', action='store_true',
            help='Use a still-valid dated capture only after HTTP 403 at the exact official URL.',
        )

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        today = today_local()
        folder = root / 'logs/bournemouth' / ('guarded7-preparation-' + timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        path = folder / 'reconciliation.json'
        report = dict(
            university_id='UK014', run_date=today.isoformat(), database_changes=False,
            comparison_changes=False, register_changes=False, actionable_import_proposals=0,
        )
        try:
            if not september35_connector.connected(root):
                raise ValueError('Expected the installed Bournemouth September comparison guard.')
            plan = guarded7.load_plan(root)
            connection.ensure_connection()
            snapshot = read_baseline(plan, root, today)
            receipts = guarded7.check_sources(plan['sources'], today, options['use_reviewed_source_review'])
            report['source_receipts'] = receipts
            if read_baseline(plan, root, today) != snapshot:
                raise ValueError('Bournemouth records changed during the source checks.')
            rows = [candidate(row, receipts, today) for row in plan['records']]
            counts = Counter(row['status'] for row in rows)
            source_counts = Counter(receipt['method'] for receipt in receipts.values())
            report.update(
                assessment_date=plan['assessed_on'], reviewed_plan_sha256=guarded7.PLAN_SHA,
                assessed=len(rows), review_counts=dict(counts), source_counts=dict(source_counts),
                verified_prior_fee_records=35, outstanding_fee_records=72,
                ucas_live_rechecks_required=2, january_applicant_windows_unconfirmed=3,
                records=rows,
            )
        except (OSError, ValueError, KeyError, TypeError, DatabaseError) as exc:
            save(path, dict(report, status='blocked', reason=str(exc)))
            raise CommandError(f'{exc} Report: {path}') from exc
        save(path, report)
        self.stdout.write(
            f"Bournemouth guarded preparation: {len(rows)} assessed; "
            f"{counts['documentary_preview']} documentary previews; "
            f"{counts['source_recheck_required'] + counts['intake_recheck_required']} need recheck."
        )
        self.stdout.write(
            f"Sources: {source_counts['live_http_validated']} live, "
            f"{source_counts['reviewed_capture_after_http_403']} dated captures, "
            f"{source_counts['blocked']} blocked. No database writes."
        )
        self.stdout.write('Two Law UCAS listings and three January applicant windows require separate confirmation.')
        self.stdout.write(f'Report: {path}')
