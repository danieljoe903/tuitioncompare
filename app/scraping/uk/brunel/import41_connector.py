"""Exact source hooks; retain the original all-Brunel fallback and previous adapters."""
import ast,hashlib
from pathlib import Path
from app.scraping.uk.brunel.connector import BLOCK as HOLD
BLOCK='''        # Brunel owned September41 comparison v1
        from app.scraping.uk.brunel.september41 import IDS as brunel41_ids
        if str(course.pk) in brunel41_ids:
            from app.scraping.uk.brunel.guarded41 import comparison_result as brunel41_result
            results.append(brunel41_result(course, request, unavailable))
            continue

'''
PATCHES={'app/scraping/uk/brunel/commands/review_brunel106.py': {'before_sha': 'ed83889ebc1d5913e9ac6c3044a14e1c1cfde2faa8ada07c9d06ad5555f6ae80', 'after_sha': 'cdd7658a3e438879fee97b998765a3a5bede7de31a6f475e29b25d4ee8b07124', 'replacements': [('def reconcile():', 'from app.scraping.uk.brunel import owned41 as Owned\n\ndef reconcile():'), ("R.normalise_snapshot(export_school('UK015'))", "R.normalise_snapshot(Owned.normalize_snapshot(root,export_school('UK015'),R.today_local()))"), ('    R.require(stable_state()==before', '    retained=Owned.retained_count(root,R.today_local());result.update(retained_brunel_fee_receipts=retained,pending_brunel_fee_reviews=106-retained,imported_fee_scopes=retained)\n    R.require(stable_state()==before'), ('all106 remain held.', 'imported scopes and remaining holds reconciled.')]}, 'app/scraping/uk/brunel/commands/prepare_brunel_september41.py': {'before_sha': '365b3439ee2a188a30132159b1a84a7f972b29163798be24b70c3c087c1dc022', 'after_sha': '5585e560d0af3452bee5bc3b9ff44a9df969c631529fe148697fd33ebffdbe62', 'replacements': [("initial['retained_brunel_fee_receipts']==0", "initial['retained_brunel_fee_receipts'] in (0,41)"), ('    result=E.report(plan,checks,today_local())', "    result=E.report(plan,checks,today_local())\n    result.update(retained_brunel_fee_receipts=initial['retained_brunel_fee_receipts'],outstanding_brunel_fee_reviews=106-initial['retained_brunel_fee_receipts'],fee_import_state='already_imported' if initial['retained_brunel_fee_receipts'] else 'import_pending')"), ('All106 comparison holds remain active.', 'Imported scopes and remaining comparison holds are preserved.')]}}

def normalized(raw):return raw.decode('utf-8-sig').replace('\r\n','\n')
def patch_view(raw):
    text=raw.decode('utf-8-sig');s=normalized(raw);tree=ast.parse(s)
    if s.count(HOLD)!=1:raise ValueError('Expected exact original Brunel hold.')
    f=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='compare_tuition'];line=s[:s.index(HOLD)].count('\n')+1
    if len(f)!=1 or not f[0].lineno<line<=f[0].end_lineno:raise ValueError('Brunel hold is outside the comparison function.')
    if BLOCK in s:
        if s.count(BLOCK)!=1 or BLOCK+HOLD not in s:raise ValueError('Partial/moved Brunel41 guard.')
        return raw
    if 'Brunel owned September41' in s:raise ValueError('Partial Brunel41 guard; no overwrite.')
    ending='\r\n' if '\r\n' in text else '\n';a=HOLD.replace('\n',ending);b=BLOCK.replace('\n',ending)
    if text.count(a)!=1:raise ValueError('Mixed source line endings.')
    result=text.replace(a,b+a,1);ast.parse(result)
    return (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+result.encode('utf-8')
def patch_command(raw,relative):
    spec=PATCHES[relative];s=normalized(raw);sha=hashlib.sha256(s.encode()).hexdigest()
    if sha==spec['after_sha']:return raw
    if sha!=spec['before_sha']:raise ValueError('Command source differs from the reviewed version: '+relative)
    text=raw.decode('utf-8-sig');ending='\r\n' if '\r\n' in text else '\n'
    for old,new in spec['replacements']:
        if old not in s:raise ValueError('Expected exact command anchor: '+relative)
        text=text.replace(old.replace('\n',ending),new.replace('\n',ending));s=s.replace(old,new)
    if hashlib.sha256(s.encode()).hexdigest()!=spec['after_sha']:raise ValueError('Unexpected command patch result.')
    ast.parse(s)
    return (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+text.encode('utf-8')
def changes(root):
    root=Path(root);paths=['app/views.py',*PATCHES];out=[]
    for relative in paths:
        p=root/relative;old=p.read_bytes();new=patch_view(old) if relative=='app/views.py' else patch_command(old,relative)
        if old!=new:out.append((p,old,new))
    return out
def connected(root):return not changes(root)
