"""Preview, stage or atomically import the eight reviewed September options."""

from datetime import timezone as utc
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from app.scraping.uk.bcu.retirement_service import require_atomic_tables
from app.scraping.uk.bnu.supply_chain_update import write_atomic
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only
from .. import september8_comparison as compare
from ..september8_import import APPLICATION_STATUS, apply_rows, inspect, load_fees, require
from .import_cardiff_met_january4 import save_report
from .preview_cardiff_met_september8 import build_report, load_plan


class Command(BaseCommand):
    help = "Guard six Cardiff Met September updates and two new international MSc options."

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--stage", action="store_true", help="Install the scoped comparison hook with a backup.")
        mode.add_argument("--apply", action="store_true", help="Apply the eight verified published fees atomically.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("september8-import-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True, exist_ok=False)
        path = folder / "reconciliation.json"
        report = {"university_id": "UK018", "run_at": now.isoformat(),
                  "application_status": APPLICATION_STATUS, "changed": 0,
                  "database_changes": False, "comparison_source_changed": False}
        try:
            require(not (options["apply"] and options["stage"]), "Select either stage or apply.")
            plan = load_plan(root)
            fees = load_fees(root)
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                rows = inspect(plan, fees)
            report["records"] = rows
            view = root / "app/views.py"
            original = view.read_bytes()
            staged = compare.patch(original)
            report["comparison_hook_installed"] = staged == original
            if rows[0]["state"] == "already_imported":
                require(staged == original, "The imported fees need the September comparison hook.")
                report.update(status="already_imported", proposed=0)
            else:
                if options["apply"]:
                    require(staged == original, "Run --stage before applying the September import.")
                preview = build_report(plan, now)
                report["source_preview"] = preview
                require((preview["proposed_updates"], preview["proposed_additions"], preview["held"]) == (6, 2, 0),
                        "The live preview did not clear all six updates and two additions.")
                report["proposed"] = 8
                if options["stage"]:
                    report["status"] = "already_staged"
                    if staged != original:
                        backup = folder / "views.py.before"
                        backup.write_bytes(original)
                        write_atomic(view, staged, expected=original)
                        report.update(status="staged", comparison_source_changed=True,
                                      comparison_hook_installed=True, comparison_backup=str(backup))
                elif options["apply"]:
                    require_atomic_tables()
                    report["status"] = "validated_before_apply"
                    save_report(path, report)
                    with transaction.atomic():
                        locked = inspect(plan, fees, lock=True)
                        require(view.read_bytes() == original, "The comparison hook changed during apply.")
                        if locked[0]["state"] == "original":
                            apply_rows(plan, locked, preview)
                            require(inspect(plan, fees, lock=True)[0]["state"] == "already_imported",
                                    "September import verification failed.")
                        else:
                            report.update(status="already_imported", proposed=0)
                    if report["status"] == "validated_before_apply":
                        report.update(status="applied", changed=8, database_changes=True, records=locked)
                else:
                    report["status"] = "preview"
        except (DatabaseError, OSError, SyntaxError, ValueError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc

        try:
            save_report(path, report)
        except OSError as exc:
            raise CommandError(f"State {report['status']}; {report['changed']} records changed. "
                               f"Could not write the final report at {path}: {exc}") from exc
        self.stdout.write(f'Cardiff Met September8: {report["status"]}. Proposed {report["proposed"]}, '
                          f'changed {report["changed"]}. Comparison hook installed: '
                          f'{report["comparison_hook_installed"]}.')
        self.stdout.write(f"Report {path}")
