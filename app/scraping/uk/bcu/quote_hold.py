"""Initial BCU quote hold. Future fee imports must install a reviewed adapter."""
import ast,re
from pathlib import Path
MARKER='# BCU initial unverified quote hold v1'
BLOCK='''        # BCU initial unverified quote hold v1
        if university_id == "UK012":
            results.append(unavailable("BCU exact course, intake and international tuition remain under review. No legacy scholarship or deposit quote is authorised."))
            continue

'''
ANCHOR='''        tuitions = [
            item
            for item in course.tuitions.all()
            if item.residency == "INTL"
        ]'''
def normal(text):return text.lstrip('\ufeff').replace('\r\n','\n')
def patch_text(original):
    s=normal(original);tree=ast.parse(s)
    if MARKER in s:
        if s.count(BLOCK)!=1:raise ValueError('Partial or modified BCU hold; review before changing anything.')
        return original
    if 'UK012' in s:raise ValueError('Existing BCU integration requires reconciliation; no overwrite.')
    for required in ['# Birkbeck guarded taught65 comparison v1','# BIMM guarded bulk comparison v1']:
        if required not in s:raise ValueError('Expected existing university integration: '+required)
    if s.count(ANCHOR)!=1:raise ValueError('Expected one exact international-tuition anchor; no overwrite.')
    funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='compare_tuition']
    line=s[:s.index(ANCHOR)].count('\n')+1
    if len(funcs)!=1 or not funcs[0].lineno<line<=funcs[0].end_lineno:raise ValueError('Anchor is not inside the reviewed comparison function.')
    pattern=re.compile(r'\r?\n'.join(re.escape(line) for line in ANCHOR.split('\n')));matches=list(pattern.finditer(original))
    if len(matches)!=1:raise ValueError('Unexpected source line endings; no overwrite.')
    m=matches[0];eol='\r\n' if '\r\n' in m.group() else '\n';insert=BLOCK.replace('\n',eol);out=original[:m.start()]+insert+original[m.start():];ast.parse(normal(out))
    if out[:m.start()]+out[m.start()+len(insert):]!=original:raise ValueError('Unexpected change outside BCU insertion.')
    return out

def connected(root):
    s=normal((Path(root)/'app/views.py').read_text(encoding='utf-8-sig'));ast.parse(s)
    return s.count(BLOCK)==1
