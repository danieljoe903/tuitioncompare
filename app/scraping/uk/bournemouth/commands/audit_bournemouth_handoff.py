"""Validate installed Bournemouth evidence and hand off the two combined registers."""
import contextlib
import hashlib
import io
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school, stable_state
from app.models import University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bournemouth import handoff, supported4_evidence as evidence
from app.scraping.uk.bournemouth.supported4_connector import connected
from app.scraping.uk.bournemouth.commands import import_bournemouth_supported4 as owned
from app.scraping.uk.bournemouth.commands.review_bournemouth_september45 import check_inventory
from app.scraping.uk.newman.review126 import today_local


ASSESSMENT = 'data/universities/uk/bournemouth/handoff/assessment.json'
ASSESSMENT_SHA = '7971affa27dfa73fe197a5553bda483243dc6cb585a2fb2a2e4a1df4016d6e30'
TEST = 'scripts/universities/uk/bournemouth/test_supported4.py'
TEST_SHA = '651f03a747947aae9a8c5c87ebaa300e28bb24f71945960599f14ffebe822e03'


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def run_checks(root):
    path = root / TEST
    code = path.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(code).hexdigest() != TEST_SHA:
        raise ValueError('The installed Bournemouth API validation script changed.')
    log = io.StringIO()
    with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        exec(compile(code.decode('utf-8'), str(path), 'exec'),
             {'__name__': 'bournemouth_handoff_validation', '__file__': str(path)})
    match = re.search(r'PASS: (293) comparison API calls; 39 fee receipts, (\d+) current annual quotes', log.getvalue())
    if not match:
        raise ValueError('Expected 293 installed comparison API checks and 39 fee receipts.')
    return dict(comparison_api_calls=int(match[1]), current_annual_quotes=int(match[2])), log.getvalue()


def audit(root, previous, folder, stamp):
    if not connected(root):
        raise ValueError('The installed Bournemouth supported-four comparison hook is required.')
    before = stable_state()
    plan = evidence.load_plan(root)
    today = today_local()
    snapshot, state = owned.read_state(plan, plan['records'], root, today)
    if state != 'already_imported':
        raise ValueError('The four additional Bournemouth fees must be applied.')
    raw = (root / ASSESSMENT).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ASSESSMENT_SHA:
        raise ValueError('Bournemouth outstanding assessment changed.')
    assessment = json.loads(raw)
    records = assessment['records']
    course_ids = {row['course_id'] for row in snapshot['courses']}
    retained = set(assessment['retained_fee_ids'])
    pending = {row['course_id'] for row in records}
    if (len(snapshot['courses']) != 107 or len(course_ids) != 107 or len(retained) != 39
            or len(records) != 68 or len(pending) != 68
            or retained & pending or retained | pending != course_ids):
        raise ValueError('Expected exactly 39 retained and 68 outstanding Bournemouth records.')
    if date.fromisoformat(assessment['assessment_date']) > today:
        raise ValueError('Assessment date is later than the audit date.')
    expected = [
        dict(course_id=row['course_id'], before_course=row['expected_course'],
             legacy_tuition_rows=row['legacy_tuition_rows']) for row in records
    ]
    check_inventory(expected, snapshot)
    if not all(row['is_active'] for row in snapshot['courses']):
        raise ValueError('Expected all 107 Bournemouth course rows to be active.')
    validation, log = run_checks(root)
    courses = {row['course_id']: row for row in snapshot['courses']}
    tuitions = {row['id']: row for row in snapshot['tuitions']}
    fees = []
    for source in snapshot['sources']:
        tuition = tuitions[source['tuition_id']]
        course = courses[tuition['course_id']]
        fees.append(dict(
            course_id=course['course_id'], title=course['title'], amount=tuition['tuition_fee'],
            currency=tuition['currency'], academic_year=source['academic_year'],
            fee_basis=source['fee_basis'], study_period=source['raw_fees']['study_period'],
            source_url=source['source_url'], evidence=source['raw_fees']['evidence'],
        ))
    if len(fees) != 39 or {row['course_id'] for row in fees} != retained:
        raise ValueError('Bournemouth receipts do not match the 39 retained IDs.')
    reviewed = set(previous['universities']) | {handoff.UID}
    next_school = University.objects.filter(country='UK').exclude(pk__in=reviewed).order_by('university_id').first()
    next_export = export_school(next_school.pk) if next_school else None
    summary = dict(active_courses=107, retained_fee_scopes=39, outstanding_active_reviews=68,
                   current_annual_quotes=validation['current_annual_quotes'], retired_courses=0)
    report = dict(
        university_id=handoff.UID, university_name=snapshot['university']['name'],
        status='reviewed_with_outstanding_cases', generated_at=stamp.isoformat(),
        audit_timestamp=stamp.timestamp(), audit_path=str(folder / 'bournemouth-final-audit.json'),
        run_date=today.isoformat(), database_changes=False, sources_revalidated=False,
        summary=summary, retained_fee_scopes=fees, validation=validation,
        outstanding_groups=dict(Counter(row['decision'] for row in records)),
        outstanding_cases=records, assessment_date=assessment['assessment_date'],
        expected_fee_years=dict(Counter(row['academic_year'] for row in fees)),
        next_university=dict(id=next_school.pk, name=next_school.name) if next_school else None,
    )
    if stable_state() != before or export_school(handoff.UID) != snapshot:
        raise ValueError('Database changed during the audit. Run again on a consistent snapshot.')
    return report, snapshot, next_export, log, before


