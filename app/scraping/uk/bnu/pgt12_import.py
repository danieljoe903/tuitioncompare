"""Exact database states for the 12 reviewed BNU postgraduate updates."""
from copy import deepcopy
from datetime import date

from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu.pgt14_preparation import load_portal_bindings, prepare
from app.scraping.uk.bnu.pgt19_preview import load_review

UNIVERSITY_ID = "UK016"
OWNER = "bnu_pgt12_v1"
IDS = frozenset({
    "C_UK016_18", "C_UK016_193", "C_UK016_197", "C_UK016_198", "C_UK016_199",
    "C_UK016_24", "C_UK016_25", "C_UK016_45", "C_UK016_46", "C_UK016_50",
    "C_UK016_64", "C_UK016_65",
})


def load_plan(root):
    baseline = evidence.load(root)["baseline"]
    review = load_review(root)
    prepared = prepare(review, baseline, load_portal_bindings(root),
                       date.fromisoformat(review["assessment_date"]))
    rows = [row for row in prepared["records"] if row["status"] == "prepared_for_review"]
    evidence.require(len(rows) == len(IDS) and {row["course_id"] for row in rows} == IDS,
                     "The reviewed 12-record BNU selection differs.")
    return baseline, prepared, [build_item(row, prepared, OWNER) for row in rows]


def build_item(row, prepared, owner):
    course = row["stored_course"]
    fee = row["annual_fee_evidence"]
    changes = {key: change["after"] for key, change in row["course_field_changes"].items()}
    evidence.require(changes == {"start_year": 2027, "course_url": fee["source_url"]},
                     f"{row['course_id']}: unexpected course field changes.")
    source = {
        "academic_year": fee["academic_year"],
        "source_url": fee["source_url"],
        "source_course_code": row["portal_binding"]["code"],
        "source_course_name": row["reviewed_course"]["award"],
        "fee_basis": "tuition_year_1",
        "student_contribution": None,
        "published_total": None,
        "raw_fees": {
            "importer": owner,
            "course_id": row["course_id"],
            "fee_review_sha256": prepared["fee_review_sha256"],
            "portal_bindings_sha256": prepared["portal_bindings_sha256"],
            "published_annual_tuition": fee,
            "portal_binding": row["portal_binding"],
            "intake": row["intake"],
            "application_scope": row["application_scope"],
            "deadline_status": row["deadline_status"],
            "scholarship_review": row["scholarship_review"],
            "deposit_policy": row["deposit_policy"],
            "scholarship_questions": prepared["saved_scholarship_page_questions"],
            "display_messages": prepared["saved_future_display_messages"],
        },
    }
    return {
        "course_id": row["course_id"], "course_changes": changes,
        "before": {"course": course, "tuition": row["stored_international_tuition"]},
        "after": {"course": dict(course, **changes),
                  "tuition": row["proposed_international_tuition"], "source": source},
    }


def inspect(snapshot, baseline, items):
    from app.scraping.uk.bnu.supply_chain_update import DUPLICATE, inspect_state

    if any(row["course_id"] == DUPLICATE and not row["is_active"]
           for row in snapshot["courses"]):
        from django.conf import settings

        keeper = load_supply_item(settings.BASE_DIR, baseline)
        state = inspect_state(snapshot, baseline, items, keeper)
        evidence.require(state == "already_applied", "The BNU Supply Chain ownership differs.")
        return "already_imported"
    return inspect_batch(snapshot, baseline, items)


def load_supply_item(root, baseline):
    review = load_review(root)
    prepared = prepare(review, baseline, load_portal_bindings(root),
                       date.fromisoformat(review["assessment_date"]))
    keeper, = [row for row in prepared["records"]
               if row["course_id"] == "C_UK016_66" and row["status"] == "shared_portal_option"]
    item = build_item(keeper, prepared, "bnu_april_supply_chain_v1")
    source = item["after"]["source"]
    evidence.require(
        source["source_course_code"] == "MSITSCFT"
        and source["academic_year"] == "2026/27"
        and source["raw_fees"]["portal_binding"]["portal_course_id"] == 80558
        and source["raw_fees"]["intake"] == "April 2027"
        and item["after"]["tuition"]["tuition_fee"] == "16280.00",
        "The exact BNU April Supply Chain option differs.",
    )
    return item


def inspect_batch(snapshot, baseline, items):
    """Verify the whole school before apply or an exact previously committed batch."""
    if evidence.normalise(snapshot) == evidence.normalise(baseline):
        return "ready"
    restored = deepcopy(snapshot)
    courses = {row["course_id"]: row for row in restored["courses"]}
    tuitions = {row["id"]: row for row in restored["tuitions"]}
    source_ids = set()
    audit_ids = set()
    for item in items:
        course_id = item["course_id"]
        before, after = item["before"], item["after"]
        tuition_id = after["tuition"]["id"]
        current_course = courses[course_id]
        evidence.require(dict(current_course, updated_at=after["course"]["updated_at"]) == after["course"],
                         f"{course_id}: the database differs from the reviewed or imported course.")
        sources = [row for row in restored["sources"] if row["tuition_id"] == tuition_id]
        audits = [row for row in restored["tuition_update_audits"] if row["tuition_id"] == tuition_id]
        evidence.require(len(sources) == len(audits) == 1,
                         f"{course_id}: expected one owned fee source and audit.")
        source, audit = sources[0], audits[0]
        evidence.require(
            {key: source[key] for key in after["source"]} == after["source"]
            and audit["course_identifier"] == course_id and audit["residency"] == "INTL"
            and audit["before"] == before and audit["after"] == after,
            f"{course_id}: fee provenance or audit differs.",
        )
        source_ids.add(source["id"])
        audit_ids.add(audit["id"])
        courses[course_id].update(before["course"])
        tuitions[tuition_id].update(before["tuition"])
    restored["sources"] = [row for row in restored["sources"] if row["id"] not in source_ids]
    restored["tuition_update_audits"] = [
        row for row in restored["tuition_update_audits"] if row["id"] not in audit_ids
    ]
    expected = deepcopy(snapshot)
    expected_tuitions = {row["id"]: row for row in expected["tuitions"]}
    for item in items:
        tuition = item["after"]["tuition"]
        expected_tuitions[tuition["id"]].update(tuition)
    evidence.require(evidence.normalise(expected) == evidence.normalise(snapshot),
                     "An imported BNU tuition row differs from its audit.")
    evidence.require(evidence.normalise(restored) == evidence.normalise(baseline),
                     "The BNU database contains changes outside the reviewed batch.")
    return "already_imported"
