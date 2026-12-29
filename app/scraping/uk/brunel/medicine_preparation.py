"""Read-only Medicine MBBS proposal derived from the pinned remaining55 review."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
import json
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from app.scraping.uk.brunel import owned41, remaining55, september41

COURSE_ID = "C_UK015_76"
COURSE_SOURCE = "captures/medicine-mbbs"
PORTAL_SOURCE = "extra/medicine-direct"
FEE_SOURCES = (COURSE_SOURCE, PORTAL_SOURCE)
DEPOSIT_SOURCES = ("policies/deposits", "policies/payments")
FUNDING_SOURCES = ("policies/graduate-discount", "policies/eu-ug-2027", "policies/beaconhouse")
SOURCE_KEYS = FEE_SOURCES + DEPOSIT_SOURCES + FUNDING_SOURCES


def load_plan(root):
    review = remaining55.load(root)
    record = next(row for row in review["records"] if row["course_id"] == COURSE_ID)
    lead = record["review_lead"]
    base = owned41.baseline(root)
    course = next(row for row in base["courses"] if row["course_id"] == COURSE_ID)
    tuition = owned41.initial_tuition(base, COURSE_ID)
    sources = {key: review["sources"][key] for key in SOURCE_KEYS}
    proposed_course = dict(
        course,
        start_year=lead["start_year"],
        course_url=sources[COURSE_SOURCE]["url"],
        ucas_cao_code=record["current_course"]["ucasPGCode"],
        overview="Five-year, full-time medical degree with clinical training for Home and international applicants.",
        entry_requirements=(
            "School-leaver A-level route: AAA including Chemistry or Biology and a second science. "
            "Brunel lists IELTS 7.0 overall with at least 7.0 in each area. "
            "International applicants do not require UCAT or GAMSAT. "
            "See Brunel's Medicine MBBS page for qualification, English language and Home admissions requirements."
        ),
    )
    proposed_tuition = dict(tuition, tuition_fee=lead["gross_annual_tuition_gbp"], tuition_deposit=None)
    return {
        "university_id": "UK015",
        "assessment_date": review["assessment_date"],
        "expires_on": remaining55.dated(review, date.fromisoformat(review["assessment_date"]))["evidence_expires_on"],
        "remaining55_review_sha256": remaining55.REVIEW_SHA,
        "sources": sources,
        "route": dict(lead, residency="INTL", currency="GBP", study_mode="full_time", delivery="on_campus"),
        "before": {"course": course, "tuition": tuition},
        "proposed": {"course": proposed_course, "tuition": proposed_tuition},
        "changed_course_fields": {
            key: {"before": value, "after": proposed_course[key]}
            for key, value in course.items() if value != proposed_course[key]
        },
        "clinical_training": "Clinical training forms part of the five-year MBBS.",
        "admissions": {
            "international": {"routes": ["Brunel direct", "UCAS"], "published_deadline": lead["international_apply_by"],
                              "earlier_closure_possible": True, "capacity_confirmed": False},
            "home": {"routes": ["UCAS"], "published_deadline": lead["home_apply_by"]},
        },
        "deposit_policy": {
            "published_mbbs_amount_gbp": "10000.00",
            "stage": "Before unconditional offer",
            "deadline_basis": "Brunel sends a deadline following an offer.",
            "credited_towards_tuition": True,
            "applicant_quote_gbp": None,
            "applicant_deadline": None,
            "applicant_balance_gbp": None,
        },
        "funding_review": {
            "eu_ug_bursary": "MBBS excluded by the scheme.",
            "beaconhouse_discount": "MBBS excluded by the scheme.",
            "graduate_discount": "International MBBS eligibility requires written confirmation. The course reference is in the Home funding section and the discount introduction describes postgraduate courses.",
            "nhs_funding": "Course-page funding information is scoped to Home graduates.",
            "confirmed_applicant_award_gbp": None,
            "net_tuition_after_award_gbp": None,
            "scholarship_page_questions": [
                "Has Brunel confirmed an award in writing for this international MBBS offer and fee year?",
                "Does the offer specify the eligible tuition period, award amount and any stacking restrictions?",
            ],
        },
        "required_approval": ["September 2026 to September 2027 intake correction", "Course details shown in the preview"],
        "import_authorized": False,
        "actionable_import_proposals": 0,
    }


class SourceMarkup(HTMLParser):
    """Extract public link targets and portal headings without collecting form data."""

    def __init__(self, raw):
        super().__init__()
        self.links = set()
        self.headings = []
        self.heading = None
        self.feed(raw.decode("utf-8-sig"))

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a" and attributes.get("href"):
            self.links.add(attributes["href"])
        if tag == "h2" and "sv-panel-title" in attributes.get("class", "").split():
            self.heading = []

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag == "h2" and self.heading is not None:
            self.headings.append(" ".join(" ".join(self.heading).split()))
            self.heading = None


def match_projection(root, plan, key, body):
    source = plan["sources"][key]
    pinned = (Path(root) / remaining55.REL / source["file"]).read_bytes()
    if key == PORTAL_SOURCE:
        label = json.loads(pinned)["course_label"]
        return SourceMarkup(body).headings.count(label) == 1
    kind = "course" if key == COURSE_SOURCE else "policy"
    if september41.projection(body, kind) != september41.projection(pinned, kind):
        return False
    return key != COURSE_SOURCE or plan["route"]["application_url"] in SourceMarkup(body).links


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_source(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with build_opener(NoRedirect).open(request, timeout=15) as response:
            return SimpleNamespace(url=response.url, status_code=response.status, content=response.read())
    except HTTPError as exc:
        with exc:
            return SimpleNamespace(url=exc.url, status_code=exc.code, content=b"")
    except (URLError, TimeoutError, ConnectionError) as exc:
        raise ConnectionError("Official source could not be reached.") from exc


def revalidate(root, plan, today, use_reviewed=False, fetch=fetch_source):
    valid_date = date.fromisoformat(plan["assessment_date"]) <= today <= date.fromisoformat(plan["expires_on"])

    def check(key):
        source = plan["sources"][key]
        result = {
            "url": source["url"],
            "captured_at": source["captured_at"],
            "status": "blocked",
        }
        if not valid_date:
            return key, dict(result, reason="Evidence date is outside the review window.")
        try:
            response = fetch(source["url"])
        except (TimeoutError, ConnectionError):
            if use_reviewed:
                result["status"] = "reviewed_capture_after_network_failure"
            return key, dict(result, reason="Official source network failure.")
        if response.url != source["url"]:
            return key, dict(result, reason="Source URL changed.")
        if response.status_code != 200:
            if use_reviewed and response.status_code in (403, 429):
                result["status"] = f"reviewed_capture_after_http_{response.status_code}"
            return key, dict(result, reason=f"HTTP {response.status_code}.")
        try:
            matched = match_projection(root, plan, key, response.content)
        except (KeyError, TypeError, ValueError):
            matched = False
        if not matched:
            return key, dict(result, reason="Official projection differs from the reviewed evidence.")
        return key, dict(result, status="live_projection_matched")

    with ThreadPoolExecutor(max_workers=6) as executor:
        return dict(executor.map(check, SOURCE_KEYS))


def report(plan, checks, today):
    blockers = [key for key in SOURCE_KEYS if checks[key]["status"] == "blocked"]
    return dict(
        plan,
        assessed=1,
        run_date=today.isoformat(),
        retained_brunel_fee_receipts=51,
        pending_brunel_fee_reviews=55,
        supported_fee_preparation_count=int(not any(key in blockers for key in FEE_SOURCES)),
        fee_source_blockers=[key for key in FEE_SOURCES if key in blockers],
        deposit_source_blockers=[key for key in DEPOSIT_SOURCES if key in blockers],
        funding_source_blockers=[key for key in FUNDING_SOURCES if key in blockers],
        source_checks=checks,
        source_status_counts=dict(Counter(check["status"] for check in checks.values())),
        evidence_recheck_required=bool(blockers),
        status="preparation_requires_source_recheck" if blockers else "guarded_preparation_complete_import_pending",
        database_changes=False,
        api_changes=False,
        combined_register_changed=False,
    )
