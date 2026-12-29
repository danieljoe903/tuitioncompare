"""Preview four January 2027 Cardiff Met candidates and retain later-intake evidence."""

from datetime import datetime, timezone as utc_timezone
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.models import Course, Tuition
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only

PLAN = Path("data/universities/uk/cardiff_met/january4-preview.json")
PLAN_SHA = "72161433a6bb9eeedb017ee4921ed60b12ab7d3adc39282de1811259f15539a8"


def load_plan(root):
    raw = (root / PLAN).read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != PLAN_SHA:
        raise ValueError("Cardiff Met evidence differs from the reviewed package.")
    return json.loads(raw)


def fee_snapshot(rows):
    return [
        {key: Decimal(str(value)) if value is not None and key in {"tuition_fee", "scholarship", "tuition_deposit"}
         else value for key, value in row.items()}
        for row in sorted(rows, key=lambda row: row["id"])
    ]


def build_report(plan, now):
    expected = {row["course"]["course_id"]: row for row in plan["records"]}
    course_fields = tuple(next(iter(expected.values()))["course"])
    tuition_fields = tuple(next(iter(expected.values()))["tuitions"][0])
    with connection.execute_wrapper(read_only):
        courses = {row["course_id"]: row for row in Course.objects.using(connection.alias)
                   .filter(university_id="UK018", pk__in=expected).values(*course_fields)}
        fees = {course_id: [] for course_id in expected}
        for row in Tuition.objects.using(connection.alias).filter(
            course__university_id="UK018", course_id__in=expected,
        ).values(*tuition_fields):
            fees[row["course_id"]].append(row)

    deadline = datetime.fromisoformat(plan["january"]["application_deadline_uk"])
    passed = now >= deadline
    records = []
    for course_id, reviewed in expected.items():
        course_matches = courses.get(course_id) == reviewed["course"]
        tuition_matches = fee_snapshot(fees[course_id]) == fee_snapshot(reviewed["tuitions"])
        holds = []
        if not course_matches:
            holds.append("stored_course_fields_differ_from_review")
        if not tuition_matches:
            holds.append("stored_tuition_rows_differ_from_review")
        if passed:
            holds.append("published_january_application_deadline_reached")
        records.append({
            "course_id": course_id,
            "current_course": courses.get(course_id),
            "current_tuition_rows": fee_snapshot(fees[course_id]),
            "course_matches_review": course_matches,
            "tuition_matches_review": tuition_matches,
            "january_reviewed_course": reviewed["january_course"],
            "january_fee_candidate": plan["january"]["fee"] if course_matches and tuition_matches else None,
            "later_intakes": reviewed["later_intakes"],
            "holds": holds,
            "import_authorised": False,
        })
    return {
        "university_id": "UK018",
        "intake": "January 2027",
        "run_at": now.isoformat(),
        "source_review_mode": "dated_evidence",
        "source_review_date": plan["review_date"],
        "assessed": len(records),
        "stored_course_matches": sum(r["course_matches_review"] for r in records),
        "stored_tuition_matches": sum(r["tuition_matches_review"] for r in records),
        "documentary_january_fee_candidates": sum(r["january_fee_candidate"] is not None for r in records),
        "january_application_deadline_uk": deadline.isoformat(),
        "january_application_deadline_reached": passed,
        "september_advertised_courses": sum(
            r["later_intakes"]["september_2027"]["status"] == "advertised_course_page" for r in records),
        "may_confirmed_courses": sum(r["later_intakes"]["may_2027"]["confirmed"] for r in records),
        "actionable_import_proposals": 0,
        "database_changes": False,
        "comparison_changes": False,
        "combined_register_changed": False,
        "january_evidence": plan["january"],
        "later_intake_deadlines": plan["later_intake_deadlines"],
        "sources": plan["sources"],
        "records": records,
    }


class Command(BaseCommand):
    help = "Read-only preview for four Cardiff Met January 2027 MSc fee candidates."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc_timezone.utc)
        try:
            plan = load_plan(root)
            connection.ensure_connection()
            report = build_report(plan, now)
            folder = root / "logs/cardiff-met" / now.strftime("january4-preview-%Y%m%dT%H%M%S%fZ")
            folder.mkdir(parents=True)
            path = folder / "reconciliation.json"
            path.write_text(json.dumps(report, default=str, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except (OSError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        summary = {k: v for k, v in report.items() if k not in {"records", "sources", "january_evidence", "later_intake_deadlines"}}
        self.stdout.write(json.dumps(summary, indent=2))
        self.stdout.write(f"Report {path}")
