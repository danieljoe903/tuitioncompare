"""Reconcile outstanding BNU cases against the saved course and portal evidence."""
import hashlib
import json
from collections import Counter

from app.scraping.uk.bnu import matched88 as evidence

ASSESSMENT = "data/universities/uk/bnu/handoff/assessment.json"
ASSESSMENT_SHA = "5e2f5ddeb4c861e1238d1d967e1e9d4dc61be1785ae1fa18724993e06021d6de"
HOLDS = {
    "Related evidence only": ("exact_course_scope_unconfirmed",
                              "Confirm the exact course, mode, duration and intake before verifying fees."),
    "Official page, route held": ("official_page_route_unconfirmed",
                                   "Resolve the route mismatch and confirm the fee for the exact intake."),
    "Official page": ("official_route_fee_pending",
                      "Verify the intake-specific international fee and the applicable application scope."),
    "Official page + UCAS option": ("ucas_option_fee_pending",
                                    "Verify the international fee for the exact UCAS option and intake."),
    "No exact page located": ("exact_source_pending",
                              "Locate a current official source for the exact course and route."),
    "UCAS listing, BNU page unavailable": ("official_source_access_pending",
                                          "Recheck the official page and confirm the option-specific fee."),
}
FOLLOWUPS = {
    "C_UK016_23": (
        "september_fee_unverified",
        "The September 2027 international fee is unverified. The £16,280 April 2027 fee is recorded as documentary evidence.",
        "Obtain an exact September fee or separately approve an intake change.",
    ),
    "C_UK016_21": (
        "campus_confirmation_pending",
        "The September 2027 fee is published, and the campus for portal option 80550 needs confirmation.",
        "Confirm the campus for the exact option before applying the fee or a campus-based alumni discount.",
    ),
}


def outstanding(root, snapshot, verified, pgt_review):
    raw = (root / ASSESSMENT).read_bytes()
    evidence.require(hashlib.sha256(raw).hexdigest() == ASSESSMENT_SHA,
                     "The saved BNU assessment changed.")
    assessment = json.loads(raw)
    decisions = {record["id"]: record for record in assessment["records"]}
    portal = {record["course_id"]: record for record in assessment["portal_records"]}
    pgt = {record["course_id"]: record for record in pgt_review["records"]}
    all_ids = {course["course_id"] for course in snapshot["courses"]}
    evidence.require(len(all_ids) == len(decisions) == len(assessment["records"]) == 205
                     and all_ids == decisions.keys() and portal.keys() <= all_ids and pgt.keys() <= all_ids,
                     "The saved assessment does not cover the installed BNU inventory.")
    rows = []
    for course in snapshot["courses"]:
        cid = course["course_id"]
        decision = decisions[cid]
        evidence.require(decision["title"] == course["title"], f"{cid}: saved title differs.")
        if cid in verified or not course["is_active"]:
            continue
        group, action = HOLDS[decision["status"]]
        reason = decision["note"]
        options = pgt.get(cid, {}).get("options", [])
        if options:
            group = "postgraduate_fee_or_application_scope_pending"
            action = "Confirm the exact intake, campus and fee year for the stored option."
        if cid in FOLLOWUPS:
            group, reason, action = FOLLOWUPS[cid]
        rows.append({
            "course_id": cid, "stored_title": course["title"], "group": group,
            "stored_course": {key: course[key] for key in ("start_year", "start_month", "duration", "location")},
            "reason": reason, "next_action": action, "saved_route_assessment": decision,
            "portal_review": portal.get(cid), "documentary_fee_options": options,
            "status": "outstanding", "verified_fee_receipt": False,
            "confirmed_applicant_scholarship": None, "confirmed_applicant_deposit": None,
        })
    groups = dict(sorted(Counter(row["group"] for row in rows).items()))
    provenance = {key: assessment[key] for key in ("assessment_date", "portal_reviewed_on")}
    return rows, groups, dict(provenance, assessment_sha256=ASSESSMENT_SHA)
