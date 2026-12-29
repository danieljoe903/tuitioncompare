"""Read-only September previews for the two Brunel pre-registration MSc routes."""
import json
from pathlib import Path
from urllib.parse import urlencode

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import import_x100_connector, medicine_preparation as sources
from app.scraping.uk.brunel import owned_x100 as x100, remaining55
from app.scraping.uk.brunel.commands.import_brunel_guarded10 import previous_guard
from app.scraping.uk.brunel.commands.prepare_brunel_design_ma import check_source

ROUTES = {
    "C_UK015_46": ("Occupational Therapy", "OCTHPRRE2FTD", 7307),
    "C_UK015_47": ("Physiotherapy", "PHYSIOPREG2FTD", 7309),
}
E_VISION = "https://evision.brunel.ac.uk/urd/sits.urd/run/siw_ipp_lgn.login"
FEE = "25535.00"


def proposal_for(course_id, review, snapshot):
    subject, application_code, tuition_id = ROUTES[course_id]
    title = f"{subject} (Pre-registration) MSc"
    row, = (item for item in review["records"] if item["course_id"] == course_id)
    option = row["alternative_september_option"]
    key = "captures/" + subject.lower().replace(" ", "-") + "-pre-registration-msc"
    course_url = "https://www.brunel.ac.uk/study/courses/" + key.removeprefix("captures/")
    portal_url = E_VISION + "?" + urlencode({"process": "siw_ipp_app", "code1": application_code, "code2": "0001"})
    require = remaining55.require
    require(option == {
        "course_id": course_id, "qualification": title, "start_month": "September", "start_year": 2027,
        "academic_year": "2027/28", "duration": "2 years", "mode": "full-time", "work_placement": False,
        "application_url": portal_url, "application_title": "Apply full-time - 2 years (Sept)",
        "gross_annual_tuition_gbp": FEE, "study_year": 1, "source_key": key,
        "requires_explicit_month_change_approval": True, "import_approved": False,
    } and row["current_source_key"] == key and review["sources"][key]["url"] == course_url,
        f"{course_id} reviewed September route or fee changed.")
    before, = (item for item in snapshot["courses"] if item["course_id"] == course_id)
    tuition, = (item for item in snapshot["tuitions"] if item["course_id"] == course_id and item["residency"] == "INTL")
    require(before["university_id"] == "UK015" and before["is_active"] and before["level"] == "PG"
            and before["title"] == f"MSc {subject} (Pre-registration)"
            and (before["start_year"], before["start_month"], before["duration"]) == (2026, "January", "2 Years")
            and not before["work_placement"] and tuition["id"] == tuition_id,
            f"{course_id} stored January route or international tuition row changed.")
    after = dict(before, title=title, start_year=2027, start_month="September",
                 intake_months="September", course_url=course_url)
    return {
        "course_id": course_id,
        "before_course": before,
        "proposed_course": after,
        "course_changes": {key: {"before": value, "after": after[key]} for key, value in before.items() if value != after[key]},
        "before_international_tuition": tuition,
        "proposed_international_tuition": dict(tuition, tuition_fee=FEE, currency="GBP",
                                              scholarship="0.00", scholarship_source_id=None, tuition_deposit=None),
        "route": {
            **option,
            "duration_months": 24,
            "clinical_placements_required": True,
            "fee_basis": "annual_entry_year_tuition",
            "public_portal_confirms_intake_year": False,
            "individual_application_availability_confirmed": False,
        },
        "confirmed_scholarship_gbp": None,
        "applicant_deposit_gbp": None,
        "approvals_for_future_import": ["intake_year_and_month", "course_title_and_details"],
    }


def checks_for(root, review, proposal, expired, fetch):
    option = proposal["route"]
    course_url = proposal["proposed_course"]["course_url"]
    portal_url = option["application_url"]
    if expired:
        return {key: {"url": url, "status": "capture_outside_review_window", "attempts": 0}
                for key, url in (("course", course_url), ("portal", portal_url))}

    file = root / remaining55.REL / review["sources"][option["source_key"]]["file"]
    pinned_raw = file.read_bytes()
    pinned = sources.september41.projection(pinned_raw, "course")
    remaining55.require(portal_url in sources.SourceMarkup(pinned_raw).links,
                        "The exact application link is missing from the reviewed course capture.")
    subject = ROUTES[proposal["course_id"]][0]
    expected = f"MSc {subject} (Pre-Registration) (Full-Time): Online Application Form".casefold()

    def course_matches(raw):
        return (sources.september41.projection(raw, "course") == pinned
                and portal_url in sources.SourceMarkup(raw).links)

    def portal_matches(raw):
        headings = [heading.casefold() for heading in sources.SourceMarkup(raw).headings
                    if heading.casefold().endswith(": online application form")]
        return headings == [expected]

    return {
        "course": check_source(course_url, course_matches, fetch),
        "portal": check_source(portal_url, portal_matches, fetch),
    }


def preview(root, today, fetch=sources.fetch_source):
    require = remaining55.require
    require(import_x100_connector.connected(root), "Expected the installed X100 receipt hooks.")
    before = stable_state()
    snapshot, state = x100.read_state(root, today)
    require(state == "already_imported" and len(snapshot["sources"]) == 54, "Expected 54 verified Brunel fee receipts.")
    prior = previous_guard(root, today)
    review = remaining55.load(root)
    date_scope = remaining55.dated(review, today)
    items = []
    for course_id in ROUTES:
        proposal = proposal_for(course_id, review, snapshot)
        checks = checks_for(root, review, proposal, date_scope["evidence_recheck_required"], fetch)
        passed = all(check["status"] == "matched" for check in checks.values())
        items.append({
            "course_id": course_id,
            "status": "preview_passed_approval_required" if passed else "preview_blocked_source_recheck_required",
            "eligible_for_approval": passed,
            "source_checks": checks,
            "documentary_proposal": proposal,
        })
    require(x100.read_state(root, today) == (snapshot, state) and stable_state() == before,
            "Database changed during clinical MSc preview.")
    count = sum(item["eligible_for_approval"] for item in items)
    return {
        **prior,
        "run_date": today.isoformat(),
        "course_capture_valid_through": date_scope["evidence_expires_on"],
        "candidate_records": len(items),
        "proposed_records": count,
        "blocked_records": len(items) - count,
        "changed_records": 0,
        "retained_fee_scopes": 54,
        "pending_fee_reviews": 52,
        "items": items,
        "database_changes": False,
        "combined_register_changed": False,
    }


class Command(BaseCommand):
    help = "Preview the Brunel Occupational Therapy and Physiotherapy MSc September 2027 corrections."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                result = preview(root, x100.today_local())
        except (KeyError, OSError, TypeError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        folder = root / "logs/brunel" / ("clinical-msc-preview-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        folder.mkdir(parents=True)
        report = folder / "reconciliation.json"
        report.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(f"Clinical MSc preview. Proposed {result['proposed_records']}, blocked {result['blocked_records']}, changed 0.")
        for item in result["items"]:
            checks = ", ".join(f"{key} {value['status']} ({value['attempts']} attempts)"
                               for key, value in item["source_checks"].items())
            self.stdout.write(f"{item['course_id']} {item['status']}. {checks}.")
        self.stdout.write(f"Report {report}")
