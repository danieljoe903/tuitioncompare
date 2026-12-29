"""Idempotent, hash-guarded update of only the installed Birkbeck adapter."""
import ast,hashlib,json,shutil
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
MARKER='# Birkbeck guarded corrections5 v1'
CORE_SHA='9c2d10e178facb8f631b78949faba39d0a15270d2234a2b710f06e024820c142'
CALC_SHA='03a2344bc4b528824c1071ff0495c21bd6d72c4478c8e39e6a013d0af256df06'

def transform_core(s):
    if s.count('def fee_error(t,source):\n    try:')!=1 or s.count('def selection_error(request,cid):\n    try:s=manifest().get(cid)')!=1:raise ValueError('Birkbeck core anchors changed.')
    s=s.replace('def fee_error(t,source):\n    try:', 'def fee_error(t,source):\n    try:\n        from . import corrections5 as C5\n        if str(t.course.pk) in C5.manifest():return C5.fee_error(t,source)')
    s=s.replace('def selection_error(request,cid):\n    try:s=manifest().get(cid)', 'def selection_error(request,cid):\n    try:\n        from . import corrections5 as C5\n        if cid in C5.manifest():return C5.selection_error(request,C5.manifest()[cid])\n        s=manifest().get(cid)')
    s+='\n'+MARKER+'\ndef comparison_manifest():\n    from .corrections5 import manifest as corrected_manifest\n    original=manifest();extra=corrected_manifest()\n    if set(original)&set(extra):raise ValueError("Birkbeck correction identity overlaps original 65.")\n    return {**original,**extra}\n'
    return s

def transform_calc(s):
    s=s.replace('from .core import manifest,today_local','from .core import comparison_manifest as manifest\nfrom . import core as _core\ndef today_local():return _core.today_local()')
    s=s.replace('exact 2027/28 intake','exact intake')
    s=s.replace("'study_mode':'full_time','intake_year':2027", "'study_mode':s['study_mode'],'intake_year':s['intake_year']")
    anchor="    if any(entry.get(k)!=v for k,v in expected.items()) or not isinstance(entry.get('answers'),dict):return {}"
    s=s.replace(anchor,"    if s.get('application_scope') and entry.get('delivery')!=s['delivery']:return {}\n"+anchor)
    s=s.replace("    full_award=bool(s and confirmed_award(s,a)==Decimal(s['amount']))", "    # Online and part-time CAS/deposit applicability is not established by this correction.\n    if s and (s.get('delivery')=='online' or s.get('study_mode')=='part_time'):s=None\n    full_award=bool(s and confirmed_award(s,a)==Decimal(s['amount']))")
    s=s.replace("fee_note='2027/28 entry-year annual tuition only. Continuing-year fees may increase; no whole-course total inferred.',study_mode='full_time',delivery_country='UK',campus='Birkbeck Campus, Central London',intake_year=2027", "fee_note=s['academic_year']+' entry-year annual tuition only. Continuing-year fees may increase; no whole-course total inferred.',study_mode=s['study_mode'],delivery=s['delivery'],delivery_country='UK',campus='Online' if s['delivery']=='online' else 'Birkbeck Campus, Central London',intake_year=s['intake_year']")
    s=s.replace("intake_status='applications_advertised'", "intake_status=s.get('application_scope','applications_advertised'),application_deadline='2026-11-09' if s['intake_month']=='January' else None")
    s+='\n'+MARKER+'\n'
    return s

def main():
    core=ROOT/'app/scraping/uk/birkbeck/core.py';calc=ROOT/'app/scraping/uk/birkbeck/calculation.py';pairs=[(core,CORE_SHA,transform_core),(calc,CALC_SHA,transform_calc)];todo=[]
    for p,sha,fn in pairs:
        blob=p.read_bytes();s=blob.decode('utf-8-sig').replace('\r\n','\n')
        if MARKER in s:continue
        if hashlib.sha256(s.encode('utf-8')).hexdigest()!=sha:raise ValueError(str(p)+': adapter differs from reviewed taught65 installation; no files changed.')
        out=fn(s);ast.parse(out);todo.append((p,blob,out))
    if not todo:print('Birkbeck corrections5 connector already installed.');return
    backup=ROOT/'logs/birkbeck'/('corrections5-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));backup.mkdir(parents=True)
    for p,blob,out in todo:(backup/p.name).write_bytes(blob)
    try:
        for p,blob,out in todo:p.write_text(out,encoding='utf-8')
    except Exception:
        for p,blob,out in todo:p.write_bytes(blob)
        raise
    print('Installed Birkbeck corrections5 connector; original 65 manifest and all other university files preserved. Backups: '+str(backup))
if __name__=='__main__':main()
