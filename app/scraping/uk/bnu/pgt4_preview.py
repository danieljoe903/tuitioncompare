"""Pinned evidence and proposed values for four reviewed BNU postgraduate routes."""
import hashlib
import json
from datetime import date
from decimal import Decimal

from app.scraping.uk.bnu import matched88 as evidence

REVIEW_FILE = "data/universities/uk/bnu/pgt4/review.json"
REVIEW_SHA256 = "6bd838f897f9b88bf227c5c28a6c20b063eda96ed1f2583ebd6887d852ef0501"
APRIL_RECORDS = {
    "C_UK016_19": ("C_UK016_199", 79913),
    "C_UK016_20": ("C_UK016_198", 79890),
}
DATA_SCIENCE = "C_UK016_23"
AVIATION = "C_UK016_104"


def load_review(root, today=None):
    raw = (root / REVIEW_FILE).read_bytes()
    evidence.require(hashlib.sha256(raw).hexdigest() == REVIEW_SHA256,
                     "The four-course BNU evidence projection has changed.")
    review = json.loads(raw)
    if today is not None:
        evidence.require(date.fromisoformat(review["reviewed_on"]) <= today
                         <= date.fromisoformat(review["review_until"]),
                         "The four-course BNU review needs fresh evidence before preview.")
    return review


def compare_projection(record, intake_change_required, display_messages):
    gross = Decimal(record["fee"]["amount"])
    full_time = record["study_mode"] == "full_time"
    vc_applies = full_time and record["fee"]["fee_year"] == "2026/27" and gross >= 15000
    alternatives = []
    if vc_applies:
        alternatives.append({"name": "Vice-Chancellor postgraduate scholarship",
                             "net_tuition": float(gross - 3000), "deduction": 3000.0,
                             "status": "conditional"})
    if record["location"] == "High Wycombe":
        alternatives.append({"name": "BNU alumni discount", "net_tuition": float(gross * Decimal("0.75")),
                             "deduction": float(gross * Decimal("0.25")), "status": "conditional"})
    return {
        "currency": "GBP", "academic_year": record["fee"]["fee_year"],
        "fee_basis": "tuition_year_1", "comparison_period": "annual",
        "fee_label": "International annual tuition (entry year)",
        "fee_study_year": 1, "tuition_fee": float(gross), "net_tuition": float(gross),
        "published_total": None, "scholarship": 0.0, "tuition_deposit": None,
        "study_mode": record["study_mode"], "delivery": record["delivery"],
        "duration_months": record["duration_months"], "campus": record["location"],
        "intake_year": record["start_year"], "intake_month": record["start_month"],
        "intake_change_approval_required": intake_change_required,
        "eligibility_questions": {"scholarship": [], "deposit": []},
        "scholarship_calculation": {
            "gross": float(gross), "net": float(gross), "discount": 0.0,
            "eligibility_location": "scholarship_page", "conditional_options": alternatives,
            "alternatives_must_not_stack": True, "note": display_messages["scholarship"],
        },
        "deposit_calculation": {
            "amount": None, "deadline": None, "available": False, "note": display_messages["deposit"],
        },
    }


def build_rows(review, snapshot, prior_items):
    courses = {row["course_id"]: row for row in snapshot["courses"]}
    prior_by_id = {row["course_id"]: row["after"] for row in prior_items}
    rows = []
    for record in review["records"]:
        cid = record["course_id"]
        course = courses[cid]
        tuition, = [row for row in snapshot["tuitions"]
                    if row["course_id"] == cid and row["residency"] == "INTL"]
        evidence.require(course["is_active"] and tuition["id"] == record["expected_intl_id"],
                         f"{cid}: the active course or international tuition identity differs.")
        changes_month = course["start_month"] != record["start_month"]
        evidence.require(changes_month == (cid == DATA_SCIENCE),
                         f"{cid}: the proposed intake month differs from the reviewed scope.")
        if cid in APRIL_RECORDS:
            april_id, expected_portal_id = APRIL_RECORDS[cid]
            imported = prior_by_id[april_id]
            april = imported["source"]["raw_fees"]["portal_binding"]
            evidence.require(april["portal_course_id"] == expected_portal_id
                             and april["portal_course_id"] != record["portal"]["id"]
                             and april["code"] == record["portal"]["code"]
                             and (april["month"], april["year"]) == ("April", 2027)
                             and imported["course"]["is_active"],
                             f"{cid}: the imported April binding differs.")
            prior_april = {"course_id": april_id, "portal_id": expected_portal_id}
        else:
            prior_april = None
        course_fields = {key: course[key] for key in (
            "title", "start_month", "start_year", "course_url", "intake_months", "duration", "location"
        )}
        evidence.require(course["intake_months"] == course["start_month"],
                         f"{cid}: stored intake metadata differs.")
        proposed = dict(course_fields, start_month=record["start_month"],
                        intake_months=record["start_month"], start_year=record["start_year"],
                        course_url=record["source"]["url"])
        rows.append({
            "course_id": cid, "evidence": record, "current_course": course_fields,
            "proposed_course": proposed, "current_international_tuition": tuition,
            "proposed_international_tuition": {
                "id": tuition["id"], "tuition_fee": record["fee"]["amount"], "currency": "GBP",
                "scholarship": "0.00", "tuition_deposit": None, "scholarship_source_id": None,
            },
            "status": "requires_intake_month_approval" if changes_month else "ready_for_guarded_preparation",
            "import_authorised": False, "distinct_imported_april_option": prior_april,
            "proposed_comparison": compare_projection(record, changes_month, review["display_messages"]),
        })
    return rows
