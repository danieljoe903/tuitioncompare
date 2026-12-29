"""Explicit, dated review for the seven UCAS HTTP403 access blocks only."""
import hashlib
import json
from datetime import date
from pathlib import Path
from .guarded7_preparation import check_sources

PATH='data/universities/uk/cardiff_met/ug7-ucas-access-review-20261207.json'
SHA='a0d89123d8092e8f126f472ecf820f23c870c1d4ff9096527a92aea649b7e39e'


def load_access_review(root):
    root=Path(root).resolve();p=root/PATH
    if p.is_symlink() or root not in p.resolve().parents:raise ValueError('UCAS access review path needs inspection.')
    raw=p.read_bytes().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n',b'\n')
    if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError('UCAS access review changed.')
    return json.loads(raw)


def checked_sources(root,plan,today,use_reviewed=False,use_ucas_review=False,fetcher=None):
    kwargs={} if fetcher is None else {'fetcher':fetcher}
    checks=check_sources(plan,today,use_reviewed,**kwargs)
    if not use_ucas_review:return checks
    review=load_access_review(root)
    if not date.fromisoformat(review['reviewed_on'])<=today<=date.fromisoformat(review['expires_on']):return checks
    entries={s['url']:s for s in plan['sources'] if s['kind']=='ucas'}
    if len(entries)!=7 or set(entries)!=set(review['options']):raise ValueError('UCAS access review scope differs.')
    for check in checks:
        url=check['url']
        if check['kind']!='ucas' or check['status']!='http_error' or check.get('http_status')!=403:continue
        saved=entries[url];memo=review['options'][url]
        projection_sha=hashlib.sha256(json.dumps(saved['projection'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if (memo['projection_sha256']!=projection_sha or memo['original_capture_sha256']!=saved['raw_capture_sha256']
                or memo['original_reviewed_at']!=saved['reviewed_at']):raise ValueError('UCAS review projection or original date differs.')
        check.update(status='reviewed_ucas_capture_after_http403',supported=True,
            access_review_checked_at=memo['independently_rechecked_at'],original_http_status=403,
            original_evidence_expires_on=review['expires_on'],access_review_is_not_capacity_confirmation=True)
    return checks
