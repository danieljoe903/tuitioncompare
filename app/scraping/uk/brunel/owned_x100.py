"""Receipt ownership for the one-year September Primary PGCE X100 route."""
import copy
import hashlib
import json
from datetime import date
from pathlib import Path

from . import owned41, owned_design_ma as design

OWNER = "brunel_x100_2027_v1"
COURSE_ID = "C_UK015_36"
TUITION_ID = 7287
REL = "data/universities/uk/brunel/x100_import/plan.json"
PLAN_SHA = "90341643b62952428326dd8a78a2034f02e60d59360d560761231e4153cf5e33"
SOURCE_FIELDS = design.SOURCE_FIELDS
today_local = design.today_local
require = design.require


def load_plan(root):
    path = Path(root) / REL
    require(not path.is_symlink(), "X100 plan is a symlink.")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PLAN_SHA, "Reviewed X100 plan changed.")
    return json.loads(raw)


def evidence_valid(plan, evidence, today, fresh=False):
    try:
        start = date.fromisoformat(plan["assessment_date"])
        checked = date.fromisoformat(evidence["checked_on"])
        expiry = date.fromisoformat(plan["expires_on"])
        return (
            start <= checked <= min(today, expiry)
            and evidence["expires_on"] == plan["expires_on"]
            and evidence["sources"] == {
                "course": {"url": plan["proposed"]["course"]["course_url"], "status": "matched"},
                "government_listing": {"url": plan["government_listing_url"], "status": "matched"},
            }
            and (not fresh or today <= expiry)
        )
    except (KeyError, TypeError, ValueError):
        return False


def after_state(plan, evidence):
    return dict(
        plan["proposed"],
        source={
            "academic_year": plan["route"]["academic_year"],
            "source_url": plan["proposed"]["course"]["course_url"],
            "source_course_code": plan["route"]["course_code"],
            "source_course_name": plan["proposed"]["course"]["title"],
            "fee_basis": "tuition_year_1",
            "student_contribution": None,
            "published_total": None,
            "raw_fees": {
                "importer": OWNER,
                "plan_sha256": PLAN_SHA,
                "review_sha256": plan["review_sha256"],
                "government_listing_url": plan["government_listing_url"],
                "route": plan["route"],
                "evidence": evidence,
                "funding_status": "applicant_specific_confirmation_required",
            },
        },
    )


def validate_receipt(plan, course, tuition, source, audit, today, fresh=False):
    require(source["tuition_id"] == tuition["id"] == TUITION_ID, "X100 source is linked to a different tuition.")
    require(audit["tuition_id"] == TUITION_ID and audit["course_identifier"] == COURSE_ID and audit["residency"] == "INTL",
            "X100 audit scope changed.")
    evidence = source["raw_fees"].get("evidence")
    require(evidence_valid(plan, evidence, today, fresh=fresh), "X100 evidence provenance or expiry needs review.")
    expected = after_state(plan, evidence)
    require(owned41.without_time(course) == owned41.without_time(expected["course"]), "X100 course receipt changed.")
    require(owned41.norm_tuition(tuition) == owned41.norm_tuition(expected["tuition"]), "X100 tuition receipt changed.")
    require({key: source[key] for key in SOURCE_FIELDS} == expected["source"], "X100 source receipt changed.")
    require(audit["before"] == plan["before"] and audit["after"] == expected, "X100 audit receipt changed.")


def normalize_to53(root, snapshot, today):
    from .owned_clinical_msc import normalize_to54
    snapshot = normalize_to54(root, snapshot, today)
    sources = [row for row in snapshot["sources"] if row["tuition_id"] == TUITION_ID
               or row.get("raw_fees", {}).get("importer") == OWNER]
    audits = [row for row in snapshot["tuition_update_audits"]
              if row["course_identifier"] == COURSE_ID or row["tuition_id"] == TUITION_ID]
    if not sources and not audits:
        return snapshot
    require(len(sources) == len(audits) == 1, "X100 has a partial or ambiguous import receipt.")
    require(any(row["tuition_id"] == design.TUITION_ID for row in snapshot["sources"]),
            "X100 receipt requires the earlier Design MA receipt.")
    source, = sources
    audit, = audits
    plan = load_plan(root)
    course, = (row for row in snapshot["courses"] if row["course_id"] == COURSE_ID)
    tuition, = (row for row in snapshot["tuitions"] if row["id"] == TUITION_ID)
    validate_receipt(plan, course, tuition, source, audit, today)

    normal = copy.deepcopy(snapshot)
    next(row for row in normal["courses"] if row["course_id"] == COURSE_ID).update(plan["before"]["course"])
    next(row for row in normal["tuitions"] if row["id"] == TUITION_ID).update(plan["before"]["tuition"])
    normal["sources"] = [row for row in normal["sources"] if row != source]
    normal["tuition_update_audits"] = [row for row in normal["tuition_update_audits"] if row != audit]
    return normal


def read_state(root, today):
    snapshot, state = design.read_state(root, today)
    count = len(snapshot["sources"])
    require(state == "already_imported" and count in (53, 54, 55, 56), "Expected the 53 prior Brunel receipts and optional X100 receipt.")
    require(any(row["tuition_id"] == design.TUITION_ID for row in snapshot["sources"]), "Expected the owned Design MA receipt.")
    return snapshot, "already_imported" if count in (54, 55, 56) else "ready"
