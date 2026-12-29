"""Read-only review of the 45 Bournemouth September 2027 fee candidates."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import save
from app.scraping.uk.bournemouth import september45
from app.scraping.uk.bournemouth.commands import correct_bournemouth_january3 as january
from app.scraping.uk.newman.review126 import today_local


def check_inventory(records, snapshot):
    courses = {row['course_id']: row for row in snapshot['courses']}
    tuition = {}
    for row in snapshot['tuitions']:
        tuition.setdefault(row['course_id'], []).append(row)
    ids = {spec['course_id'] for spec in records}
    tuition_ids = {row['id'] for cid in ids for row in tuition.get(cid, [])}
    if any(row['tuition_id'] in tuition_ids for row in snapshot['sources']) or any(
        row['course_identifier'] in ids or row.get('tuition_id') in tuition_ids
        for row in snapshot['tuition_update_audits']
    ):
        raise ValueError('A September candidate acquired tuition provenance or audit history.')
    for spec in records:
        cid = spec['course_id']
        if cid not in courses or january.without_update_time(courses[cid]) != january.without_update_time(spec['before_course']):
            raise ValueError(f'{cid} differs from the reviewed course inventory.')
        if january.normalized_tuition(tuition.get(cid, [])) != january.normalized_tuition(spec['legacy_tuition_rows']):
            raise ValueError(f'{cid} differs from the reviewed tuition inventory.')


def check_sources(sources, today, use_reviewed):
    def check(item):
        url, spec = item
        try:
            result = september45.validate_source(url, spec, today, use_reviewed)
        except (ValueError, requests.RequestException) as exc:
            result = dict(method='blocked', reason=str(exc))
        return url, result

    with ThreadPoolExecutor(max_workers=6) as pool:
        return dict(pool.map(check, sources.items()))


def undergraduate_window(today):
    if today < date(2027, 1, 13):
        return 'advertised_before_typical_equal_consideration_deadline'
    if today == date(2027, 1, 13):
        return 'typical_equal_consideration_deadline_day_18_00_uk'
    if today <= date(2027, 6, 30):
        return 'late_applications_subject_to_exact_course_capacity'
    return 'published_late_window_ended_confirm_exact_option'


class Command(BaseCommand):
    help = 'Review the 45 Bournemouth September 2027 international fee candidates without writing to the database.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--use-reviewed-source-review', action='store_true',
            help='Allow a dated reviewed capture only after an exact official URL returns HTTP 403.',
        )

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        today = today_local()
        folder = root / 'logs/bournemouth' / ('september45-' + timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        report_path = folder / 'reconciliation.json'
        report = dict(university_id='UK014', run_date=today.isoformat(), database_changes=False)
        try:
            plan = september45.load_plan(root)
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                snapshot = export_school('UK014')
                # The review is also used after the guarded imports. The
                # normalizer validates the complete Bournemouth 35+4
                # provenance/audit chain and compares the normalized in-memory
                # inventory. It is deliberately not followed by check_inventory
                # on the unnormalized snapshot, which would reject the valid
                # imported source/audit rows that the normalizer just checked.
                from app.scraping.uk.bournemouth.commands.import_bournemouth_supported4 import normalize_owned
                normalize_owned(snapshot, root, today)
                if january.validate_database(january.load_plan(root), snapshot) != 'already_applied':
                    raise ValueError('The three January intake and duration corrections must be applied first.')
            receipts = check_sources(plan['sources'], today, options['use_reviewed_source_review'])
            source_status = Counter(item['method'] for item in receipts.values())
            rows = []
            for item in plan['records']:
                scope = 'pg' if item['before_course']['level'] == 'PG' else 'ug'
                urls = [item['official_course_url'], plan['policy_urls'][scope + '_fees'],
                        plan['policy_urls'][scope + '_apply']]
                recheck = [url for url in urls if receipts[url]['method'] == 'blocked']
                status = 'documentary_preview' if item['documentary_proposal'] else 'documentary_hold'
                if recheck:
                    status = 'source_recheck_required'
                rows.append(dict(item, current_review_status=status, source_rechecks=recheck))
            counts = Counter(row['current_review_status'] for row in rows)
            report.update(
                status='source_recheck_required' if source_status['blocked'] else 'documentary_review_completed',
                assessment_date=plan['assessed_on'], assessed=len(rows), review_counts=dict(counts),
                source_counts=dict(source_status), source_receipts=receipts, records=rows,
                january_corrections_retained=3, actionable_imports=0,
                undergraduate_application_window=(
                    'source_recheck_required'
                    if receipts[plan['policy_urls']['ug_apply']]['method'] == 'blocked'
                    else undergraduate_window(today)
                ),
                postgraduate_application_window='course_options_advertised_exact_applicant_window_unconfirmed',
                funding=plan['funding'], funding_sources_recheck_required=[
                    plan['policy_urls'][key] for key in ('european_access', 'deposit')
                    if receipts[plan['policy_urls'][key]]['method'] == 'blocked'
                ],
                confirmed_awards=0, numeric_deposit_quotes=0, combined_register_changed=False,
            )
        except (OSError, ValueError) as exc:
            save(report_path, dict(report, status='inventory_or_evidence_blocked', reason=str(exc)))
            raise CommandError(f'{exc} Report: {report_path}') from exc
        save(report_path, report)
        self.stdout.write(
            f"Assessed {len(rows)} Bournemouth routes. Documentary previews: {counts['documentary_preview']}; "
            f"documentary holds: {counts['documentary_hold']}; course or application source rechecks: "
            f"{counts['source_recheck_required']}."
        )
        self.stdout.write(
            f"Official sources: {source_status['live_http_validated']} live, "
            f"{source_status['reviewed_capture_after_http_403']} dated captures, "
            f"{source_status['blocked']} blocked. No database writes."
        )
        self.stdout.write(f'Report: {report_path}')
