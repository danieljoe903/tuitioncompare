"""Read-only preview of the proposed Brunel Primary PGCE X100 mapping."""
import json
import re
from pathlib import Path
from urllib.parse import urljoin

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import import_design_ma_connector, medicine_preparation as sources
from app.scraping.uk.brunel import owned_design_ma as design, remaining55
from app.scraping.uk.brunel.commands.import_brunel_guarded10 import previous_guard
from app.scraping.uk.brunel.commands.prepare_brunel_design_ma import check_source

COURSE_ID = "C_UK015_36"
TUITION_ID = 7287
COURSE_KEY = "captures/pgce-in-primary-education-5-11-years-with-recommendation-for-qts"
COURSE_URL = "https://www.brunel.ac.uk/study/courses/pgce-in-primary-education-5-11-years-with-recommendation-for-qts"
GOV_URL = "https://find-teacher-training-courses.service.gov.uk/course/B84/X100"
APPLY_URL = GOV_URL + "/confirm-apply"
TITLE = "PGCE in Primary Education (5-11 years) with recommendation for QTS"
FEE = "21010.00"
REQUIREMENTS = "2:2 degree or equivalent; GCSE English, mathematics and science at grade 4/C or equivalent; IELTS 7.0 overall with at least 6.0 in each component."


def matches_gov_listing(raw):
    text = sources.september41.projection(raw, "policy").casefold()
    heading, marker, after = text.partition("course summary")
    summary, end, requirements = after.partition("entry requirements")
    apply_links = {urljoin(GOV_URL, link) for link in sources.SourceMarkup(raw).links}
    return (
        marker == "course summary"
        and end == "entry requirements"
        and "brunel university london primary (x100)" in heading
        and re.search(r"£21,010\s+fee for non[ -]uk citizens\b", summary) is not None
        and re.search(r"course length\s+1 year\s*[-–—]\s*full[- ]time\b", summary) is not None
        and "age group 5 to 11" in summary
        and "qualification awarded qts with pgce" in summary
        and "provider brunel university london" in summary
        and "start date september 2027" in summary
        and re.search(r"\bielts\s*:\s*7(?:\.0)? overall\s*\(min 6(?:\.0)? in each sub-score\)", requirements) is not None
        and "visa sponsorship student visas can be sponsored" in requirements
        and "check student visa sponsorship is available" in requirements
        and APPLY_URL in apply_links
    )


def proposed_change(review, snapshot):
    row, = (item for item in review["records"] if item["course_id"] == COURSE_ID)
    require = remaining55.require
    require(row["current_source_key"] == COURSE_KEY and review["sources"][COURSE_KEY]["url"] == COURSE_URL,
            "The reviewed Brunel Primary PGCE source changed.")
    current = row["current_course"]
    require(current["title"] == TITLE and current["ucasPGCode"] == "X100",
            "The reviewed Primary PGCE title or code changed.")
    require(any(fee["academic_year"] == "2027/28" and fee["fee_type"] == "PG International"
                and fee["amount_gbp"] == FEE for fee in row["documentary_fee_observations"]),
            "The reviewed X100 international fee changed.")
    before, = (item for item in snapshot["courses"] if item["course_id"] == COURSE_ID)
    tuition, = (item for item in snapshot["tuitions"] if item["course_id"] == COURSE_ID and item["residency"] == "INTL")
    require(before["university_id"] == "UK015" and before["is_active"] and before["level"] == "PG"
            and before["title"] == "PGCE Primary Education (with QTS)"
            and (before["start_year"], before["start_month"], before["duration"]) == (2026, "September", "1 Year")
            and before["ucas_cao_code"] == "" and tuition["id"] == TUITION_ID,
            "The stored generic Primary PGCE or its international tuition row changed.")
    require(all((item["ucas_cao_code"] or "").strip().upper() not in {"X100", "B84/X100"}
                for item in snapshot["courses"] if item["course_id"] != COURSE_ID),
            "Another Brunel record already claims X100.")
    after = dict(
        before, title=TITLE, start_year=2027, ucas_cao_code="X100", course_url=COURSE_URL,
        overview="Primary teacher training for ages 5–11, with blended university teaching and required school placements.",
        entry_requirements=REQUIREMENTS,
    )
    return {
        "course_id": COURSE_ID,
        "before_course": before,
        "proposed_course": after,
        "course_changes": {key: {"before": value, "after": after[key]} for key, value in before.items() if value != after[key]},
        "before_international_tuition": tuition,
        "proposed_international_tuition": dict(tuition, tuition_fee=FEE, currency="GBP",
                                              scholarship="0.00", scholarship_source_id=None, tuition_deposit=None),
        "route": {
            "provider_code": "B84", "course_code": "X100", "application_url": APPLY_URL,
            "intake": "September 2027", "academic_year": "2027/28", "mode": "full_time",
            "duration_months": 12, "delivery": "blended", "school_placements_required": True,
            "international_application_deadline": "2027-07-02", "international_interview_deadline": "2027-07-09",
            "international_fee_basis": "one_year_course_tuition",
            "student_visa_sponsorship": "confirm_availability_with_brunel",
        },
        "confirmed_scholarship_gbp": None,
        "applicant_deposit_gbp": None,
        "approvals_for_future_import": ["stored_record_mapping", "course_title_and_details", "intake_year", "blended_delivery"],
    }


