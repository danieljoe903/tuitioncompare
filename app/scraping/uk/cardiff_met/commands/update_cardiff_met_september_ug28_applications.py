"""Preview or atomically record the 28 reviewed Cardiff Met UCAS routes."""

from datetime import timezone as utc
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from app.models import TuitionSource
from app.scraping.uk.bcu.retirement_service import require_atomic_tables
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only
from .. import september_ug28_comparison
from ..september_ug28_applications import load_review
from .import_cardiff_met_january4 import save_report
from .preview_cardiff_met_september_ug28 import load_plan, require
from .preview_cardiff_met_september_ug28_applications import inspect_applications


class Command(BaseCommand):
    help = "Preview or record published September 2027 UCAS routes for the 28 existing fee receipts."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Save the 28 application observations atomically.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("september-ug28-applications-update-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True, exist_ok=False)
        path = folder / "reconciliation.json"
        report = {
            "university_id": "UK018", "run_at": now.isoformat(), "live_source_refresh": False,
            "database_changes": False, "combined_register_changed": False,
            "matched": 0, "proposed": 0, "changed": 0,
        }
        try:
            plan = load_plan(root)
            review = load_review(root)
            view = root / "app/views.py"
            before = view.read_bytes()
            require(september_ug28_comparison.patch(before, plan) == before,
                    "The September undergraduate comparison hook must be installed.")
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                records, updates = inspect_applications(plan, review)
            report.update(
                status="preview" if updates else "already_applied",
                matched=len(records), proposed=len(updates), records=records,
                reviewed_on_lagos=review["reviewed_on_lagos"], ucas=review["ucas"],
                cardiff_met_international=review["cardiff_met_international"],
                start_day_observations=review["start_day_observations"],
            )
            if options["apply"] and updates:
                require_atomic_tables()
                save_report(path, {**report, "status": "validated_before_apply"})
                with transaction.atomic(using=connection.alias):
                    _, locked = inspect_applications(plan, review, lock=True)
                    require(view.read_bytes() == before, "The comparison hook changed during application update.")
                    for source_id, payload in locked:
                        affected = TuitionSource.objects.using(connection.alias).filter(pk=source_id).update(
                            raw_fees=payload
                        )
                        require(affected == 1, "An application update did not affect one tuition source.")
                    verified_records, remaining = inspect_applications(plan, review, lock=True)
                    require(not remaining, "Application observations failed verification after the update.")
                report.update(
                    status="applied" if locked else "already_applied",
                    proposed=len(locked), changed=len(locked), database_changes=bool(locked),
                    records=verified_records,
                )
        except (DatabaseError, OSError, SyntaxError, ValueError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc

        try:
            save_report(path, report)
        except OSError as exc:
            raise CommandError(
                f"State {report['status']}; {report['changed']} records changed. "
                f"Could not write the final report at {path}: {exc}"
            ) from exc
        self.stdout.write(
            f"Cardiff Met undergraduate application update: {report['status']}. "
            f"{report['matched']} matched, {report['proposed']} proposed, {report['changed']} changed."
        )
        self.stdout.write(f"Report {path}")
