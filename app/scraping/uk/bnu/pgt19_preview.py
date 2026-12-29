"""Build a read-only import preview from the dated BNU fee review."""
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from app.scraping.uk.bnu import matched88 as evidence

REVIEW_PATH = Path("data/universities/uk/bnu/pgt19/review.json")
REVIEW_SHA256 = "4334a5112120e48a80d6fb9ce19dd9c0dbd82086429d6937ab00f53b5d8ab4c7"
FEE_YEARS = {"April": "2026/27", "September": "2027/28"}


def load_review(root):
    body = (Path(root) / REVIEW_PATH).read_bytes()
    evidence.require(hashlib.sha256(body).hexdigest() == REVIEW_SHA256,
                     "The saved BNU fee review differs from the reviewed copy.")
    return json.loads(body)


def build_preview(review, snapshot, today):
    evidence.require(review["university_id"] == snapshot["university_id"] == "UK016",
                     "Expected Buckinghamshire New University (UK016).")
    valid_from = date.fromisoformat(review["assessment_date"])
    valid_until = date.fromisoformat(review["evidence_review_until"])
    expiry_check = not valid_from <= today <= valid_until
    courses = {row["course_id"]: row for row in snapshot["courses"]}
    international = defaultdict(list)
    for tuition in snapshot["tuitions"]:
        if tuition["residency"] == "INTL":
            international[tuition["course_id"]].append(tuition)

    records = []
    held = []
    by_route = defaultdict(list)
    intake_counts = Counter()
    for row in review["records"]:
        course_id = row["course_id"]
        current = courses[course_id]
        evidence.require(current == row["stored_course"] and current["is_active"],
                         f"{course_id}: stored course differs from the reviewed record.")
        options = []
        for option in row["options"]:
            month = option["month"]
            if month not in FEE_YEARS or option["gross_fee_amount"] is None:
                held.append({"course_id": course_id, "month": month, "year": option["year"],
                             "reason": ("no_visa_cutoff_confirmation_required" if month == "January"
                                        else "exact_year_tuition_unpublished")})
                continue
            evidence.require(option["year"] == 2027 and option["fee_year"] == FEE_YEARS[month],
                             f"{course_id}: intake and fee year differ.")
            evidence.require(len(international[course_id]) == 1,
                             f"{course_id}: expected one stored international tuition row.")

            duration = {"One Year": "1 Year", "Two Years": "2 Years"}[row["standard_duration"]]
            proposed = {
                "start_month": month, "start_year": option["year"], "intake_months": month,
                "course_url": row["course_url"], "duration": duration,
                "location": row["location"],
            }
            holds = []
            if course_id == "C_UK016_104":
                holds.append("BNU and UCAS duration conflict")
                del proposed["duration"]
            if course_id == "C_UK016_21":
                holds.append("Confirm the campus for this intake")
                del proposed["location"]
            if "(April Start)" in current["title"] and month != "April":
                proposed["title"] = row["reviewed_award"]
            candidate = {
                "intake": f"{month} {option['year']}",
                "course_field_changes": {
                    name: {"before": current[name], "after": value}
                    for name, value in proposed.items() if current[name] != value
                },
                "reviewed_course": {
                    "award": row["reviewed_award"], "duration": duration,
                    "study_mode": row["study_mode"], "delivery": row["delivery"],
                    "location": row["location"], "source_url": row["course_url"],
                },
                "proposed_tuition": {
                    "residency": "INTL", "annual_gross_amount": option["gross_fee_amount"],
                    "currency": option["currency"], "fee_year": option["fee_year"],
                    "basis": option["fee_basis"], "confirmed_scholarship": None,
                    "net_tuition": None, "deposit_amount": None, "deposit_deadline": None,
                },
                "scholarship_review": option["scholarship"],
                "deposit_policy": option["deposit"],
                "application_scope": option["application_scope"],
                "application_evidence": option["application_route_evidence"],
                "deadline_status": option["deadline_assessment"],
                "course_scope_holds": holds,
                "source_recheck_required": expiry_check,
                "selected_for_import": False,
            }
            by_route[(row["course_url"], month, option["year"])].append((course_id, candidate))
            options.append(candidate)
            intake_counts[month] += 1
        if options:
            records.append({
                "course_id": course_id,
                "stored_course": current,
                "stored_international_tuition": international[course_id][0],
                "options": options,
                "selected_intake": None,
                "review_notes": row["outstanding_course_scope_reasons"],
            })

    for group in by_route.values():
        for course_id, option in group:
            option["other_records_for_same_course_and_intake"] = sorted(
                other for other, _ in group if other != course_id
            )
    evidence.require(len(records) == 19 and intake_counts == {"April": 15, "September": 14},
                     "The preview differs from the 19 reviewed records and 29 fee options.")
    return {
        "university_id": "UK016", "mode": "read_only_import_preview",
        "run_date": today.isoformat(), "evidence_checked_on": review["assessment_date"],
        "evidence_review_until": review["evidence_review_until"],
        "source_recheck_required": expiry_check, "live_sources_checked": False,
        "records_previewed": len(records), "fee_options_previewed": sum(intake_counts.values()),
        "options_by_intake": dict(intake_counts), "selected_intakes": 0,
        "january_options_held": sum(row["month"] == "January" for row in held),
        "missing_fee_year_options_held": sum(row["month"] != "January" for row in held),
        "application_eligibility_note": review["application_eligibility_note"],
        "saved_scholarship_page_questions": review["saved_scholarship_page_questions"],
        "saved_future_display_messages": review["saved_future_display_messages"],
        "records": records, "held_options": held,
        "database_changes": False,
    }
