"""Exact Medicine ownership receipt and in-memory normalization for earlier guards."""
import copy
import hashlib
import json
from pathlib import Path

from . import owned10, owned41, september41

OWNER = "brunel_medicine_2027_v1"
COURSE_ID = "C_UK015_76"
TUITION_ID = 7367
REL = "data/universities/uk/brunel/medicine_import/plan.json"
PLAN_SHA = "be59057b9437fd4cc5a4ed7cd75c975715b9127f6fa71b5e76616547d74b9902"
SOURCE_FIELDS = owned41.SOURCE_FIELDS
today_local = owned41.today_local
require = september41.require


def load_plan(root):
    path = Path(root) / REL
    require(not path.is_symlink(), "Medicine plan is a symlink.")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PLAN_SHA, "Reviewed Medicine plan changed.")
    return json.loads(raw)


def source_stamp(plan, checks):
    return owned10.stamp(plan, checks)


def evidence_valid(plan, evidence, today, fresh=False):
    return owned10.evidence_valid(plan, evidence, today, fresh=fresh)


def after_state(plan, evidence):
    route = plan["route"]
    return dict(
        plan["proposed"],
        source={
            "academic_year": route["academic_year"],
            "source_url": plan["sources"][route["source_key"]]["url"],
            "source_course_code": COURSE_ID,
            "source_course_name": plan["proposed"]["course"]["title"],
            "fee_basis": "tuition_year_1",
            "student_contribution": None,
            "published_total": None,
            "raw_fees": {
                "importer": OWNER,
                "plan_sha256": PLAN_SHA,
                "remaining55_review_sha256": plan["remaining55_review_sha256"],
                "route": route,
                "admissions": plan["admissions"],
                "funding_review": plan["funding_review"],
                "deposit_policy": plan["deposit_policy"],
                "evidence": evidence,
            },
        },
    )


def validate_receipt(plan, course, tuition, source, audit, today, fresh=False):
    require(source["tuition_id"] == tuition["id"] == TUITION_ID, "Medicine source is linked to a different tuition.")
    require(audit["tuition_id"] == TUITION_ID and audit["course_identifier"] == COURSE_ID and audit["residency"] == "INTL",
            "Medicine audit scope changed.")
    evidence = source["raw_fees"].get("evidence")
    require(evidence_valid(plan, evidence, today, fresh=fresh), "Medicine evidence provenance or expiry needs review.")
    expected = after_state(plan, evidence)
    require(owned41.without_time(course) == owned41.without_time(expected["course"]), "Medicine course receipt changed.")
    require(owned41.norm_tuition(tuition) == owned41.norm_tuition(expected["tuition"]), "Medicine tuition receipt changed.")
    require({key: source[key] for key in SOURCE_FIELDS} == expected["source"], "Medicine source receipt changed.")
    require(audit["before"] == plan["before"] and audit["after"] == expected, "Medicine audit receipt changed.")


def normalize_to51(root, snapshot, today):
    from .owned_design_ma import normalize_to52
    snapshot = normalize_to52(root, snapshot, today)
    sources = [row for row in snapshot["sources"] if row["tuition_id"] == TUITION_ID
               or row.get("raw_fees", {}).get("importer") == OWNER]
    audits = [row for row in snapshot["tuition_update_audits"]
              if row["course_identifier"] == COURSE_ID or row["tuition_id"] == TUITION_ID]
    if not sources and not audits:
        return snapshot

    require(len(sources) == len(audits) == 1, "Medicine has a partial or ambiguous import receipt.")
    source, = sources
    audit, = audits
    plan = load_plan(root)
    course, = [row for row in snapshot["courses"] if row["course_id"] == COURSE_ID]
    tuition, = [row for row in snapshot["tuitions"] if row["id"] == TUITION_ID]
    validate_receipt(plan, course, tuition, source, audit, today)

    normal = copy.deepcopy(snapshot)
    next(row for row in normal["courses"] if row["course_id"] == COURSE_ID).update(plan["before"]["course"])
    next(row for row in normal["tuitions"] if row["id"] == TUITION_ID).update(plan["before"]["tuition"])
    normal["sources"] = [row for row in normal["sources"] if row != source]
    normal["tuition_update_audits"] = [row for row in normal["tuition_update_audits"] if row != audit]
    return normal


def read_state(root, today):
    snapshot, state = owned10.read_state(root, today)
    count = len(snapshot["sources"])
    require(state == "already_imported" and count in (51, 52, 53, 54, 55, 56), "Expected the 51 prior Brunel receipts and optional Medicine receipt.")
    return snapshot, "already_imported" if count in (52, 53, 54, 55, 56) else "ready"
