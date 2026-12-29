"""Report the proposed non-EEA fee scope and the current rows without writes."""

from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.models import Course, Tuition
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only

PLAN = Path("data/universities/uk/cccu/september22-import-preview.json")
PLAN_SHA = "40d683d9e55002fa59e2ff210b72fb128761c58a986f0091745156e3da7f1e8d"


def load_plan(root):
    raw = (root / PLAN).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != PLAN_SHA:
        raise ValueError("The September fee review differs from the verified package.")
    return json.loads(raw)


def build_report(plan, now):
    expected = {row["stored"]["course_id"]: row for row in plan["records"]}
    fields = tuple(next(iter(expected.values()))["stored"])
    with connection.execute_wrapper(read_only):
        courses = {
            row["course_id"]: row
            for row in Course.objects.using(connection.alias)
            .filter(university_id="UK017", pk__in=expected)
            .values(*fields)
        }
        fees = {course_id: [] for course_id in expected}
        for row in Tuition.objects.using(connection.alias).filter(
            course__university_id="UK017", course_id__in=expected,
        ).order_by("course_id", "residency", "pk").values(
            "pk", "course_id", "residency", "currency", "tuition_fee", "scholarship", "tuition_deposit",
        ):
            fees[row["course_id"]].append(row)

    records = []
    for course_id, reviewed in expected.items():
        current = courses.get(course_id)
        changed = {
            field: {"reviewed": old, "current": current[field]}
            for field, old in reviewed["stored"].items()
            if current is not None and current[field] != old
        }
        duplicated = sorted(key for key, count in Counter(
            row["residency"] for row in fees[course_id]
        ).items() if count > 1)
        blockers = ["university_course_page_fee_finalisation_pending"]
        if current is None:
            blockers.append("course_missing_from_uk017")
        if changed:
            blockers.append("stored_course_fields_changed")
        if duplicated:
            blockers.append("multiple_tuition_rows_per_residency")
        deadline = datetime.fromisoformat(reviewed["source_review"]["ucas"]["deadline"])
        records.append({
            "course_id": course_id,
            "reviewed_option": reviewed["source_review"],
            "current_course": current,
            "course_field_differences": changed,
            "current_tuition_rows": fees[course_id],
            "duplicate_residency_rows": duplicated,
            "documentary_fee_candidate": plan["candidate"] if current is not None and not changed and not duplicated else None,
            "ucas_equal_consideration_deadline_passed": now >= deadline,
            "blockers": blockers,
            "import_authorised": False,
        })

    return {
        "university_id": "UK017",
        "intake": "September 2027",
        "academic_year": "2027/28",
        "checked_at": now.isoformat(),
        "source_review_checked_at": plan["source_review_checked_at"],
        "source_review_mode": "dated_evidence",
        "assessed": len(records),
        "stored_course_matches": sum(r["current_course"] is not None and not r["course_field_differences"] for r in records),
        "documentary_fee_candidates": sum(r["documentary_fee_candidate"] is not None for r in records),
        "actionable_import_proposals": 0,
        "database_changes": False,
        "comparison_changes": False,
        "combined_register_changed": False,
        "funding_sources": plan["funding_sources"],
        "records": records,
    }


class Command(BaseCommand):
    help = "Preview the 22 reviewed September 2027 CCCU fee candidates. Writes a report only."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now()
        try:
            plan = load_plan(root)
            connection.ensure_connection()
            report = build_report(plan, now)
            folder = root / "logs/cccu" / now.strftime("september22-import-preview-%Y%m%dT%H%M%S%fZ")
            folder.mkdir(parents=True)
            path = folder / "reconciliation.json"
            path.write_text(json.dumps(report, default=str, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except (OSError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        summary = {key: value for key, value in report.items() if key not in {"records", "funding_sources"}}
        self.stdout.write(json.dumps(summary, indent=2))
        self.stdout.write(f"Report {path}")
