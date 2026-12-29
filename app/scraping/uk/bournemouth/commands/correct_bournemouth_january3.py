"""Correct the reviewed intake year and duration without importing financial values."""
import hashlib
import json
import re
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.test import RequestFactory
from django.urls import resolve
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.models import Course, Tuition
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.january4 import Tree, one
from app.scraping.uk.bcu.retirement_service import require_atomic_tables, save
from app.scraping.uk.bournemouth.connector import connected
from app.scraping.uk.newman.review126 import today_local

PLAN = 'data/universities/uk/bournemouth/january3/plan.json'
PLAN_SHA = '8d42619c35d9692317da144b21e6d96c73bed62eba776dca14a1fc30bd51d67e'
IDS = {'C_UK014_95', 'C_UK014_97', 'C_UK014_98'}


def load_plan(root):
    raw = (root / PLAN).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN_SHA:
        raise ValueError('Bournemouth correction plan changed.')
    plan = json.loads(raw)
    if len(plan['records']) != 3 or {row['course_id'] for row in plan['records']} != IDS:
        raise ValueError('Expected exactly the three reviewed Bournemouth records.')
    return plan['records']


def validate_option(spec, html):
    root = Tree(html.decode('utf-8-sig')).root
    heading = one(root.all('h1'), 'course heading').text()
    if heading != spec['source_heading']:
        raise ValueError('Official course title changed.')
    group = one(root.all(id='extras'), 'application option panel')
    matches = []
    for item in group.all('li'):
        starts = item.all(cls='field-name-field-start-date-display')
        if not starts:
            continue
        start = one(one(starts, 'start field').all(cls='field-item'), 'start value').text()
        mode = one(item.all(cls='field-name-field-mode-of-attendance'), 'mode field')
        mode = one(mode.all(cls='field-item'), 'mode value').text()
        if start != 'January, 2027' or mode != 'Full time according to Funding Council definitions':
            continue
        length = one(item.all(cls='field-name-field-duration'), 'duration field')
        duration = one(length.all(cls='field-item'), 'duration value').text()
        apply = one(item.all(cls='field-name-field-how-to-apply'), 'application link field')
        href = one(apply.all('a'), 'application link').attrs.get('href')
        matches.append(dict(intake=start, mode=mode, duration=duration, apply=href))
    selected = one(matches, 'January 2027 standard full-time application option')
    if selected != spec['application_option'] or selected['duration'] != '16 MONTHS':
        raise ValueError('The January option, duration or exact application link changed.')
    return selected


def reviewed_receipt(spec, today):
    snapshot = spec['source_snapshot']
    captured = date.fromisoformat(snapshot['checked_on'])
    expires = captured + timedelta(days=7)
    if not captured <= today <= expires:
        raise ValueError('The reviewed source capture is outside its seven-day validity window.')
    if (
        snapshot['status'] != 200
        or snapshot['url'] != spec['course_url']
        or snapshot['final_url'] != spec['course_url']
        or not re.fullmatch(r'[0-9a-f]{64}', snapshot['sha256'])
    ):
        raise ValueError('The reviewed source receipt is invalid.')
    return dict(
        course_id=spec['course_id'], source_url=spec['course_url'],
        method='reviewed_capture_after_http_403', http_status=403,
        checked_on=captured.isoformat(), attempted_on=today.isoformat(),
        expires_on=expires.isoformat(), sha256=snapshot['sha256'],
        option=spec['application_option'],
    )


def source_check(spec, use_reviewed=False):
    url = spec['course_url']
    try:
        response = requests.get(
            url, timeout=(8, 22), allow_redirects=False,
            headers={'User-Agent': 'Mozilla/5.0 (compatible; TuitionCompare course evidence review)'},
        )
        if response.url == url and response.status_code == 403:
            if use_reviewed:
                return reviewed_receipt(spec, today_local())
            raise ValueError('Official source returned HTTP 403. A dated capture is available with --use-reviewed-source-review.')
        if response.status_code != 200 or response.url != url:
            raise ValueError(f'Expected the original official URL and HTTP 200, received {response.status_code}.')
        option = validate_option(spec, response.content)
    except (requests.RequestException, ValueError) as exc:
        raise ValueError(f"{spec['course_id']} source validation failed: {exc}") from exc
    return dict(course_id=spec['course_id'], source_url=url, checked_on=today_local().isoformat(),
                method='live_http_validated', http_status=200,
                sha256=hashlib.sha256(response.content).hexdigest(), option=option)


def without_update_time(row):
    return {key: value for key, value in row.items() if key != 'updated_at'}


def normalized_tuition(rows):
    normalized = []
    for row in sorted(rows, key=lambda item: item['id']):
        row = row.copy()
        for key in ('tuition_fee', 'scholarship', 'tuition_deposit'):
            if row[key] is not None:
                row[key] = Decimal(str(row[key]))
        normalized.append(row)
    return normalized


