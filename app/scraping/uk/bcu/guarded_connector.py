"""Replace only the exact initial BCU hold, preserving every other byte."""
import ast
from .quote_hold import BLOCK as OLD,normal
MARKER='# BCU guarded January4 comparison v1'
BLOCK='''        # BCU guarded January4 comparison v1
        if university_id == "UK012":
            from app.scraping.uk.bcu.guarded4 import comparison_result as bcu_january_result
            results.append(bcu_january_result(course, request, unavailable))
            continue

'''
def patch_text(original):
    s=normal(original);ast.parse(s)
    if MARKER in s:
        if s.count(BLOCK)!=1:raise ValueError('Partial or modified BCU guarded integration; no overwrite.')
        return original
    if s.count(OLD)!=1:raise ValueError('Expected one exact installed initial BCU hold; no overwrite.')
    tree=ast.parse(s);funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='compare_tuition'];line=s[:s.index(OLD)].count('\n')+1
    if len(funcs)!=1 or not funcs[0].lineno<line<=funcs[0].end_lineno:raise ValueError('BCU hold is outside the reviewed comparison function.')
    eol='\r\n' if '\r\n' in original else '\n';before=OLD.replace('\n',eol);after=BLOCK.replace('\n',eol)
    if original.count(before)!=1:raise ValueError('Mixed source line endings need review.')
    out=original.replace(before,after,1);ast.parse(normal(out))
    if out.replace(after,before,1)!=original:raise ValueError('Unexpected changes outside BCU replacement.')
    return out
def connected(root):
    from pathlib import Path
    s=normal((Path(root)/'app/views.py').read_text(encoding='utf-8-sig'));ast.parse(s)
    return s.count(BLOCK)==1 and OLD not in s
