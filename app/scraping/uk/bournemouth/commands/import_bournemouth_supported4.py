"""Preview or atomically import the four reviewed Bournemouth international fees."""
from collections import Counter
from copy import deepcopy
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.management.commands.import_bcu_january4 import protected
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables, save
from app.scraping.uk.bournemouth import supported4_guard as guard
from app.scraping.uk.bournemouth import supported4_connector as september35_connector
from app.scraping.uk.bournemouth import supported4_evidence as september45
from app.scraping.uk.bournemouth.commands import correct_bournemouth_january3 as january
from app.scraping.uk.bournemouth.commands.review_bournemouth_september45 import check_inventory
from app.scraping.uk.bournemouth.commands import import_bournemouth_september35 as prior
from app.scraping.uk.bournemouth import guarded7
from app.scraping.uk.newman.review126 import today_local

UNIVERSITY = 'UK014'


def before_state(row):
    tuition_id = row['documentary_proposal']['intl_tuition_id']
    tuition, = [item for item in row['legacy_tuition_rows'] if item['id'] == tuition_id]
    return dict(course=row['before_course'], tuition=tuition)


def proposed_state(plan, row, evidence):
    return dict(
        course=guard.after_course(row), tuition=guard.after_tuition(row),
        source=guard.source_defaults(plan, row, evidence),
    )


def normalize_owned(snapshot, root, today):
    plan = september45.load_plan(root)
    proposals = plan["records"]
    if january.validate_database(january.load_plan(root), snapshot) != 'already_applied':
        raise ValueError('Expected all three January corrections to be applied.')
    by_tuition = {row['documentary_proposal']['intl_tuition_id']: row for row in proposals}
    owned = [src for src in snapshot['sources'] if src['tuition_id'] in by_tuition]
    if not owned:
        check_inventory(plan['records'], snapshot)
        return deepcopy(snapshot)
    if len(owned) != len(proposals) or {src['tuition_id'] for src in owned} != set(by_tuition):
        raise ValueError('Partial Bournemouth import or conflicting tuition sources.')
    normal = deepcopy(snapshot)
    courses = {item['course_id']: item for item in normal['courses']}
    tuitions = {item['id']: item for item in normal['tuitions']}
    audit_ids = set()
    for src in owned:
        tid = src['tuition_id']
        row = by_tuition[tid]
        cid = row['course_id']
        if not guard.owned_source(plan, row, src, today, require_fresh=False):
            raise ValueError(f'{cid} owned source scope or evidence differs.')
        evidence = src['raw_fees']['evidence']
        expected = proposed_state(plan, row, evidence)
        if january.without_update_time(courses[cid]) != january.without_update_time(expected['course']):
            raise ValueError(f'{cid} imported course changed.')
        if january.normalized_tuition([tuitions[tid]]) != january.normalized_tuition([expected['tuition']]):
            raise ValueError(f'{cid} imported tuition changed.')
        audit, = [item for item in normal['tuition_update_audits'] if
                  item['tuition_id'] == tid and item['course_identifier'] == cid and item['residency'] == 'INTL']
        if audit['before'] != before_state(row) or audit['after'] != expected:
            raise ValueError(f'{cid} import audit differs.')
        audit_ids.add(audit['id'])
        courses[cid].update(row['before_course'])
        tuitions[tid].update(before_state(row)['tuition'])
    normal['sources'] = [item for item in normal['sources'] if item['tuition_id'] not in by_tuition]
    normal['tuition_update_audits'] = [item for item in normal['tuition_update_audits'] if item['id'] not in audit_ids]
    check_inventory(plan['records'], normal)
    return normal


def read_state(plan, proposals, root, today):
    with connection.execute_wrapper(readonly):
        snapshot = export_school(UNIVERSITY)
        normal = normalize_owned(snapshot, root, today)
        original_plan = prior.september45.load_plan(root)
        original_proposals = [r for r in original_plan['records'] if r['documentary_proposal']]
        if prior.inspect(original_plan, original_proposals, normal, root, today) != 'already_imported':
            raise ValueError('The original 35 fee receipts must reconcile.')
        check_inventory(guarded7.load_plan(root)['records'], normal)
        tids = {r['intl_tuition_id'] for r in proposals}
        state = 'already_imported' if any(r['tuition_id'] in tids for r in snapshot['sources']) else 'ready'
    return snapshot, state


def write_proposals(items):
    for item in items:
        cid = item['course_id']
        after = item['after']
        if Course.objects.filter(pk=cid, university_id=UNIVERSITY).update(
            **{key: after['course'][key] for key in ('start_year', 'location')}, updated_at=timezone.now(),
        ) != 1:
            raise ValueError(f'{cid} course row missing during apply.')
        tuition = after['tuition']
        tid = tuition['id']
        if Tuition.objects.filter(pk=tid, course_id=cid, residency='INTL').update(
            tuition_fee=tuition['tuition_fee'], currency='GBP', scholarship=0,
            scholarship_source_id=None, tuition_deposit=None,
        ) != 1:
            raise ValueError(f'{cid} international tuition row missing during apply.')
        TuitionSource.objects.create(tuition_id=tid, **after['source'])
        TuitionUpdateAudit.objects.create(
            tuition_id=tid, course_identifier=cid, residency='INTL',
            before=item['before'], after=after,
        )


