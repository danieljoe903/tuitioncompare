"""Pure, read-only reconciliation of the captured 168-record review."""
import copy
import hashlib
import json
from collections import Counter
from datetime import date
from pathlib import Path

MANIFEST = "data/universities/uk/cardiff_met/remaining168-review-20261207.json"
MANIFEST_SHA256 = "c970a921ca243edc19d67f77845a1e97333d8be11fe2a6902cbfbe2424ea1903"
FIELDS = ("title", "level", "location", "duration", "start_year", "start_month", "work_placement")
EXPECTED_CANDIDATES = {"C_UK018_11", "C_UK018_17", "C_UK018_26", "C_UK018_51", "C_UK018_52", "C_UK018_53", "C_UK018_56"}


def load_review(root):
    root = Path(root).resolve()
    path = root / MANIFEST
    if path.is_symlink() or root not in path.resolve().parents:
        raise ValueError("Review manifest path requires inspection.")
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    raw = raw.replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("The captured remaining168 review changed; restore the reviewed manifest.")
    review = json.loads(raw.decode("utf-8"))
    ids = [row["course_id"] for row in review["records"]]
    if len(ids) != 168 or len(set(ids)) != 168 or "C_UK018_100" in ids:
        raise ValueError("Expected the exact 168 distinct active pending IDs, excluding the retired duplicate.")
    if set(review["documentary_september_fee_candidate_ids"]) != EXPECTED_CANDIDATES:
        raise ValueError("The seven reviewed undergraduate candidates differ.")
    if review["actionable_import_proposals"] or review["imports_authorised"]:
        raise ValueError("This captured review must grant no import authority.")
    return review


def reconcile(review, current, owned, today):
    expected = {row["course_id"] for row in review["records"]}
    if set(current) != expected or expected & set(owned) or len(owned) != 40:
        raise ValueError("The active pending partition differs from 168 pending / 40 owned scopes.")
    expired = today > date.fromisoformat(review["expires_on"])
    records, drift = [], []
    for saved in review["records"]:
        row = copy.deepcopy(saved)
        actual = current[row["course_id"]]
        changes = [name for name in FIELDS if actual.get(name) != row["stored_snapshot"][name]]
        if not actual.get("is_active"):
            raise ValueError("A pending course became inactive: " + row["course_id"])
        row["current_course"] = actual
        row["stored_fields_changed"] = changes
        row["documentary_review_classification"] = row["review_classification"]
        if changes:
            row["review_classification"] = "stored_data_drift_recheck_required"
            drift.append(row["course_id"])
        elif expired:
            row["review_classification"] = "reviewed_evidence_expired_source_recheck_required"
        row["documentary_preparation_supported"] = bool(not changes and not expired and row["course_id"] in EXPECTED_CANDIDATES)
        row["actionable_import_proposals"] = 0
        records.append(row)
    return {
        "records": records,
        "classification_counts": dict(sorted(Counter(row["review_classification"] for row in records).items())),
        "stored_course_drift_ids": drift, "evidence_recheck_required": expired,
        "documentary_september_fee_candidate_ids": sorted(row["course_id"] for row in records if row["documentary_preparation_supported"]),
        "may_preparation_lead_ids": [cid for cid in review["may_preparation_lead_ids"] if cid not in drift] if not expired else [],
        "assessed": len(records), "actionable_import_proposals": 0,
    }
