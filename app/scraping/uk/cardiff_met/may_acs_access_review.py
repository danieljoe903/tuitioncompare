"""Opt-in documentary use of one exact May UCAS capture after local HTTP403."""
import copy
import hashlib
import json
from datetime import date
from pathlib import Path
from .may_acs_preparation import check_sources, UCAS, OPTION, CID, PLAN_SHA256, fetch
from .may3_review import require

PATH = 'data/universities/uk/cardiff_met/may-acs-ucas-access-review-20261208.json'
SHA256 = '6e86970a5719815153fb0b753e0901ccb4c37e4bd3b2ceb947228637bbfd2681'


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def load_access_review(root, plan):
    root = Path(root).resolve();path = root/PATH
    require(not path.is_symlink() and root in path.resolve().parents, 'May UCAS access-review path requires inspection.')
    raw = path.read_bytes().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n',b'\n')
    require(hashlib.sha256(raw).hexdigest() == SHA256, 'The May UCAS access review changed.')
    memo = json.loads(raw)
    require(memo['course_id'] == plan['course_id'] == CID and memo['university_id'] == 'UK018'
        and memo['url'] == UCAS and memo['option_id'] == OPTION, 'The one-course May access-review scope differs.')
    require(memo['parent_preparation_plan_sha256'] == PLAN_SHA256 and digest(plan) == memo['parent_preparation_plan_canonical_sha256'],
        'The reviewed parent preparation plan differs.')
    entries = [s for s in plan['sources'] if s['kind'] == 'ucas']
    require(len(entries) == 1 and entries[0]['url'] == UCAS, 'Only the exact May UCAS option has an access review.')
    source = entries[0]
    require(source['captured_status'] == 'ok' and memo['original_capture_at'] == source['captured_at']
        and memo['original_capture_sha256'] == source['captured_sha256']
        and memo['original_projection_sha256'] == memo['independent_projection_sha256'] == digest(source['projection']),
        'The original May capture, projection or review date differs.')
    require(memo['reviewed_on'] == plan['reviewed_on'] == source['reviewed_on'] == '2026-12-08'
        and memo['expires_on'] == plan['expires_on'] == source['expires_on'] == '2026-12-15'
        and memo['independent_http_status'] == 200 and memo['allowed_local_http_status'] == 403,
        'The May source dates or access-review status differs.')
    require(all(memo[k] is False for k in ('evidence_dates_renewed','application_open_confirmed','capacity_confirmed',
        'imports_authorised','quote_authority_granted')), 'Access review grants no opening, quote or import authority.')
    return memo


def checked_sources(root, plan, today, use_reviewed=False, use_ucas_review=False, fetcher=fetch):
    # Validate the memo before requesting pages. Default preparation policy
    # remains unchanged; the separate flag authorises this dated review only.
    memo = load_access_review(root,plan) if use_ucas_review else None
    checks = check_sources(plan,today,use_reviewed,fetcher)
    if not memo or not date.fromisoformat(memo['reviewed_on']) <= today <= date.fromisoformat(memo['expires_on']):
        return checks
    checks = copy.deepcopy(checks)
    require(len(checks) == 9 and len({c['url'] for c in checks}) == 9
        and {c['url'] for c in checks} == {s['url'] for s in plan['sources']}, 'Source checks differ from the nine reviewed URLs.')
    for check in checks:
        if (check['url'] != UCAS or check['kind'] != 'ucas' or check['status'] != 'http_error'
                or check.get('http_status') != 403 or check.get('supported')):
            continue
        attempts = check.get('attempts',[])
        if len(attempts) != 1 or attempts[0].get('http_status') != 403:
            continue
        check.update(status='reviewed_ucas_capture_after_http403',supported=True,
            original_status='http_error',original_http_status=403,
            access_review_rechecked_at=memo['independently_rechecked_at'],
            original_capture_at=memo['original_capture_at'],original_capture_sha256=memo['original_capture_sha256'],
            original_evidence_expires_on=memo['expires_on'],live_projection_matched=False,
            documentary_support_only=True,application_open_confirmed=False,capacity_confirmed=False)
    return checks
