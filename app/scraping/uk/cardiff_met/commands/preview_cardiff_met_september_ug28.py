"""Read-only reconciliation for 28 standard Cardiff Met undergraduate options."""

from collections import defaultdict
from datetime import timezone as utc
from hashlib import sha256
import json
from pathlib import Path
import re
from unicodedata import normalize

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only
from ..january4_sources import fetch, one, require, visible
from .preview_cardiff_met_january4 import fee_snapshot
from .preview_cardiff_met_september8 import check_source


PLAN_PATH = Path("data/universities/uk/cardiff_met/september_ug28_preview.json")
PLAN_SHA = "b322fb6e6e5aa0a217629cad8cd6c969cabe8d4c1ec819e88ef2029499fc51de"
INTAKE = re.compile(r"\b(?:sep(?:t(?:ember)?)?|autumn)\b", re.I)
TITLE_INTAKE = re.compile(
    r"\b(?:sep(?:t(?:ember)?)?|autumn)(?:\s+20\d\d)?(?:\s+(?:start|entry|intake))?\b"
    r"|\b(?:full[\s-]+time|hons|honours|bsc|ba|llb|bachelor of (?:arts|science|law))\b",
    re.I,
)


def load_plan(root):
    raw = (root / PLAN_PATH).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == PLAN_SHA, "The reviewed undergraduate plan differs.")
    return json.loads(raw)


def check_fee(raw, amount):
    table = one(r'<section\b[^>]*id="international"[^>]*>(.*?)</section>',
                raw.decode("utf-8"), "international fee section")
    require("Academic Year 2027/2028" in visible(table.encode())
            and "Full-Time Programmes" in visible(table.encode()),
            "The published fee year or study mode differs.")
    cell = one(r"<tr\b[^>]*>\s*<td>Undergraduate\s*(?:&ndash;|&#8211;|–|-)\s*2027 Intake</td>"
               r"\s*<td>([^<]+)</td>\s*</tr>", table, "2027 undergraduate international fee")
    require(visible(cell.encode()).replace(",", "") == str(amount), "The published undergraduate fee differs.")
    return {"academic_year": "2027/28", "currency": "GBP", "amount": amount}


def title_key(title):
    title = normalize("NFKC", title).casefold().replace("&", " and ")
    return tuple(re.findall(r"[a-z0-9]+", TITLE_INTAKE.sub(" ", title)))


def potential_duplicates(courses, row):
    baseline = row["course"]
    expected_title = title_key(baseline["title"])
    return [
        course["course_id"] for course in courses
        if course["course_id"] != baseline["course_id"]
        and INTAKE.search(f'{course["start_month"]} {course["intake_months"]}')
        and ((course["ucas_cao_code"] or "").strip().upper() == row["ucas_code"]
             or title_key(course["title"]) == expected_title)
    ]


def build_report(plan, checked_at, fetch_page=fetch):
    ids = [row["course"]["course_id"] for row in plan["records"]]
    with connection.execute_wrapper(read_only):
        courses = list(Course.objects.using(connection.alias).filter(university_id=plan["university_id"])
                       .order_by("pk").values(*plan["records"][0]["course"]))
        fee_fields = tuple(plan["records"][0]["tuitions"][0])
        tuitions = list(Tuition.objects.using(connection.alias).filter(course_id__in=ids).values(*fee_fields))
        intl_ids = [row["id"] for row in tuitions if row["residency"] == "INTL"]
        existing_sources = set(TuitionSource.objects.using(connection.alias)
                               .filter(tuition_id__in=intl_ids).values_list("tuition_id", flat=True))
        audited_courses = set(TuitionUpdateAudit.objects.using(connection.alias)
                              .filter(course_identifier__in=ids, residency="INTL")
                              .values_list("course_identifier", flat=True))
        audited_fees = set(TuitionUpdateAudit.objects.using(connection.alias)
                           .filter(tuition_id__in=intl_ids).values_list("tuition_id", flat=True))
    course_by_id = {row["course_id"]: row for row in courses}
    tuition_by_course = defaultdict(list)
    for fee in tuitions:
        tuition_by_course[fee["course_id"]].append(fee)

    amount = plan["entry_year_annual_tuition_gbp"]
    fee_source = check_source(plan["source_fee_url"], lambda raw: check_fee(raw, amount), fetch_page)
    results = []
    for row in plan["records"]:
        baseline = row["course"]
        cid = baseline["course_id"]
        course = course_by_id.get(cid)
        current_fees = tuition_by_course[cid]
        duplicates = potential_duplicates(courses, row)
        holds = []
        if course != baseline:
            holds.append("course_differs_from_reviewed_export" if course else "stored_course_missing")
        if fee_snapshot(current_fees) != fee_snapshot(row["tuitions"]):
            holds.append("tuition_rows_differ_from_reviewed_export")
        if any(fee["id"] in existing_sources | audited_fees for fee in current_fees) or cid in audited_courses:
            holds.append("existing_international_fee_evidence_requires_review")
        if duplicates:
            holds.append("potential_duplicate_september_course")
        if fee_source["status"] != "matched":
            holds.append("published_fee_requires_recheck")
        results.append({
            "course_id": cid,
            "stored_course": course,
            "stored_tuitions": current_fees,
            "course_source": row["course_url"],
            "ucas_source": row["ucas_url"],
            "reviewed_ucas_observation": row["observations"],
            "course_specific_application_opening": "unconfirmed",
            "scholarship_deduction": None,
            "deposit": None,
            "potential_duplicate_ids": duplicates,
            "holds": holds,
            "proposed": None if holds else {
                "start_month": "September", "start_year": 2027,
                "course_url": row["course_url"], "ucas_cao_code": row["ucas_code"],
                "study_mode": "full_time", "duration_years": 3,
                "residency": "INTL", "academic_year": plan["fee_year"],
                "tuition_basis": "entry_year_annual", "tuition_gbp": amount,
            },
        })
    return {
        "university_id": plan["university_id"],
        "checked_at": checked_at.isoformat(),
        "ucas_evidence_reviewed_on": plan["reviewed_on"],
        "ucas_evidence_mode": "dated_public_listing_review",
        "baseline_export_sha256": plan["export_sha256"],
        "database_course_rows_checked": len(courses),
        "assessed": len(results),
        "proposed_updates": sum(row["proposed"] is not None for row in results),
        "held": sum(bool(row["holds"]) for row in results),
        "application_open_confirmed_count": 0,
        "actionable_import_proposals": 0,
        "database_changes": False,
        "fee_source": fee_source,
        "records": results,
    }


class Command(BaseCommand):
    help = "Preview 28 Cardiff Met September 2027 undergraduate updates without writing to the database."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        try:
            plan = load_plan(root)
            connection.ensure_connection()
            report = build_report(plan, now)
            folder = root / "logs/cardiff-met" / now.strftime("september-ug28-preview-%Y%m%dT%H%M%S%fZ")
            folder.mkdir(parents=True)
            path = folder / "reconciliation.json"
            path.write_text(json.dumps(report, default=str, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except (OSError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(f'Cardiff Met September UG28: {report["assessed"]} reviewed; '
                          f'{report["proposed_updates"]} proposed updates; {report["held"]} held.')
        self.stdout.write("Course-specific application opening unconfirmed. No database writes.")
        self.stdout.write(f"Report {path}")
