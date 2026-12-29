"""Prepare the BNU records whose reviewed tuition matches their stored intake month."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu.pgt19_preview import REVIEW_SHA256, build_preview

PORTAL_PATH = Path("data/universities/uk/bnu/pgt14/portal_bindings.json")
PORTAL_SHA256 = "07d113d7e5332770cbde465a0a2570ddf45a0f752907740b8f765a420fe59e46"


def load_portal_bindings(root):
    body = (Path(root) / PORTAL_PATH).read_bytes()
    evidence.require(hashlib.sha256(body).hexdigest() == PORTAL_SHA256,
                     "The saved BNU portal bindings differ from the reviewed copy.")
    return json.loads(body)


def prepare(review, snapshot, bindings, today):
    preview = build_preview(review, snapshot, today)
    reviewed = {record["course_id"]: record for record in review["records"]}
    candidates = []
    by_portal_option = defaultdict(list)
    excluded = []
    for record in preview["records"]:
        course_id = record["course_id"]
        current = record["stored_course"]
        options = [option for option in record["options"]
                   if option["intake"] == f"{current['start_month']} 2027"]
        if not options or options[0]["course_scope_holds"]:
            excluded.append({
                "course_id": course_id,
                "reason": options[0]["course_scope_holds"] if options else
                    ["The supported fee requires an intake month change."],
            })
            continue
        evidence.require(len(options) == 1, f"{course_id}: ambiguous same-month option.")
        option = options[0]
        portal = bindings[course_id]
        tuition = option["proposed_tuition"]
        course = option["reviewed_course"]
        evidence.require(
            portal["course_url"] == course["source_url"]
            and f"{portal['month']} {portal['year']}" == option["intake"]
            and tuition["fee_year"].startswith(str(portal["portal_academic_year"]))
            and portal["financial_quote_authority"] is False,
            f"{course_id}: portal and tuition evidence differ.",
        )
        evidence.require(current["start_year"] == 2026 and current["work_placement"] is False
                         and set(option["course_field_changes"]) <= {"start_year", "course_url"},
                         f"{course_id}: unexpected change outside intake year and source URL.")
        legacy_tuition = record["stored_international_tuition"]
        candidate = {
            "course_id": course_id,
            "stored_course": current,
            "stored_international_tuition": legacy_tuition,
            "course_field_changes": option["course_field_changes"],
            "proposed_international_tuition": {
                **legacy_tuition,
                "tuition_fee": tuition["annual_gross_amount"],
                "currency": tuition["currency"],
                "scholarship": "0.00",
                "scholarship_source_id": None,
                "tuition_deposit": None,
            },
            "annual_fee_evidence": {
                "academic_year": tuition["fee_year"], "annual_gross_amount": tuition["annual_gross_amount"],
                "basis": tuition["basis"], "source_url": course["source_url"],
                "source_sha256": reviewed[course_id]["source_sha256"],
                "reviewed_on": review["assessment_date"],
                "review_until": review["evidence_review_until"],
            },
            "intake": option["intake"], "reviewed_course": course,
            "portal_binding": portal, "application_scope": option["application_scope"],
            "deadline_status": option["deadline_status"],
            "scholarship_review": option["scholarship_review"],
            "deposit_policy": option["deposit_policy"],
            "source_recheck_required": preview["source_recheck_required"],
            "approved_for_import": False,
        }
        by_portal_option[(portal["portal_course_id"], portal["month"], portal["year"])].append(candidate)
        candidates.append(candidate)

    evidence.require(len(candidates) == 14 and len({row["course_id"] for row in candidates}) == 14
                     and set(bindings) == {row["course_id"] for row in candidates},
                     "Expected the exact 14 same-month BNU records.")
    overlaps = []
    for (portal_id, month, year), group in by_portal_option.items():
        ids = sorted(row["course_id"] for row in group)
        if len(group) > 1:
            overlaps.append({"portal_course_id": portal_id, "intake": f"{month} {year}", "course_ids": ids})
        for row in group:
            row["status"] = "shared_portal_option" if len(group) > 1 else (
                "source_recheck_required" if preview["source_recheck_required"] else "prepared_for_review"
            )
    evidence.require([row["course_ids"] for row in overlaps] == [["C_UK016_195", "C_UK016_66"]],
                     "The expected International Supply Chain Management overlap differs.")
    counts = Counter(row["status"] for row in candidates)
    return {
        "university_id": "UK016", "mode": "read_only_import_preparation",
        "run_date": today.isoformat(), "reviewed_on": review["assessment_date"],
        "review_until": review["evidence_review_until"], "fee_review_sha256": REVIEW_SHA256,
        "portal_bindings_sha256": PORTAL_SHA256,
        "source_recheck_required": preview["source_recheck_required"], "live_sources_checked": False,
        "records_assessed": len(candidates), "prepared_for_review": counts["prepared_for_review"],
        "prepared_by_intake": dict(Counter(row["intake"] for row in candidates
                                          if row["status"] == "prepared_for_review")),
        "records_held_for_overlap": counts["shared_portal_option"], "overlaps": overlaps,
        "excluded_from_same_month_batch": excluded,
        "application_eligibility_note": review["application_eligibility_note"],
        "saved_scholarship_page_questions": review["saved_scholarship_page_questions"],
        "saved_future_display_messages": review["saved_future_display_messages"],
        "actionable_import_proposals": 0, "database_changes": False,
        "records": candidates,
    }
