"""Dry-run or atomically apply the reviewed BNU entry-year tuition changes."""
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables, save
from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu import pgt12_comparison as comparison
from app.scraping.uk.bnu.pgt12_import import IDS, UNIVERSITY_ID, inspect, load_plan


def read_state(baseline, items):
    with connection.execute_wrapper(readonly):
        return inspect(export_school(UNIVERSITY_ID), baseline, items)


def require_current(prepared):
    today = evidence.today_local()
    evidence.require(date.fromisoformat(prepared["reviewed_on"]) <= today
                     <= date.fromisoformat(prepared["review_until"]),
                     "The dated BNU evidence needs rechecking before apply.")


def write_items(items):
    for item in items:
        course_id = item["course_id"]
        after = item["after"]
        evidence.require(
            Course.objects.filter(pk=course_id, university_id=UNIVERSITY_ID).update(
                **item["course_changes"], updated_at=timezone.now()
            ) == 1,
            f"{course_id}: expected one course update.",
        )
        tuition = after["tuition"]
        tuition_id = tuition["id"]
        evidence.require(
            Tuition.objects.filter(pk=tuition_id, course_id=course_id, residency="INTL").update(
                tuition_fee=tuition["tuition_fee"], currency=tuition["currency"],
                scholarship=tuition["scholarship"], scholarship_source_id=None, tuition_deposit=None,
            ) == 1,
            f"{course_id}: expected one international tuition update.",
        )
        TuitionSource.objects.create(tuition_id=tuition_id, **after["source"])
        TuitionUpdateAudit.objects.create(
            tuition_id=tuition_id, course_identifier=course_id, residency="INTL",
            before=item["before"], after=after,
        )


class Command(BaseCommand):
    help = "Dry-run or apply the 12 reviewed BNU 2027 intake-year and annual fee updates."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Commit the reviewed batch.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / "logs/bnu" / ("pgt12-import-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        report_path = folder / "reconciliation.json"
        report = {"university_id": UNIVERSITY_ID, "database_changes": False, "changed_records": 0}
        try:
            baseline, prepared, items = load_plan(root)
            connection.ensure_connection()
            state = read_state(baseline, items)
            views = root / "app/views.py"
            # Preview stays usable while the comparison hold is awaiting installation.
            try:
                hold_installed = comparison.installed(root) if views.is_file() else False
            except (OSError, ValueError, SyntaxError) as exc:
                hold_installed = False
                report["comparison_hold_check"] = str(exc)
            today = evidence.today_local()
            report.update(
                state="preview" if state == "ready" else state, run_date=today.isoformat(),
                source_reviewed_on=prepared["reviewed_on"], source_review_until=prepared["review_until"],
                source_recheck_required=not date.fromisoformat(prepared["reviewed_on"]) <= today
                    <= date.fromisoformat(prepared["review_until"]),
                live_sources_checked=False, comparison_hold_installed=hold_installed,
                proposed_records=len(items), items=items, held_overlaps=prepared["overlaps"],
            )
            if options["apply"] and state == "ready":
                evidence.require(hold_installed, "Install the BNU comparison hold before applying.")
                require_current(prepared)
                require_atomic_tables()
                with transaction.atomic(durable=True):
                    University.objects.select_for_update().get(pk=UNIVERSITY_ID)
                    list(Course.objects.select_for_update().filter(university_id=UNIVERSITY_ID).order_by("pk"))
                    list(Tuition.objects.select_for_update().filter(course_id__in=IDS).order_by("pk"))
                    evidence.require(read_state(baseline, items) == "ready",
                                     "BNU records changed since the dry run.")
                    evidence.require(comparison.installed(root),
                                     "The BNU comparison hold changed before apply.")
                    require_current(prepared)
                    save(folder / "recovery-before.json", report)
                    write_items(items)
                    evidence.require(read_state(baseline, items) == "already_imported",
                                     "The post-write verification failed.")
                report.update(state="applied", database_changes=True, changed_records=len(items))
        except (OSError, ValueError, KeyError, SyntaxError, DatabaseError) as exc:
            save(report_path, dict(report, state="blocked_or_rolled_back", error=str(exc)))
            raise CommandError(f"{exc} Report: {report_path}") from exc
        try:
            save(report_path, report)
        except OSError as exc:
            if report["database_changes"]:
                raise CommandError(f"Batch committed. Report write failed. Recovery: {folder / 'recovery-before.json'}") from exc
            raise
        self.stdout.write(
            f"BNU postgraduate12: {report['state']}. Proposed: {len(items)}. "
            f"Changed: {report['changed_records']}. Comparison hold: {hold_installed}."
        )
        self.stdout.write(f"Report {report_path}")
