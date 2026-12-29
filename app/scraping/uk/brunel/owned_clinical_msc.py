"""Ownership receipts for the approved September 2027 clinical MSc routes."""
import copy
import hashlib
import json
from datetime import date
from pathlib import Path

from . import owned41, owned_x100 as x100

OWNER = "brunel_clinical_msc_2027_v1"
REL = "data/universities/uk/brunel/clinical_msc_import/plan.json"
PLAN_SHA = "1828a76eb9d2f30c1b64fc6e6c4c1a61ca090d9df957a9d05aab5546414b63ad"
TUITION_IDS = {"C_UK015_46": 7307, "C_UK015_47": 7309}
SOURCE_FIELDS = x100.SOURCE_FIELDS
today_local = x100.today_local
require = x100.require


def load_plans(root):
    path = Path(root) / REL
    require(not path.is_symlink(), "Clinical MSc plan is a symlink.")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PLAN_SHA, "Reviewed clinical MSc plans changed.")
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
                "portal": {"url": plan["route"]["application_url"], "status": "matched"},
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
            "source_course_code": plan["course_id"],
            "source_course_name": plan["proposed"]["course"]["title"],
            "fee_basis": "tuition_year_1",
            "student_contribution": None,
            "published_total": None,
            "raw_fees": {
                "importer": OWNER,
                "plan_sha256": PLAN_SHA,
                "review_sha256": plan["review_sha256"],
                "route": plan["route"],
                "evidence": evidence,
                "funding_status": "applicant_specific_confirmation_required",
            },
        },
    )


def validate_receipt(plan, course, tuition, source, audit, today, fresh=False):
    cid = plan["course_id"]
    tid = TUITION_IDS[cid]
    require(source["tuition_id"] == tuition["id"] == tid, f"{cid} source is linked to a different tuition.")
    require(audit["tuition_id"] == tid and audit["course_identifier"] == cid and audit["residency"] == "INTL",
            f"{cid} audit scope changed.")
    evidence = source["raw_fees"].get("evidence")
    require(evidence_valid(plan, evidence, today, fresh=fresh), f"{cid} evidence provenance or expiry needs review.")
    expected = after_state(plan, evidence)
    require(owned41.without_time(course) == owned41.without_time(expected["course"]), f"{cid} course receipt changed.")
    require(owned41.norm_tuition(tuition) == owned41.norm_tuition(expected["tuition"]), f"{cid} tuition receipt changed.")
    require({key: source[key] for key in SOURCE_FIELDS} == expected["source"], f"{cid} source receipt changed.")
    require(audit["before"] == plan["before"] and audit["after"] == expected, f"{cid} audit receipt changed.")


def normalize_to54(root, snapshot, today):
    sources = [row for row in snapshot["sources"]
               if row["tuition_id"] in TUITION_IDS.values() or row.get("raw_fees", {}).get("importer") == OWNER]
    audits = [row for row in snapshot["tuition_update_audits"]
              if row["course_identifier"] in TUITION_IDS or row["tuition_id"] in TUITION_IDS.values()]
    if not sources and not audits:
        return snapshot

    require(all(row["tuition_id"] in TUITION_IDS.values() for row in sources),
            "Unexpected clinical MSc ownership receipt.")
    require(any(row["tuition_id"] == x100.TUITION_ID for row in snapshot["sources"]),
            "Clinical MSc receipts require the earlier X100 receipt.")
    plans = load_plans(root)
    normal = copy.deepcopy(snapshot)
    for cid, tid in TUITION_IDS.items():
        found_sources = [row for row in sources if row["tuition_id"] == tid]
        found_audits = [row for row in audits if row["course_identifier"] == cid or row["tuition_id"] == tid]
        if not found_sources and not found_audits:
            continue
        require(len(found_sources) == len(found_audits) == 1, f"{cid} has a partial or ambiguous receipt.")
        course, = (row for row in normal["courses"] if row["course_id"] == cid)
        tuition, = (row for row in normal["tuitions"] if row["id"] == tid)
        source, = found_sources
        audit, = found_audits
        plan = plans[cid]
        validate_receipt(plan, course, tuition, source, audit, today)
        course.update(plan["before"]["course"])
        tuition.update(plan["before"]["tuition"])
        normal["sources"].remove(source)
        normal["tuition_update_audits"].remove(audit)
    return normal


def read_state(root, today):
    snapshot, state = x100.read_state(root, today)
    source_ids = {row["tuition_id"] for row in snapshot["sources"]}
    imported = frozenset(cid for cid, tid in TUITION_IDS.items() if tid in source_ids)
    require(state == "already_imported" and x100.TUITION_ID in source_ids
            and len(snapshot["sources"]) == 54 + len(imported),
            "Expected the 54 prior Brunel receipts and any imported clinical MSc receipts.")
    return snapshot, imported
