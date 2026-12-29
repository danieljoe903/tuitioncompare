"""Run the UK scholarship adapters without refreshing course or fee records."""

import json
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from app.scraping.uk.refresh.commands.update_uk_database import write_json
from app.scraping.uk.refresh.commands.update_uk_database import refresh_scholarships


UK_IDS = {f"UK{number:03d}" for number in range(1, 21)}


class Command(BaseCommand):
    help = "Refresh year-aware UK scholarship records only; course and tuition values are not refreshed."

    def add_arguments(self, parser):
        parser.add_argument("--university-ids", default="", help="Comma-separated UK001–UK020 subset.")

    def handle(self, *args, **options):
        requested = self.parse_ids(options["university_ids"])
        started = datetime.now(timezone.utc)
        report = {
            "run_at": started.isoformat(),
            "scope": requested,
            "mode": "scholarship_only_database_update",
            "status": "running",
            "results": [],
            "database_changes": False,
        }
        report_dir = Path(settings.BASE_DIR) / "logs" / "uk-database-refresh"
        report_path = report_dir / f"scholarships-{started.strftime('%Y%m%dT%H%M%SZ')}.json"
        try:
            for university_id in requested:
                result = refresh_scholarships(university_id)
                report["results"].append(result)
                report["database_changes"] = report["database_changes"] or bool(result.get("updated"))
        except Exception as exc:
            report["status"] = "failed"
            report["error"] = f"{type(exc).__name__}: {exc}"
            write_json(report_path, report)
            raise CommandError(f"Scholarship-only refresh failed: {exc}. Report: {report_path}") from exc

        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        report["status"] = "partial" if any(item.get("pending") for item in report["results"]) else "success"
        write_json(report_path, report)
        changed = sum(bool(item.get("updated")) for item in report["results"])
        pending = sum(len(item.get("pending", [])) for item in report["results"])
        self.stdout.write(f"UK scholarship-only refresh {report['status']}: {changed} universities changed; {pending} pending.")
        self.stdout.write(f"Report: {report_path}")

    @staticmethod
    def parse_ids(value):
        if not value.strip():
            return sorted(UK_IDS)
        ids = [part.strip().upper() for part in value.split(",") if part.strip()]
        if len(ids) != len(set(ids)):
            raise CommandError("Duplicate university IDs in scope.")
        invalid = sorted(set(ids) - UK_IDS)
        if invalid:
            raise CommandError(f"Out-of-scope university IDs: {', '.join(invalid)}; UK021+ are excluded.")
        return sorted(ids)
