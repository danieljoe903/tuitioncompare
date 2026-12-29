"""Bounded source hooks: replace initial hold and recognize exact owned fee rows."""
import ast,hashlib
from pathlib import Path
from .connector import BLOCK as OLD
BLOCK='''        # Birmingham Newman guarded January6 comparison v1
        if university_id == "UK013":
            from app.scraping.uk.newman.guarded6 import comparison_result as newman_result
            results.append(newman_result(course, request, unavailable))
            continue

'''
REVIEW_OLD_SHA='46e8f20cf8edae3fd211f559e2f3766a5b96f7f47dc2cb841d882bb19725c1a5'
REVIEW_NEW_SHA='fd89584f85816938da2a44c4146e5bab5a3c0563ac0034a5f522f37f7c7b201b'
def normal(raw):return raw.decode('utf-8-sig').replace('\r\n','\n')
def patch_view(raw):
    s=normal(raw);ast.parse(s)
    if BLOCK in s:
        if s.count(BLOCK)!=1 or OLD in s:raise ValueError('Partial/duplicate guarded Newman integration.')
        return raw
    if s.count(OLD)!=1 or '# Birmingham Newman guarded January6' in s:raise ValueError('Expected one exact Newman initial hold; no overwrite.')
    tree=ast.parse(s);fn=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='compare_tuition'];line=s[:s.index(OLD)].count('\n')+1
    if len(fn)!=1 or not fn[0].lineno<line<=fn[0].end_lineno:raise ValueError('Hold moved outside comparison function.')
    text=raw.decode('utf-8');eol='\r\n' if '\r\n' in text else '\n';a=OLD.replace('\n',eol);b=BLOCK.replace('\n',eol)
    if text.count(a)!=1:raise ValueError('Mixed line endings require review.')
    out=text.replace(a,b,1);ast.parse(out.lstrip('\ufeff'))
    if out.replace(b,a,1)!=text:raise ValueError('Unexpected source changes.')
    return out.encode('utf-8')
def patch_review(raw):
    if normal(raw).count('# Newman guarded-six owned scope v1')==1:
        if hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()!=REVIEW_NEW_SHA:raise ValueError('Installed Newman review hook changed.')
        return raw
    if hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()!=REVIEW_OLD_SHA:raise ValueError('Existing Newman review command changed; no overwrite.')
    text=raw.decode('utf-8');eol='\r\n' if '\r\n' in text else '\n';s=text.replace('\r\n','\n')
    edits=[
      ('from app.scraping.uk.newman.connector import connected','from app.scraping.uk.newman.guarded_connector import connected\nfrom app.scraping.uk.newman.guarded6 import normalise_owned,owned_ids\n# Newman guarded-six owned scope v1'),
      ("current=export_school('UK013')", "current=export_school('UK013');current=normalise_owned(current,baseline)"),
      ('retained_newman_fee_receipts=0,pending_newman_fee_reviews=126','retained_newman_fee_receipts=len(owned_ids()),pending_newman_fee_reviews=126-len(owned_ids()),current_owned_import_ids=sorted(owned_ids()),original_review_findings_are_historical=True'),
      ("N.normalise_snapshot(export_school('UK013'))", "N.normalise_snapshot(normalise_owned(export_school('UK013'),baseline))"),
      ('All126 records retained and held; six documentary January2027 PGT fee/automatic-award candidates require separate guarded preparation.','Original126-record assessment retained; current owned import IDs/counts are reported separately. Historical candidate findings do not renew imports or open applications.')]
    for a,b in edits:
        if s.count(a)!=1:raise ValueError('Expected exact review-command anchor: '+a)
        s=s.replace(a,b,1)
    ast.parse(s);return s.replace('\n',eol).encode('utf-8')
def connected(root):
    root=Path(root);view=(root/'app/views.py').read_bytes();review=(root/'app/management/commands/review_newman126.py').read_bytes()
    return normal(view).count(BLOCK)==1 and OLD not in normal(view) and normal(review).count('# Newman guarded-six owned scope v1')==1 and patch_view(view)==view and patch_review(review)==review