class Command(BaseCommand):
    help = 'Preview or apply four reviewed Bournemouth September 2027 international entry-year fees.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--accept-intake-change', action='store_true')
        parser.add_argument('--use-reviewed-source-review', action='store_true')

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / 'logs/bournemouth' / ('supported4-import-' + timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        path = folder / 'reconciliation.json'
        report = dict(
            university_id=UNIVERSITY, plan_sha256=september45.PLAN_SHA, database_changes=False,
            changed_records=0, confirmed_awards=0, numeric_deposit_quotes=0, combined_register_changed=False,
        )
        try:
            connected = september35_connector.connected(root)
            report['comparison_guard_installed'] = connected
            if options['apply'] and not connected:
                raise ValueError('Install the Bournemouth September comparison guard first.')
            plan = september45.load_plan(root)
            proposals = [row for row in plan['records'] if row['documentary_proposal']]
            if len(proposals) != 4 or any(
                row['before_course']['start_year'] != 2026
                or row['before_course']['start_month'] != 'September'
                or row['documentary_proposal']['course_changes'].get('start_year') != 2027
                or set(row['documentary_proposal']['course_changes']) - {'start_year', 'location'}
                for row in proposals
            ):
                raise ValueError('Expected exactly four reviewed September intake changes.')
            today = today_local()
            connection.ensure_connection()
            initial, state = read_state(plan, proposals, root, today)
            report.update(held_records=68, january_corrections_retained=3, state=state)
            if state == 'ready':
                self.prepare_or_apply(root, folder, report, plan, proposals, initial, today, options)
        except (OSError, ValueError, KeyError, TypeError, DatabaseError) as exc:
            save(path, dict(report, state='blocked_or_rolled_back', error=str(exc)))
            raise CommandError(f'{exc} Report: {path}') from exc
        try:
            save(path, report)
        except OSError as exc:
            if report['database_changes']:
                raise CommandError(f'Database import committed. Report write failed: {exc}. Recovery: {folder / "recovery-before.json"}') from exc
            raise
        self.stdout.write(
            f"Bournemouth supported4: {report['state']}. Changed records: {report['changed_records']}; "
            f"proposed records: {report.get('proposed_records', 0)}; outstanding after apply: 68."
        )
        if 'source_counts' in report:
            counts = report['source_counts']
            self.stdout.write(
                f"Required sources: {counts.get('live_http_validated', 0)} live, "
                f"{counts.get('reviewed_capture_after_http_403', 0)} dated captures."
            )
        self.stdout.write(f'Report: {path}')

    def prepare_or_apply(self, root, folder, report, plan, proposals, initial, today, options):
        apply = options['apply']
        if apply and not options['accept_intake_change']:
            raise ValueError('Apply requires --accept-intake-change.')
        if today >= guard.INTAKE:
            raise ValueError('September 2027 has arrived. Reassess the intake before importing.')
        if apply:
            require_atomic_tables()
        receipts = september45.collect(plan, today, options['use_reviewed_source_review'])
        counts = Counter(receipt['method'] for receipt in receipts.values())
        report.update(source_receipts=receipts, source_counts=dict(counts))
        if counts['blocked']:
            raise ValueError(f"{counts['blocked']} required source(s) need rechecking. See source_receipts.")
        if read_state(plan, proposals, root, today) != (initial, 'ready'):
            raise ValueError('Bournemouth records changed during the source checks. Run a fresh preview.')
        items = [
            dict(course_id=row['course_id'], before=before_state(row),
                 after=proposed_state(plan, row, guard.evidence_for(plan, row, receipts)))
            for row in proposals
        ]
        report.update(state='preview', proposed_records=len(items), items=items)
        if not apply:
            return

        ids = {item['course_id'] for item in items}
        with transaction.atomic(durable=True):
            University.objects.select_for_update().get(pk=UNIVERSITY)
            list(Course.objects.select_for_update().filter(university_id=UNIVERSITY).order_by('pk'))
            list(Tuition.objects.select_for_update().filter(course_id__in=ids).order_by('pk'))
            list(TuitionSource.objects.select_for_update().filter(tuition__course_id__in=ids).order_by('pk'))
            if read_state(plan, proposals, root, today) != (initial, 'ready'):
                raise ValueError('Bournemouth records changed before apply. Run a fresh preview.')
            if not september35_connector.connected(root) or september45.load_plan(root) != plan:
                raise ValueError('Comparison guard or reviewed plan changed before apply.')
            run_day = today_local()
            if any(
                not guard.evidence_valid(plan, row, item['after']['source']['raw_fees']['evidence'],
                                         run_day, require_fresh=True)
                for row, item in zip(proposals, items)
            ):
                raise ValueError('Evidence expired before apply. Recheck the sources.')
            with connection.execute_wrapper(readonly):
                before_protected = protected(ids)
            save(folder / 'recovery-before.json', dict(report, state='prepared', protected_hashes=before_protected))
            write_proposals(items)
            if read_state(plan, proposals, root, run_day)[1] != 'already_imported':
                raise ValueError('Post-write ownership verification failed.')
            with connection.execute_wrapper(readonly):
                if protected(ids) != before_protected:
                    raise ValueError('Protected records changed during apply.')
        report.update(state='applied', database_changes=True, changed_records=len(items))
