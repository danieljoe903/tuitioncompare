"""Small reversible comparison/audit wiring; no old fee-plan contents are edited."""
import ast
import os
from pathlib import Path
import uuid
from .guarded7_preparation import IDS
from .guarded7_eu_comparison import MARKER


def patch_views(raw):
    ending=b'\r\n' if b'\r\n' in raw else b'\n'
    anchor=b'        # Cardiff Met September UG28 annual tuition v1'+ending
    block=(MARKER+f'        if university_id == "UK018" and course.pk in {tuple(sorted(IDS))!r}:\n'
        +'            from app.scraping.uk.cardiff_met.guarded7_eu_comparison import comparison_result as ug7_eu_result\n'
        +'            results.append(ug7_eu_result(course, request, unavailable))\n'
        +'            continue\n\n').encode().replace(b'\n',ending)
    if block+anchor in raw and raw.count(block)==1:return raw
    if MARKER.strip().encode() in raw or raw.count(anchor)!=1:raise ValueError('Existing comparison hook structure differs; no file change.')
    updated=raw.replace(anchor,block+anchor,1)
    compile(updated.decode('utf-8-sig'),'app/views.py','exec')
    return updated


AUDIT_MARKER='\n# Cardiff Met seven-course conditional EU audit extension v1\n'
AUDIT_BLOCK=AUDIT_MARKER+'''def build_audit(root, now):
    from ..guarded7_eu_import import augment_audit
    return augment_audit(root, now, _build_prior40_audit(root, now))
'''


def patch_audit(raw):
    text=raw.decode('utf-8-sig');ending='\r\n' if '\r\n' in text else '\n'
    text=text.replace('\r\n','\n')
    tree=ast.parse(text)
    if AUDIT_MARKER in text:
        if text.count(AUDIT_BLOCK)!=1:raise ValueError('The seven-course audit extension differs.')
        return raw
    if any(isinstance(n,ast.FunctionDef) and n.name=='_build_prior40_audit' for n in tree.body):raise ValueError('Unexpected audit wrapper.')
    functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='build_audit']
    if len(functions)!=1 or [a.arg for a in functions[0].args.args]!=['root','now'] or text.count('def build_audit(root, now):')!=1:
        raise ValueError('The installed audit function needs review before extension.')
    updated=text.replace('def build_audit(root, now):','def _build_prior40_audit(root, now):',1)+AUDIT_BLOCK
    compile(updated,'audit_cardiff_met.py','exec')
    prefix=b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b''
    return prefix+updated.replace('\n',ending).encode()


def atomic_bytes(path,raw,expected):
    path=Path(path)
    if path.is_symlink() or path.read_bytes()!=expected:raise ValueError('Staged source file changed: '+str(path))
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temp.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        if path.read_bytes()!=expected:raise ValueError('Source changed before replacement.')
        os.replace(temp,path)
    finally:
        if temp.exists():temp.unlink()
