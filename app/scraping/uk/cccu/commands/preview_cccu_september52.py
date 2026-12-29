"""Django entry point for the read-only UK017 September preview."""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.models import Course
from app.scraping.uk.cccu import september52


def read_only(execute, sql, params, many, context):
    if not sql.lstrip().upper().startswith("SELECT "):
        raise ValueError("The September preview only permits database SELECT statements.")
    return execute(sql, params, many, context)


def validate_database(plan):
    expected = {row["stored"]["course_id"]: row["stored"] for row in plan["records"]}
    with connection.execute_wrapper(read_only):
        active = Course.objects.using(connection.alias).filter(university_id="UK017", is_active=True)
        ids = sorted(active.values_list("course_id", flat=True))
        september52.require(ids == plan["active_ids"], "UK017 active course IDs differ from the reviewed export.")
        actual = {row["course_id"]: row for row in active.filter(pk__in=expected).values(*september52.COURSE_FIELDS)}
    changed = sorted(cid for cid, row in expected.items() if actual.get(cid) != row)
    september52.require(not changed, "Reviewed course fields differ for " + ", ".join(changed))


class Command(BaseCommand):
    help = "Preview course details and applications for 52 UK017 September 2027 records."

    def add_arguments(self, parser):
        parser.add_argument("--use-reviewed-source-review", action="store_true",
                            help="Use dated evidence when live access fails through a network error, HTTP 403 or HTTP 429.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / "logs/cccu" / timezone.now().strftime("september52-preview-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True)
        try:
            plan = september52.load_plan(root)
            # Allow the database driver to initialize its session before the SELECT guard.
            connection.ensure_connection()
            validate_database(plan)
            now = timezone.now()
            reviewed = None
            if options["use_reviewed_source_review"]:
                reviewed = september52.load_reviewed(root, plan, now)
                if reviewed is None:
                    self.stderr.write("Dated evidence is outside its validity window. Checking live sources only.")
            report = september52.preview(plan, now=now, reviewed=reviewed)
            validate_database(plan)
        except (OSError, ValueError) as exc:
            (folder / "failure.json").write_text(
                json.dumps({"error": str(exc), "database_changes": False}, indent=2), encoding="utf-8")
            raise CommandError(f"{exc} Report folder {folder}") from exc
        report["database_scope_matches_export"] = True
        path = folder / "reconciliation.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.stdout.write(json.dumps({k: v for k, v in report.items() if k not in {"records", "source_checks"}}, indent=2))
        self.stdout.write(f"Report {path}")
