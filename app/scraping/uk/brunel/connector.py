"""Insert Brunel hold while preserving every previous university adapter."""
import ast
from pathlib import Path
from app.scraping.uk.bournemouth.supported4_connector import BLOCK as ANCHOR
BLOCK='''        # Brunel initial review hold v1
        if university_id == "UK015":
            results.append(unavailable("Brunel exact course, dated intake, international fee and applicant funding remain under review. No legacy monetary quote is authorised."))
            continue

'''
def patch(raw):
    bom=b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b''
    text=raw.decode('utf-8-sig');normal=text.replace('\r\n','\n');tree=ast.parse(normal)
    if normal.count(ANCHOR)!=1:raise ValueError('Expected installed Bournemouth supported4 adapter. Preserve previous university hooks.')
    if BLOCK in normal:
        if normal.count(BLOCK)!=1 or BLOCK+ANCHOR not in normal:raise ValueError('Moved/duplicate Brunel hold; review manually.')
        return raw
    if 'Brunel initial review hold' in normal or '"UK015"' in normal or "'UK015'" in normal:raise ValueError('Existing/partial Brunel integration; no overwrite.')
    functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='compare_tuition'];line=normal[:normal.index(ANCHOR)].count('\n')+1
    if len(functions)!=1 or not functions[0].lineno<line<=functions[0].end_lineno:raise ValueError('Comparison anchor is outside expected function.')
    eol='\r\n' if '\r\n' in text else '\n';a=ANCHOR.replace('\n',eol);b=BLOCK.replace('\n',eol)
    if text.count(a)!=1:raise ValueError('Mixed anchor line endings.')
    out=text.replace(a,b+a,1);ast.parse(out)
    if out.replace(b,'',1)!=text:raise ValueError('Unexpected edit outside Brunel hold.')
    return bom+out.encode('utf-8')
def connected(root):
    raw=(Path(root)/'app/views.py').read_bytes();normal=raw.decode('utf-8-sig').replace('\r\n','\n')
    return normal.count(BLOCK)==1 and patch(raw)==raw
