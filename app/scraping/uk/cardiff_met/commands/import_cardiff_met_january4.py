"""Preview, stage, or apply four exact Cardiff Met January 2027 MSc fees."""

from datetime import datetime, timezone as utc
import json
from pathlib import Path
from urllib.error import URLError

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from app.scraping.uk.bcu.retirement_service import require_atomic_tables
from app.scraping.uk.bnu.supply_chain_update import write_atomic
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only
from .preview_cardiff_met_january4 import load_plan
from .. import january4_comparison as compare
from ..january4_import import apply_rows, deadline, inspect
from ..january4_sources import recheck


def require_open(plan):
    now = timezone.now()
    first = datetime.fromisoformat(plan["review_date"] + "T00:00:00+00:00")
    if not first <= now < deadline(plan):
        raise ValueError("Outside the reviewed January application window.")
    return now


def save_report(path, report):
    write_atomic(path, (json.dumps(report, indent=2, default=str, ensure_ascii=False) + "\n").encode("utf-8"))


class Command(BaseCommand):
    help = "Guard four Cardiff Met January 2027 MSc international course fees."

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--stage", action="store_true", help="Install the scoped comparison hook with a backup.")
        mode.add_argument("--apply", action="store_true", help="Recheck official sources and apply the four fees.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("january4-import-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True, exist_ok=False)
        path = folder / "reconciliation.json"
        report = {"university_id": "UK018", "run_at": now.isoformat(), "changed": 0,
                  "comparison_source_changed": False, "combined_register_changed": False}
        try:
            if options["stage"] and options["apply"]:
                raise ValueError("Select either stage or apply.")
            plan = load_plan(root)
            report["application_deadline_uk"] = deadline(plan).isoformat()
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                rows = inspect(plan)
            report["records"] = [
                {key: row[key] for key in ("course_id", "before", "after", "state")} for row in rows
            ]
            view = root / "app/views.py"
            raw = view.read_bytes()
            staged = compare.patch(raw)
            report["comparison_hook_installed"] = staged == raw
            if rows[0]["state"] == "already_imported":
                if staged != raw:
                    raise ValueError("The imported fees are present, but the comparison hook needs review.")
                report.update(status="already_imported", proposed=0)
            else:
                require_open(plan)
                report["proposed"] = len(rows)
                if options["apply"] and staged != raw:
                    raise ValueError("Run --stage before applying the tuition updates.")
                sources = recheck(plan)
                evidence = {"checked_at": require_open(plan).isoformat(), "sources": sources}
                report["source_evidence"] = evidence
                if options["stage"]:
                    report["status"] = "already_staged"
                    if staged != raw:
                        backup = folder / "views.py.before"
                        backup.write_bytes(raw)
                        write_atomic(view, staged, expected=raw)
                        report.update(status="staged", comparison_source_changed=True,
                                      comparison_hook_installed=True, comparison_backup=str(backup))
                elif options["apply"]:
                    require_atomic_tables()
                    report["status"] = "validated_before_apply"
                    save_report(path, report)
                    with transaction.atomic():
                        locked = inspect(plan, lock=True)
                        if view.read_bytes() != raw:
                            raise ValueError("The comparison hook changed during apply.")
                        require_open(plan)
                        if locked[0]["state"] == "already_imported":
                            report.update(status="already_imported", proposed=0)
                        else:
                            apply_rows(plan, locked, evidence)
                            if inspect(plan, lock=True)[0]["state"] != "already_imported":
                                raise ValueError("Fee receipts could not be reconciled.")
                            require_open(plan)
                    if report["status"] == "validated_before_apply":
                        report.update(status="applied", changed=len(locked))
                else:
                    report["status"] = "preview"
        except (OSError, URLError, SyntaxError, ValueError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc
        try:
            save_report(path, report)
        except OSError as exc:
            raise CommandError(f"State {report['status']}; {report['changed']} fee rows changed. "
                               f"Could not write the final report at {path}: {exc}") from exc
        self.stdout.write(f"Cardiff Met January4: {report['status']}. Proposed {report['proposed']}, "
                          f"changed {report['changed']}. Comparison hook installed: "
                          f"{report['comparison_hook_installed']}.")
        self.stdout.write(f"Report {path}")
