"""Pinned MRes duplicate candidates. No canonical row or retirement is approved."""
import hashlib,json,re
from pathlib import Path
from datetime import date,timedelta
from . import remaining109 as R
REL='data/universities/uk/bcu/duplicate-pairs-review'
REVIEW_SHA='6b21905762d5d04f6623b2175a13f56ad228fd0d68dc9ea4bacd3c968d049dbe'
IDS=frozenset({'C_BCU012_RES_02','C_UK012_58','C_BCU012_RES_03','C_UK012_151','C_BCU012_RES_06','C_UK012_152'})
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,default=str).encode()).hexdigest()
def load(root):
    folder=Path(root)/REL;blob=(folder/'review.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=REVIEW_SHA:raise ValueError('Duplicate-pair review changed; re-review evidence and code together.')
    p=json.loads(blob)
    if len(p['pairs'])!=3 or {c for pair in p['pairs'] for c in pair['course_ids']}!=IDS:raise ValueError('Expected exact three pairs/six IDs.')
    for s in p['sources'].values():
        if s['error']:raise ValueError('Required MRes identity source unavailable.')
        for f,h in [('file','sha256'),('text_file','text_sha256')]:
            path=folder/s[f]
            if folder.resolve() not in path.resolve().parents or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=s[h]:raise ValueError('MRes evidence changed/missing.')
        if R.observe((folder/s['file']).read_bytes())!=s['observation']:raise ValueError('MRes identity/award/application scope changed.')
    if p['retirements'] or p['canonical_selection_approved'] or any(x['retirement_authorized'] or x['canonical_id'] or x['retire_id'] for x in p['pairs']):raise ValueError('Reference inspection cannot approve retirement or canonical selection.')
    return p
def dated(p,today):
    checked=date.fromisoformat(p['assessment_date'])
    return dict(run_date=today.isoformat(),evidence_recheck_required=not checked<=today<=checked+timedelta(days=14),sources_refreshed_during_command=False)
def id_hits(value,ids=IDS):
    text=value if isinstance(value,str) else json.dumps(value,default=str,ensure_ascii=False)
    return {cid for cid in ids if re.search(r'(?<![A-Za-z0-9_])'+re.escape(cid)+r'(?![A-Za-z0-9_])',text)}
def typed_hits(value,targets):
    """Only explicit typed JSON keys identify numeric indirect references."""
    out=set();keys={'tuition_id':'tuition','tuition_source_id':'source','tuition_update_audit_id':'audit'}
    if isinstance(value,str):
        try:value=json.loads(value)
        except (ValueError,TypeError):return out
    if isinstance(value,dict):
        for k,v in value.items():
            if k in keys and isinstance(v,(str,int)) and not isinstance(v,bool):
                out.update(cid for cid,t in targets.items() if str(v) in {str(x) for x in t[keys[k]]})
            out.update(typed_hits(v,targets))
    elif isinstance(value,(list,tuple)):
        for v in value:out.update(typed_hits(v,targets))
    return out
