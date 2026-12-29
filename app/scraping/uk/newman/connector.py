"""Add one Newman quote hold before the exact existing BCU adapter."""
import ast
from pathlib import Path
from app.scraping.uk.bcu.mba_connector import VIEW as ANCHOR
BLOCK='''        # Birmingham Newman initial review hold v1
        if university_id == "UK013":
            results.append(unavailable("Birmingham Newman exact course, intake, international fee and funding remain under review. No legacy monetary quote is authorised."))
            continue

'''
def normal(s):return s.replace('\r\n','\n')
def patch(raw):
    text=raw.decode('utf-8-sig');s=normal(text);tree=ast.parse(s)
    if s.count(ANCHOR)!=1:raise ValueError('Expected the exact existing BCU MBA adapter; preserve other university integrations.')
    if BLOCK in s:
        if s.count(BLOCK)!=1:raise ValueError('Duplicate Newman hold; no overwrite.')
        return raw
    if '# Birmingham Newman initial review hold' in s or '"UK013"' in s or "'UK013'" in s:raise ValueError('Existing/partial Newman integration needs review; no overwrite.')
    funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='compare_tuition'];line=s[:s.index(ANCHOR)].count('\n')+1
    if len(funcs)!=1 or not funcs[0].lineno<line<=funcs[0].end_lineno:raise ValueError('Comparison anchor moved outside the reviewed function.')
    eol='\r\n' if '\r\n' in text else '\n';a=ANCHOR.replace('\n',eol);b=BLOCK.replace('\n',eol)
    if text.count(a)!=1:raise ValueError('Mixed source line endings require review.')
    out=text.replace(a,b+a,1);ast.parse(normal(out))
    if out.replace(b,'',1)!=text:raise ValueError('Unexpected edit outside Newman hold.')
    return (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+out.encode('utf-8')
def connected(root):
    raw=(Path(root)/'app/views.py').read_bytes();s=normal(raw.decode('utf-8-sig'));return s.count(BLOCK)==1 and s.count(ANCHOR)==1 and patch(raw)==raw
