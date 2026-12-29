"""Reconcile a proposed September Design MA correction against the owned52 state."""
import json
from pathlib import Path
from time import sleep
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import import_medicine_connector, medicine_preparation as sources
from app.scraping.uk.brunel import owned10, owned41, owned_medicine as medicine, remaining55
from app.scraping.uk.brunel.commands.import_brunel_guarded10 import previous_guard

DESIGN_ID = "C_UK015_72"
APPLICATION_CODE = "DESSTINNOFTD"
RETRY_DELAYS = (0, 1, 2)
RETRY_HTTP_STATUSES = {408, 500, 502, 503, 504}
PORTAL_HEADING = "ma design strategy and innovation (full-time): online application form"


def proposed_change(review, snapshot, owned_plans):
    record, = (row for row in review["records"] if row["course_id"] == DESIGN_ID)
    option = record["alternative_september_option"]
    require = remaining55.require
    require(
        (option["qualification"], option["start_month"], option["start_year"], option["academic_year"],
         option["mode"], option["duration"], option["work_placement"], option["gross_annual_tuition_gbp"],
         option["study_year"]) == (
            "Design Strategy and Innovation MA", "September", 2027, "2027/28",
            "full-time", "1 year", False, "25535.00", 1,
        ),
        "Expected the exact standard one-year September Design MA and entry-year tuition.",
    )
    url = urlparse(option["application_url"])
    require(
        url.scheme == "https" and url.netloc == "evision.brunel.ac.uk" and not url.fragment
        and url.path == "/urd/sits.urd/run/siw_ipp_lgn.login"
        and parse_qs(url.query, keep_blank_values=True) == {
            "process": ["siw_ipp_app"], "code1": [APPLICATION_CODE], "code2": ["0001"],
        },
        "September Design application route changed.",
    )
    owned_links = [row["exact_application_link"]["url"] for plan in owned_plans for row in plan["records"]]
    require(
        all(APPLICATION_CODE not in parse_qs(urlparse(link).query).get("code1", []) for link in owned_links),
        "The Design application code is already owned by a verified course.",
    )
    before, = (row for row in snapshot["courses"] if row["course_id"] == DESIGN_ID)
    tuition, = (row for row in snapshot["tuitions"] if row["course_id"] == DESIGN_ID and row["residency"] == "INTL")
    require(before["is_active"] and before["level"] == "PG" and before["start_month"] == "January",
            "Expected the active January postgraduate Design MA record.")
    course_source = review["sources"][option["source_key"]]["url"]
    after = dict(before, title=option["qualification"], start_month="September", start_year=2027,
                 intake_months="September", course_url=course_source)
    return {
        "course_id": DESIGN_ID,
        "course_changes": {key: {"before": value, "after": after[key]} for key, value in before.items() if value != after[key]},
        "before_course": before,
        "before_international_tuition": tuition,
        "proposed_course": after,
        "option": option,
        "course_source_url": course_source,
        "fee_scope": "annual_first_study_year",
        "currency": "GBP",
        "separate_intake_and_title_approval_required": True,
        "funding_status": "applicant_specific_confirmation_required",
        "confirmed_award_gbp": None,
        "applicant_deposit_amount_gbp": None,
        "applicant_deposit_deadline": None,
    }


def check_source(url, matches, fetch):
    for attempt, delay in enumerate(RETRY_DELAYS, start=1):
        if delay:
            sleep(delay)
        result = {"url": url, "attempts": attempt}
        try:
            response = fetch(url)
        except (ConnectionError, TimeoutError):
            failure = dict(result, status="access_failed", reason="Network failure or timeout.")
            continue
        if response.url != url or response.status_code != 200:
            failure = dict(result, status="access_failed", http_status=response.status_code,
                           reason="Exact URL and HTTP 200 required.")
            if response.url == url and response.status_code in RETRY_HTTP_STATUSES:
                continue
            return failure
        try:
            matched = matches(response.content)
        except (KeyError, ValueError, TypeError):
            matched = False
        return dict(result, status="matched" if matched else "projection_changed")
    return failure


def source_checks(root, review, proposal, today, fetch):
    course_url = proposal["course_source_url"]
    portal_url = proposal["option"]["application_url"]
    if remaining55.dated(review, today)["evidence_recheck_required"]:
        return {key: {"url": url, "status": "capture_outside_review_window"}
                for key, url in (("course", course_url), ("portal", portal_url))}
    option = proposal["option"]
    file = review["sources"][option["source_key"]]["file"]
    pinned = (root / remaining55.REL / file).read_bytes()
    projection = sources.september41.projection(pinned, "course")
    remaining55.require(portal_url in sources.SourceMarkup(pinned).links, "Exact September portal link missing in capture.")

    def course_matches(raw):
        return (sources.september41.projection(raw, "course") == projection
                and portal_url in sources.SourceMarkup(raw).links)

    def portal_matches(raw):
        headings = [text.casefold().replace("&", "and") for text in sources.SourceMarkup(raw).headings]
        course_headings = [text for text in headings if text.endswith(": online application form")]
        return course_headings == [PORTAL_HEADING]

    return {"course": check_source(course_url, course_matches, fetch),
            "portal": check_source(portal_url, portal_matches, fetch)}


def prepare(root, today, fetch=sources.fetch_source):
    review = remaining55.load(root)
    remaining55.require(import_medicine_connector.connected(root), "Expected the installed Medicine receipt hooks.")
    before = stable_state()
    snapshot, state = medicine.read_state(root, today)
    remaining55.require(state == "already_imported" and len(snapshot["sources"]) == 52,
                        "Expected 52 owned Brunel receipts including Medicine.")
    prior = previous_guard(root, today)
    proposal = proposed_change(review, snapshot, (owned41.load_plan(root), owned10.load_plan(root)))
    checks = source_checks(root, review, proposal, today, fetch)
    remaining55.require(medicine.read_state(root, today) == (snapshot, state) and stable_state() == before,
                        "Database changed during preparation.")
    live_checks_matched = all(check["status"] == "matched" for check in checks.values())
    held = [{"course_id": row["course_id"], "classification": row["classification"], "reason": row["reason"]}
            for row in review["records"] if row["course_id"] != medicine.COURSE_ID]
    remaining55.require(len(held) == 54, "Expected the exact 54 outstanding courses.")
    return {
        **prior,
        "status": "guarded_preparation_complete_import_pending" if live_checks_matched else "documentary_proposal_source_recheck_required",
        "assessment_date": review["assessment_date"],
        "run_date": today.isoformat(),
        "capture_valid_through": remaining55.dated(review, today)["evidence_expires_on"],
        "retained_fee_scopes": 52,
        "outstanding_fee_reviews": 54,
        "documentary_proposal": proposal,
        "source_checks": checks,
        "portal_confirms_applicant_capacity": False,
        "outstanding_cases": held,
        "actionable_import_proposals": 0,
        "database_changes": False,
        "combined_register_changed": False,
    }


class Command(BaseCommand):
    help = "Prepare a read-only September 2027 Design MA proposal and reconcile the prior 52 Brunel receipts."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                result = prepare(root, medicine.today_local())
        except (KeyError, OSError, TypeError, ValueError) as exc:
            raise CommandError(str(exc)) from exc

        folder = root / "logs/brunel" / ("design-ma-preparation-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        folder.mkdir(parents=True)
        report = folder / "reconciliation.json"
        report.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(f"Design MA {result['status']}. 52 retained fee receipts, 54 held.")
        self.stdout.write(f"Course {result['source_checks']['course']['status']}; portal {result['source_checks']['portal']['status']}.")
        self.stdout.write(f"Report {report}")
