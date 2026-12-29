"""Inspect signed JSON sessions without returning keys or decoded payloads."""
from collections import Counter
import zlib

from django.core import signing
from django.core.signing import JSONSerializer

from .mba_reference_scan import exact_ids, typed_ids

MAX_ROWS = 100000
MAX_PAYLOAD = 1024 * 1024


def review_sessions(rows, targets, now, salt):
    counts = Counter()
    hits = Counter()
    for number, (payload, expiry) in enumerate(rows, 1):
        if number > MAX_ROWS:
            raise ValueError("Session review exceeded 100,000 rows; no completeness claim is possible.")
        state = "active" if expiry > now else "expired"
        counts[state + "_rows"] += 1
        if not isinstance(payload, str) or len(payload.encode("utf-8")) > MAX_PAYLOAD:
            counts[state + "_oversize_or_nontext"] += 1
            continue
        try:
            data = signing.loads(payload, salt=salt, serializer=JSONSerializer)
        except (signing.BadSignature, ValueError, TypeError, UnicodeError, zlib.error):
            counts[state + "_undecodable"] += 1
            continue
        if not isinstance(data, dict):
            counts[state + "_non_dictionary"] += 1
            continue
        counts[state + "_decoded"] += 1
        found = set(exact_ids(data)) | typed_ids(data, targets)
        if found:
            counts[state + "_sessions_with_references"] += 1
        for cid in sorted(found):
            hits[(state, cid)] += 1
    blockers = [name for name in (
        "active_sessions_with_references", "active_oversize_or_nontext",
        "active_undecodable", "active_non_dictionary",
    ) if counts[name]]
    return {
        "counts": dict(sorted(counts.items())),
        "reference_counts": [
            {"session_state": state, "course_id": cid, "sessions": count}
            for (state, cid), count in sorted(hits.items())
        ],
        "blockers": blockers,
        "active_session_reference_check_passed": not blockers,
        "payloads_and_session_keys_exported": False,
        "matching_scope": "Exact course IDs anywhere in decoded JSON; linked numeric IDs under explicit tuition/source/audit keys.",
    }
