"""Validate installed Newman evidence and hand off the two combined registers."""
import contextlib
import hashlib
import io
import json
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
from app.scraping.uk.newman import guarded6, handoff, review126
from app.scraping.uk.newman.guarded_connector import connected
from app.scraping.uk.newman.six_service import validate_scope

ASSESSMENT = 'data/universities/uk/newman/handoff/assessment.json'
ASSESSMENT_SHA = '51c622da65e31ba75452d7d0b62f2d49a389bce3d983c2a2bd11390b2e14009f'
CHECKS = {
    'test_guarded6_sources.py': '033b09280f8cacd750553fcaf481ad388bee9358f1817a75cf419fde8783b11d',
    'test_guarded6.py': 'cef41808c2277d6c68102baf5578cbd8920c6defa6acfac3d8790cdb7cdf98ea',
}


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def load_assessment(root, inventory, owned):
    raw = (root / ASSESSMENT).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ASSESSMENT_SHA:
        raise ValueError('The reviewed Newman 120-record assessment changed.')
    assessment = json.loads(raw)
    records = assessment['records']
    if (
        len(inventory) != 126
        or len(records) != 120
        or {record['course_id'] for record in records} != inventory - owned
        or set(assessment['retained_fee_scope_ids']) != owned
        or assessment['baseline_review_sha256'] != review126.PINS['review.json']
        or any(record['status'] != 'held' or record['actionable_import'] for record in records)
    ):
        raise ValueError('The assessment must partition the installed 126 records into six retained and 120 held.')
    if date.fromisoformat(assessment['assessment_date']) > review126.today_local():
        raise ValueError('The saved assessment date is later than the audit run date.')
    return assessment


def run_checks(root):
    if not __debug__:
        raise ValueError('Run the audit with Python assertions enabled.')
    log = io.StringIO()
    results = {}
    for name, expected_sha in CHECKS.items():
        path = root / 'scripts/universities/uk/newman' / name
        code = path.read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(code).hexdigest() != expected_sha:
            raise ValueError(f'Required validation script changed: {path}')
        namespace = {'__name__': 'newman_handoff_validation', '__file__': str(path)}
        try:
            with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                exec(compile(code.decode('utf-8'), str(path), 'exec'), namespace)
        except Exception as exc:
            raise ValueError(f'Newman validation failed in {name}: {exc}\n{log.getvalue()}') from exc
        if name == 'test_guarded6_sources.py':
            result = namespace['result']
            if result.testsRun != 14 or not result.wasSuccessful():
                raise ValueError('Expected all fourteen guarded-six source checks to pass.')
            results['evidence_and_source_tests'] = result.testsRun
        else:
            if namespace['calls'] != 711 or namespace['owned'] != guarded6.IDS:
                raise ValueError('Expected 711 comparison calls and six verified owned scopes.')
            results['comparison_api_calls'] = namespace['calls']
    return results, log.getvalue()


def audit(root, previous, folder, stamp):
    if not connected(root):
        raise ValueError('The installed Newman guarded-six connector is required.')
    before = stable_state()
    snapshot = export_school(handoff.UID)
    owned = validate_scope()
    if owned != guarded6.IDS:
        raise ValueError('The six January Newman receipts must be applied before the final handoff.')
    assessment = load_assessment(root, {row['course_id'] for row in snapshot['courses']}, owned)
    validation, log = run_checks(root)
    validation.update(
        public_comparison_context='Actual run date with no applicant confirmation session',
        synthetic_offer_regression_context='Stored receipt dates and cutoff regression',
    )
    review, _, funding, _ = review126.load_review(root)
    courses = {row['course_id']: row for row in snapshot['courses']}
    tuitions = {row['id']: row for row in snapshot['tuitions']}
    fees = []
    for source in snapshot['sources']:
        tuition = tuitions[source['tuition_id']]
        row = courses[tuition['course_id']]
        facts = source['raw_fees']
        fees.append(dict(
            course_id=row['course_id'], title=row['title'], amount=guarded6.money(tuition['tuition_fee']),
            currency=tuition['currency'], academic_year=source['academic_year'],
            fee_basis=source['fee_basis'], exact_intake_start=facts['intake_start'],
            duration_months=facts['duration_months'], evidence=facts['evidence'],
        ))
    if len(fees) != 6 or {fee['course_id'] for fee in fees} != owned:
        raise ValueError('Newman fee provenance does not match the owned six.')
    reviewed = set(previous['universities']) | {handoff.UID}
    next_school = University.objects.filter(country='UK').exclude(pk__in=reviewed).order_by('university_id').first()
    next_export = export_school(next_school.pk) if next_school else None
    summary = dict(active_courses=126, retained_fee_scopes=6, outstanding_active_reviews=120,
                   public_quotes_without_confirmation=0, retired_courses=0)
    report = dict(
        university_id=handoff.UID, university_name=snapshot['university']['name'],
        status='reviewed_with_outstanding_cases', generated_at=stamp.isoformat(),
        audit_timestamp=stamp.timestamp(), audit_path=str(folder / 'newman-final-audit.json'),
        run_date=review126.today_local().isoformat(), database_changes=False, sources_revalidated=False,
        summary=summary, retained_fee_scopes=fees, validation=validation,
        outstanding_groups=dict(Counter(row['prior_classification'] for row in assessment['records'])),
        outstanding_cases=assessment['records'],
        assessment_provenance={key: value for key, value in assessment.items() if key != 'records'},
        initial_review_date=review['assessment_date'], saved_funding_review=funding,
        january_deposit_and_conditions_cutoff=guarded6.plan()['cutoff'],
        next_university=dict(id=next_school.pk, name=next_school.name) if next_school else None,
    )
    if stable_state() != before or export_school(handoff.UID) != snapshot:
        raise ValueError('Database changed during the audit. Rerun against a consistent snapshot.')
    return report, snapshot, next_export, log, before


class Command(BaseCommand):
    help = 'Audit the six retained Newman receipts and add Newman to the combined progress registers.'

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
            folder = base / ('newman-handoff-' + stamp.strftime('%Y%m%dT%H%M%S%fZ'))
            self.stdout.write('Validating Newman receipts, the 120 held records and the comparison checks.')
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                report, snapshot, next_export, log, before = audit(root, previous, folder, stamp)
            report['register_update_requested'] = not options['preview']
            combined, merged = handoff.merge(previous, text, report)
            proposed_md, proposed_json = merged.encode('utf-8'), json_bytes(combined)
            folder.mkdir()
            for name, value in (
                ('newman-final-audit.json', report),
                ('newman-database-snapshot.json', snapshot),
                ('outstanding-120-reviews.json', report['outstanding_cases']),
            ):
                (folder / name).write_bytes(json_bytes(value))
            (folder / 'newman-final-audit.md').write_text(handoff.section(report) + '\n', encoding='utf-8')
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
                self.stdout.write('Both combined registers updated with Newman UK013.')
            self.stdout.write('126 active records, 6 retained fee scopes, 120 held. 711 comparison calls and 14 source checks passed.')
            self.stdout.write(f'Audit folder: {folder}')
            if report['next_university']:
                school = report['next_university']
                self.stdout.write(f"Next UK university: {school['id']} {school['name']}")
        except Exception as exc:
            suffix = f' Audit folder: {folder}' if folder and folder.exists() else ''
            raise CommandError(str(exc) + suffix) from exc