def validate_database(records, snapshot):
    state = set()
    courses = {row['course_id']: row for row in snapshot['courses']}
    tuitions = [row for row in snapshot['tuitions'] if row['course_id'] in IDS]
    tuition_ids = {row['id'] for row in tuitions}
    if any(row['tuition_id'] in tuition_ids for row in snapshot['sources']) or any(
        row['course_identifier'] in IDS or row.get('tuition_id') in tuition_ids for row in snapshot['tuition_update_audits']
    ):
        raise ValueError('A target already has tuition provenance or audit history. Review the new state first.')
    for spec in records:
        cid = spec['course_id']
        actual = courses.get(cid)
        if actual is None:
            raise ValueError(f'{cid} is missing.')
        before = without_update_time(spec['before_course'])
        after = dict(before, **spec['after_fields'])
        expected_tuition = normalized_tuition(spec['legacy_tuition_rows'])
        if normalized_tuition([row for row in tuitions if row['course_id'] == cid]) != expected_tuition:
            raise ValueError(f'{cid} financial records differ from the reviewed export.')
        current = without_update_time(actual)
        if current == before:
            state.add('ready')
        elif current == after:
            state.add('already_applied')
        else:
            raise ValueError(f'{cid} course fields differ from the reviewed before and after states.')
    return one(list(state), 'consistent three-record database state')


def verify_hold(courses):
    endpoint = resolve('/api/compare-tuition/')
    factory = RequestFactory()
    for row in courses:
        if row['course_id'] not in IDS:
            continue
        for basis in ('annual', 'programme_total'):
            request = factory.get('/api/compare-tuition/', dict(
                destination='UK', programme=row['level'], subject=row['title'], comparison_basis=basis,
            ))
            request.session = {}
            response = endpoint.func(request, *endpoint.args, **endpoint.kwargs)
            if response.status_code != 200:
                raise ValueError(f"{row['course_id']} comparison check returned HTTP {response.status_code}.")
            found = [item for item in json.loads(response.content)['results'] if item['course_id'] == row['course_id']]
            result = one(found, 'target comparison row')
            fields = ('tuition_fee', 'net_tuition', 'scholarship', 'tuition_deposit', 'scholarship_calculation', 'deposit_calculation')
            if result.get('fee_available') is not False or any(result.get(key) is not None for key in fields):
                raise ValueError(f"{row['course_id']} comparison exposed legacy financial values.")


class Command(BaseCommand):
    help = 'Preview or apply the three Bournemouth January 2027 intake and duration corrections.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument(
            '--use-reviewed-source-review', action='store_true',
            help='Use the pinned, dated source capture when the original official URL returns HTTP 403.',
        )

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / 'logs/bournemouth' / ('january3-' + timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        report_path = folder / 'reconciliation.json'
        try:
            if not connected(root):
                raise ValueError('Install the Bournemouth January3 comparison hold first.')
            records = load_plan(root)
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                before = export_school('UK014')
                state = validate_database(records, before)
                verify_hold(before['courses'])
            receipts = []
            if state == 'ready':
                if today_local() >= date(2027, 1, 1):
                    raise ValueError('January 2027 has arrived. Recheck the intake before applying this correction.')
                receipts = [source_check(spec, options['use_reviewed_source_review']) for spec in records]
                for receipt in receipts:
                    if receipt['method'] == 'reviewed_capture_after_http_403':
                        self.stdout.write(
                            f"{receipt['course_id']}: HTTP 403. Using reviewed source evidence from "
                            f"{receipt['checked_on']} (valid through {receipt['expires_on']})."
                        )
            report = dict(
                university_id='UK014', state=state, database_changes=False, changed_records=0,
                fee_import_approved=False, comparison_checks=6, source_receipts=receipts, records=records,
            )
            if state == 'ready' and options['apply']:
                require_atomic_tables()
                report['state'] = 'prepared'
                save(report_path, report)
                with transaction.atomic():
                    list(Course.objects.select_for_update().filter(pk__in=IDS).order_by('pk'))
                    list(Tuition.objects.select_for_update().filter(course_id__in=IDS).order_by('pk'))
                    if export_school('UK014') != before or not connected(root):
                        raise ValueError('Course inventory or the comparison hold changed before application.')
                    for spec in records:
                        count = Course.objects.filter(pk=spec['course_id'], university_id='UK014').update(
                            **spec['after_fields'], updated_at=timezone.now(),
                        )
                        if count != 1:
                            raise ValueError('Expected to update exactly one course per correction.')
                    with connection.execute_wrapper(readonly):
                        after = export_school('UK014')
                        if validate_database(records, after) != 'already_applied':
                            raise ValueError('Post-write course validation failed.')
                        verify_hold(after['courses'])
                    untouched_before = [row for row in before['courses'] if row['course_id'] not in IDS]
                    untouched_after = [row for row in after['courses'] if row['course_id'] not in IDS]
                    if untouched_after != untouched_before or any(
                        after[key] != value for key, value in before.items() if key != 'courses'
                    ):
                        raise ValueError('Unexpected change outside the three course records.')
                report.update(state='applied', database_changes=True, changed_records=3, comparison_checks=12)
            elif state == 'ready':
                report['state'] = 'preview'
                report['proposed_records'] = 3
            save(report_path, report)
            self.stdout.write(f"Bournemouth January3: {report['state']}. Changed records: {report['changed_records']}.")
            if report['state'] == 'preview':
                for spec in records:
                    self.stdout.write(f"{spec['course_id']} | January 2026 → January 2027 | 1 Year → 16 Months")
            self.stdout.write(f'Report: {report_path}')
        except Exception as exc:
            raise CommandError(f'{exc} Report location: {report_path}') from exc