def preview(root, today, fetch=sources.fetch_source):
    require = remaining55.require
    require(import_design_ma_connector.connected(root), "Expected the installed Design MA receipt hooks.")
    before = stable_state()
    snapshot, state = design.read_state(root, today)
    require(state == "already_imported" and len(snapshot["sources"]) == 53, "Expected 53 verified Brunel fee receipts.")
    prior = previous_guard(root, today)
    review = remaining55.load(root)
    proposal = proposed_change(review, snapshot)
    date_scope = remaining55.dated(review, today)
    if date_scope["evidence_recheck_required"]:
        checks = {key: {"url": url, "status": "capture_outside_review_window", "attempts": 0}
                  for key, url in (("course", COURSE_URL), ("government_listing", GOV_URL))}
    else:
        pinned_file = root / remaining55.REL / review["sources"][COURSE_KEY]["file"]
        pinned = sources.september41.projection(pinned_file.read_bytes(), "course")
        require(all(text in pinned["visible_text"].casefold() for text in (
            "international applications: friday, 2 july 2027", "international applicants: friday, 9 july 2027",
            "blended learning",
        )), "The reviewed deadlines or delivery wording changed.")
        checks = {
            "course": check_source(COURSE_URL, lambda raw: sources.september41.projection(raw, "course") == pinned, fetch),
            "government_listing": check_source(GOV_URL, matches_gov_listing, fetch),
        }
    require(design.read_state(root, today) == (snapshot, state) and stable_state() == before,
            "Database changed during X100 preview.")
    matched = all(item["status"] == "matched" for item in checks.values())
    return {
        **prior,
        "status": "preview_passed_approval_required" if matched else "preview_blocked_source_recheck_required",
        "run_date": today.isoformat(),
        "course_capture_valid_through": date_scope["evidence_expires_on"],
        "source_checks": checks,
        "candidate_records": 1,
        "proposed_records": int(matched),
        "changed_records": 0,
        "retained_fee_scopes": 53,
        "pending_fee_reviews": 53,
        "documentary_proposal": proposal,
        "database_changes": False,
        "combined_register_changed": False,
    }


class Command(BaseCommand):
    help = "Preview the proposed Brunel Primary PGCE B84/X100 correction."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                result = preview(root, design.today_local())
        except (KeyError, OSError, TypeError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        folder = root / "logs/brunel" / ("x100-preview-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        folder.mkdir(parents=True)
        report = folder / "reconciliation.json"
        report.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(f"X100 {result['status']}. Proposed {result['proposed_records']}, changed 0.")
        for name, check in result["source_checks"].items():
            self.stdout.write(f"{name} {check['status']} (attempts {check['attempts']}).")
        self.stdout.write(f"Report {report}")
