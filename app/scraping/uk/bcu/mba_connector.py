"""Bounded additive hooks preserving the original January4 adapter and validator."""
import ast
from pathlib import Path
from .quote_hold import normal
from .guarded_connector import BLOCK as JAN4
VIEW='''        # BCU supported MBA comparison v1
        if university_id == "UK012" and str(course.pk) == "C_UK012_118":
            from app.scraping.uk.bcu.mba_supported import comparison_result as bcu_mba_result
            results.append(bcu_mba_result(course, request, unavailable))
            continue

'''
ANCHOR="    if I.normalise_snapshot(normalized)!=I.normalise_snapshot(wanted):raise ValueError('BCU database/export drift outside the exact owned import state; re-export and review. Nothing overwritten.')"
SCOPE='''    # BCU supported MBA owned-state normalization v1
    from app.scraping.uk.bcu.mba_supported import normalize_owned
    normalized=normalize_owned(normalized,current,baseline)
'''
def insert(text,block,anchor,function):
    s=normal(text);tree=ast.parse(s)
    if block in s:
        if s.count(block)!=1 or s.count(anchor)!=1:raise ValueError('Modified/partial MBA integration; no overwrite.')
        return text
    if block.splitlines()[0] in s or s.count(anchor)!=1:raise ValueError('Expected one exact original integration anchor; no overwrite.')
    fs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==function];line=s[:s.index(anchor)].count('\n')+1
    if len(fs)!=1 or not fs[0].lineno<line<=fs[0].end_lineno:raise ValueError('MBA anchor outside reviewed function.')
    eol='\r\n' if '\r\n' in text else '\n';a=anchor.replace('\n',eol);b=block.replace('\n',eol)
    if text.count(a)!=1:raise ValueError('Mixed source line endings need review.')
    out=text.replace(a,b+a,1);ast.parse(normal(out))
    if out.replace(b,'',1)!=text:raise ValueError('Unexpected edit outside MBA hook.')
    return out
def changes(root):
    root=Path(root);paths=[root/'app/views.py',root/'app/management/commands/import_bcu_january4.py']
    originals=[p.read_bytes() for p in paths];wanted=[insert(originals[0].decode('utf-8'),VIEW,JAN4,'compare_tuition').encode('utf-8'),insert(originals[1].decode('utf-8'),SCOPE,ANCHOR,'validate_scope').encode('utf-8')]
    return list(zip(paths,originals,wanted))
def connected(root):
    from .guarded_connector import connected as old_connected
    root=Path(root)
    return old_connected(root) and normal((root/'app/views.py').read_text(encoding='utf-8-sig')).count(VIEW)==1 and normal((root/'app/management/commands/import_bcu_january4.py').read_text(encoding='utf-8-sig')).count(SCOPE)==1
