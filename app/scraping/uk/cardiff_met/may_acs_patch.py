"""Reversible, scoped additions; all existing comparison/audit code retained."""
import ast
import os
import uuid
from pathlib import Path
from .may_acs_import_rules import CID,MARKER

VIEW='app/views.py'
AUDIT='app/scraping/uk/cardiff_met/commands/audit_cardiff_met.py'
ANCHOR='        # Cardiff Met September UG7 conditional EU price v1\n'
BLOCK=MARKER+f'''        if university_id == "UK018" and course.pk == "{CID}":
            from app.scraping.uk.cardiff_met.may_acs_comparison import comparison_result as may_acs_result
            results.append(may_acs_result(course, request, unavailable))
            continue

'''
AUDIT_MARKER='\n# Cardiff Met May MSc signed fee audit extension v1\n'
AUDIT_BLOCK=AUDIT_MARKER+'''def build_audit(root, now):
    from ..may_acs_import import augment_audit
    return augment_audit(root, now, _build_prior40_audit(root, now))
'''
PRIOR_BLOCK='''def build_audit(root, now):
    from ..guarded7_eu_import import augment_audit
    return augment_audit(root, now, _build_prior40_audit(root, now))
'''


def text(raw):return raw.decode('utf-8-sig').replace('\r\n','\n')
def encode(s,raw):return (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+s.replace('\n','\r\n' if b'\r\n' in raw else '\n').encode()


def patch_views(raw):
    s=text(raw)
    if s.count(BLOCK)==1 and BLOCK+ANCHOR in s:return raw
    if MARKER.strip() in s or s.count(ANCHOR)!=1:raise ValueError('The installed Cardiff Met comparison anchor differs.')
    tree=ast.parse(s)
    anchors=[n for n in ast.walk(tree) if isinstance(n,ast.For) and n.lineno < s[:s.index(ANCHOR)].count('\n')+1 < n.end_lineno]
    if not anchors:raise ValueError('The comparison anchor is outside a course loop.')
    new=s.replace(ANCHOR,BLOCK+ANCHOR,1)
    compile(new,VIEW,'exec')
    # Removing just the exact inserted block recovers the complete old source.
    if new.replace(BLOCK,'',1)!=s:raise ValueError('Unexpected comparison edits.')
    return encode(new,raw)


def patch_audit(raw):
    s=text(raw)
    functions=[n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='build_audit']
    if AUDIT_MARKER in s:
        if s.count(AUDIT_BLOCK)!=1 or not s.endswith(AUDIT_BLOCK) or len(functions)!=2 or s.count(PRIOR_BLOCK)!=1:
            raise ValueError('The installed May MSc audit extension differs.')
        return raw
    if len(functions)!=1 or s.count(PRIOR_BLOCK)!=1 or '_build_prior40_audit' not in s:
        raise ValueError('Expected the retained seven-course/40-course audit chain.')
    new=s+AUDIT_BLOCK
    compile(new,AUDIT,'exec')
    return encode(new,raw)


def checked_files(root):
    paths=(VIEW,AUDIT);original={}
    for relative in paths:
        p=root/relative
        if p.is_symlink() or root not in p.resolve().parents:raise ValueError('Source path requires review: '+relative)
        original[relative]=p.read_bytes()
    staged={VIEW:patch_views(original[VIEW]),AUDIT:patch_audit(original[AUDIT])}
    return original,staged


def atomic_bytes(path,raw,expected):
    p=Path(path)
    if p.is_symlink() or any(x.is_symlink() for x in p.parents) or p.read_bytes()!=expected:
        raise ValueError('Staged source file changed: '+str(p))
    temp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temp.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        if p.read_bytes()!=expected:raise ValueError('Source changed before replacement.')
        os.replace(temp,p)
    finally:
        if temp.exists():temp.unlink()
