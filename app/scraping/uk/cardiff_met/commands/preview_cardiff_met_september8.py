"""Read-only public-source and database preview for eight Cardiff Met MSc options."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timezone as utc
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.models import Course
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only
from ..january4_sources import fetch, one, require, visible

PLAN_PATH = Path("data/universities/uk/cardiff_met/september8-preview.json")
PLAN_SHA = "658e462e186897dc398462b1d24d78184fed8f092b865a97d9a020b4cbda1bfa"
APPLICATION_GUIDE = "https://www.cardiffmet.ac.uk/international-students/how-to-apply/"
APPLICATION_DEADLINES = "https://www.cardiffmet.ac.uk/international-students/important-dates/"
INTAKE_TAG = re.compile(
    r"\b(?:sept(?:ember)?|jan(?:uary)?|autumn)\b(?:\s+20\d{2})?(?:\s+(?:start|entry|intake))?"
    r"|\b(?:full[\s-]+time|msc|master\s+of\s+science)\b", re.I
)


def load_plan(root):
    raw = (root / PLAN_PATH).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == PLAN_SHA, "The reviewed September preview plan differs.")
    return json.loads(raw)


def title_key(title):
    title = re.sub(r"\bm\.?\s*sc\b", "msc", title, flags=re.I)
    title = INTAKE_TAG.sub(" ", title.replace("&", " and "))
    return tuple(re.findall(r"[a-z0-9]+", title.casefold()))


def same_course_page(value, official_url):
    if not value:
        return False
    parsed = urlsplit(value if "://" in value else "https://" + value)
    official = urlsplit(official_url)
    return (parsed.hostname in {"www.cardiffmet.ac.uk", "cardiffmet.ac.uk"}
            and parsed.path.rstrip("/").casefold() == official.path.rstrip("/").casefold())


def september_matches(courses, row):
    return [
        course["course_id"] for course in courses
        if re.search(r"\bsept(?:ember)?\b",
                     f'{course["start_month"]} {course["intake_months"]}', re.I)
        and (title_key(course["title"]) == title_key(row["title"])
             or same_course_page(course["course_url"], row["source_url"]))
    ]


def check_course(raw, row):
    page = raw.decode("utf-8")
    heading = visible(one(r"<h1\b[^>]*>(.*?)</h1>", page, "course heading").encode())
    expected_subject = row["title"].removeprefix("MSc ").replace(" & ", " and ")
    pattern = re.escape(expected_subject) + r" Master's Degree - MSc(?:/PgD/PgC)?"
    require(re.fullmatch(pattern, heading.replace(" & ", " and "), re.I),
            "The course heading or qualification differs.")
    details = visible(one(r'<ul\b[^>]*data-year="2027"[^>]*>(.*?)</ul>', page,
                          "2027 course details").encode())
    require("Location Llandaff Campus School" in details
            and "Starting September and January intakes available Duration" in details
            and re.search(r"\bDuration 1 year full time\.", details, re.I),
            "The advertised 2027 campus, intake or duration differs.")
    return {"page_title": heading, "entry_year": 2027, "details": details}


def check_fee(raw, amount):
    page = one(r'<section\b[^>]*id="international"[^>]*>(.*?)</section>',
               raw.decode("utf-8"), "international fee section")
    details = visible(page.encode())
    require("Full-Time Programmes" in details and "Academic Year 2027/2028" in details,
            "The international fee scope or academic year differs.")
    fee = one(r'<tr\b[^>]*>\s*<td>Postgraduate Masters \(including MRes &amp; DMan\)</td>'
              r'\s*<td>([^<]*)</td>\s*</tr>', page, "international masters fee row")
    require(visible(fee.encode()).replace(",", "") == str(amount), "The published master's fee differs.")
    return {"academic_year": "2027/28", "currency": "GBP", "amount": amount}


def check_source(url, validate, fetch_page):
    try:
        raw = fetch_page(url)
        evidence = validate(raw)
    except (OSError, ValueError) as exc:
        return {"url": url, "status": "recheck_required", "reason": str(exc)}
    return {"url": url, "status": "matched", "sha256": sha256(raw).hexdigest(), "evidence": evidence}


def build_report(plan, now, fetch_page=fetch):
    fields = tuple(plan["records"][0]["baseline"])
    with connection.execute_wrapper(read_only):
        courses = list(Course.objects.using(connection.alias).filter(university_id=plan["university_id"])
                       .order_by("course_id").values(*fields))
    by_id = {row["course_id"]: row for row in courses}

    with ThreadPoolExecutor(max_workers=9) as pool:
        fee_check = pool.submit(check_source, plan["fee_source"],
                                lambda raw: check_fee(raw, plan["fee_amount_gbp"]), fetch_page)
        course_checks = [
            pool.submit(check_source, row["source_url"], lambda raw, row=row: check_course(raw, row), fetch_page)
            for row in plan["records"]
        ]
        fee_source = fee_check.result()
        course_sources = [check.result() for check in course_checks]

    results = []
    for row, course_source in zip(plan["records"], course_sources, strict=True):
        baseline = row["baseline"]
        course_id = baseline["course_id"]
        current = by_id.get(course_id)
        matches = september_matches(courses, row)
        expected_matches = [course_id] if row["operation"] == "update" else []
        holds = []
        if current != baseline:
            holds.append("reviewed_course_fields_changed_or_reference_missing")
        if matches != expected_matches:
            holds.append("unexpected_september_match_review_required")
        if course_source["status"] != "matched":
            holds.append("course_source_recheck_required")
        if fee_source["status"] != "matched":
            holds.append("fee_source_recheck_required")
        proposed = None
        if not holds:
            proposed = {
                "operation": row["operation"], "title": row["title"], "qualification": "MSc",
                "official_course_url": row["source_url"],
                "start_year": 2027, "start_month": "September",
                "campus": "Llandaff Campus", "study_mode": "full_time",
                "duration_months": 12, "work_placement": False,
                "published_international_tuition": dict(fee_source["evidence"], fee_basis="one_year_course_fee"),
            }
            if row["operation"] == "update":
                proposed["course_id"] = course_id
        results.append({
            "course_title": row["title"], "planned_operation": row["operation"],
            "stored_reference": current, "reviewed_baseline": baseline,
            "september_match_ids": matches, "course_source": course_source,
            "proposed": proposed, "holds": holds,
            "application_status": "advertised_opening_unconfirmed" if course_source["status"] == "matched" else "recheck_required",
            "confirmed_scholarship_deduction": None, "confirmed_deposit_amount": None,
        })
    counts = Counter(r["planned_operation"] for r in results if r["proposed"] is not None)
    return {
        "university_id": plan["university_id"], "intake": "September 2027",
        "baseline_export_sha256": plan["inventory_sha256"],
        "checked_at": now.isoformat(), "reviewed_baseline_date": plan["reviewed_on"],
        "assessed": len(results), "database_course_rows_checked": len(courses),
        "proposed_updates": counts["update"], "proposed_additions": counts["add"],
        "held": sum(bool(r["holds"]) for r in results),
        "application_open_confirmed_count": 0, "actionable_import_proposals": 0,
        "database_changes": False, "comparison_changes": False, "combined_register_changed": False,
        "fee_source": fee_source, "international_application_guide": APPLICATION_GUIDE,
        "international_deadlines": APPLICATION_DEADLINES, "records": results,
    }


class Command(BaseCommand):
    help = "Preview eight September 2027 Cardiff Met options without writing to the database."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        try:
            plan = load_plan(root)
            connection.ensure_connection()
            report = build_report(plan, now)
            folder = root / "logs/cardiff-met" / now.strftime("september8-preview-%Y%m%dT%H%M%S%fZ")
            folder.mkdir(parents=True)
            path = folder / "reconciliation.json"
            path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except (OSError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(f'Cardiff Met September8: {report["assessed"]} reviewed; '
                          f'{report["proposed_updates"]} proposed updates; '
                          f'{report["proposed_additions"]} proposed additions; {report["held"]} held.')
        self.stdout.write("Application opening unconfirmed. No database writes.")
        self.stdout.write(f"Report {path}")