class Command(BaseCommand):
    help = 'Audit the 39 retained Bournemouth receipts and add Bournemouth to the combined progress registers.'

    def add_arguments(self, parser):
        parser.add_argument('--preview', action='store_true', help='Save the proposed registers in the audit folder.')

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        base = root / 'logs/scraping-progress'
        md = base / 'university_scraping_progress_register.md'
        jp = base / 'university_scraping_progress_register.json'
        folder = None
        try:
            if any(path.is_symlink() or not path.is_file() for path in (md, jp)):
                raise ValueError('Both existing combined register files must be regular files.')
            handoff.require_clear(base)
            old_md, old_json = md.read_bytes(), jp.read_bytes()
            text = old_md.decode('utf-8')
            previous = json.loads(old_json.decode('utf-8-sig'))
            handoff.validate_previous(previous, text)
            stamp = timezone.now()
            folder = base / ('bournemouth-handoff-' + stamp.strftime('%Y%m%dT%H%M%S%fZ'))
            self.stdout.write('Validating Bournemouth receipts, the 68 held records and the comparison checks.')
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                report, snapshot, next_export, log, before = audit(root, previous, folder, stamp)
            report['register_update_requested'] = not options['preview']
            combined, merged = handoff.merge(previous, text, report)
            proposed_md, proposed_json = merged.encode('utf-8'), json_bytes(combined)
            folder.mkdir()
            for name, value in (
                ('bournemouth-final-audit.json', report),
                ('bournemouth-database-snapshot.json', snapshot),
                ('outstanding-68-reviews.json', report['outstanding_cases']),
            ):
                (folder / name).write_bytes(json_bytes(value))
            (folder / 'bournemouth-final-audit.md').write_text(handoff.section(report) + '\n', encoding='utf-8')
            (folder / 'api-validation.txt').write_text(log, encoding='utf-8')
            (folder / 'proposed-progress-register.md').write_bytes(proposed_md)
            (folder / 'proposed-progress-register.json').write_bytes(proposed_json)
            if next_export is not None:
                (folder / 'next-uk-university-export.json').write_bytes(json_bytes(next_export))
            with connection.execute_wrapper(readonly):
                if stable_state() != before:
                    raise ValueError('Database changed before the register update.')
            handoff.require_clear(base)
            if options['preview']:
                if md.read_bytes() != old_md or jp.read_bytes() != old_json:
                    raise ValueError('Combined registers changed during preview.')
                self.stdout.write('Preview saved in the audit folder.')
            else:
                handoff.write_registers(md, jp, old_md, old_json, proposed_md, proposed_json, folder)
                self.stdout.write('Both combined registers updated with Bournemouth UK014.')
            self.stdout.write('107 active records, 39 retained fee scopes, 68 outstanding. 293 comparison calls passed. No source refresh.')
            self.stdout.write(f'Audit folder: {folder}')
            if report['next_university']:
                school = report['next_university']
                self.stdout.write(f"Next UK university: {school['id']} {school['name']}")
        except Exception as exc:
            suffix = f' Audit folder: {folder}' if folder and folder.exists() else ''
            raise CommandError(str(exc) + suffix) from exc
