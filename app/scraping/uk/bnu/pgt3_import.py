"""Reviewed September BNU fee records and their receipt metadata."""
from functools import lru_cache
from pathlib import Path

from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu import pgt4_preview as preview

IDS = ("C_UK016_19", "C_UK016_20", "C_UK016_104")
OWNER = "bnu_pgt3_september_v1"
MARKER = "        # BNU September postgraduate3 published tuition v1\n"
BLOCK = (
    MARKER
    + f'        if university_id == "UK016" and course.pk in {IDS!r}:\n'
    + "            from app.scraping.uk.bnu.pgt12_public_comparison import comparison_result as bnu_result\n"
    + "            results.append(bnu_result(course, request, unavailable, pgt3=True))\n"
    + "            continue\n\n"
)


def reviewed_items(root, baseline, prior_items):
    review = preview.load_review(root)
    selected = [record for record in review["records"] if record["course_id"] in IDS]
    evidence.require(tuple(row["course_id"] for row in selected) == IDS
                     and all((row["start_month"], row["start_year"]) == ("September", 2027)
                             for row in selected),
                     "Expected the three reviewed September 2027 records.")
    rows = preview.build_rows(dict(review, records=selected), baseline, prior_items)
    courses = {row["course_id"]: row for row in baseline["courses"]}
    items = []
    for row in rows:
        cid = row["course_id"]
        record = row["evidence"]
        course = courses[cid]
        old_tuition = row["current_international_tuition"]
        comparison = row["proposed_comparison"]
        evidence.require(row["status"] == "ready_for_guarded_preparation",
                         f"{cid}: an intake-month change is outside this import.")
        changes = {"start_year": 2027, "course_url": record["source"]["url"]}
        scope = {key: comparison[key] for key in (
            "study_mode", "delivery", "duration_months", "fee_label", "published_total"
        )}
        alumni = next((option["net_tuition"] for option in
                       comparison["scholarship_calculation"]["conditional_options"]
                       if option["name"] == "BNU alumni discount"), None)
        raw = {
            "importer": OWNER, "course_id": cid, "evidence_projection_sha256": preview.REVIEW_SHA256,
            "published_annual_tuition": dict(record["fee"], reviewed_on=review["reviewed_on"],
                                             review_until=review["review_until"],
                                             source_sha256=record["source"]["sha256"]),
            "comparison_scope": scope, "portal_binding": record["portal"],
            "application_scope": ("fully_online_direct_route" if cid == preview.AVIATION
                                  else "no_uk_study_visa_required_direct_route"),
            "application_guide": review["guide"], "application_form": review["application_form"],
            "scholarship_review": {
                "example_net_if_vc_all_conditions_confirmed": None,
                "example_net_if_alumni_all_conditions_confirmed": alumni,
                "alumni_multiyear_fee_basis_requires_confirmation": False,
            },
            "scholarship_questions": review["scholarship_questions"],
            "display_messages": review["display_messages"],
            "funding_sources": review["funding_sources"],
            "deposit_policy": {"amount": None, "deadline": None, "status": "offer_specific"},
        }
        if cid == preview.AVIATION:
            raw["duration_evidence"] = review["aviation_duration_sources"]
        items.append({
            "course_id": cid, "course_changes": changes,
            "before": {"course": course, "tuition": old_tuition},
            "after": {
                "course": dict(course, **changes),
                "tuition": dict(old_tuition, **row["proposed_international_tuition"]),
                "source": {
                    "academic_year": record["fee"]["fee_year"], "source_url": changes["course_url"],
                    "source_course_code": record["portal"]["code"], "source_course_name": record["award"],
                    "fee_basis": "tuition_year_1", "student_contribution": None,
                    "published_total": None, "raw_fees": raw,
                },
            },
        })
    return items


@lru_cache(maxsize=1)
def comparison_items(root):
    from app.scraping.uk.bnu.pgt12_import import load_plan

    baseline, _, prior_items = load_plan(root)
    return {item["course_id"]: item["after"] for item in reviewed_items(Path(root), baseline, prior_items)}


def view_patch(raw):
    from app.scraping.uk.bnu.pgt12_public_comparison import SUPPLY_BLOCK, DISPLAY_BLOCK, display_installed

    evidence.require(display_installed(raw), "Expected the installed BNU published tuition display.")
    ending = "\r\n" if b"\r\n" in raw else "\n"
    anchor = (SUPPLY_BLOCK + DISPLAY_BLOCK).replace("\n", ending).encode()
    block = BLOCK.replace("\n", ending).encode()
    evidence.require(raw.count(anchor) == 1, "Expected the existing April Supply Chain comparison hook.")
    if raw.count(block + anchor) == 1:
        return raw
    evidence.require(MARKER.strip().encode() not in raw, "The September comparison hook needs review.")
    updated = raw.replace(anchor, block + anchor, 1)
    compile(updated.decode("utf-8-sig"), "app/views.py", "exec")
    return updated
