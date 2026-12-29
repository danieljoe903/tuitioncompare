"""Add Documentary scope, preserve W410 hooks and all other universities."""
import ast,argparse,os
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
MARKER='# BIMM three advertised routes v1'
def patch(text,kind):
    crlf='\r\n' in text;s=text.replace('\r\n','\n')
    if MARKER in s:
        ast.parse(s)
        if s.count(MARKER)!=1:raise ValueError('Duplicate three-routes marker.')
        return text
    def rep(old,new):
        nonlocal s
        if s.count(old)!=1:raise ValueError('Expected exact '+kind+' anchor: '+old[:80])
        s=s.replace(old,new)
    if kind=='core':
        rep('    return {**manifest(),**extra(),**fee_specs(),CID:spec()}', '    '+MARKER+'\n    from .documentary2027 import CID as doc_id,spec as doc_spec\n    return {**manifest(),**extra(),**fee_specs(),CID:spec(),doc_id:doc_spec()}')
        rep('def expected_course(spec):','def expected_course(spec):\n    from .documentary2027 import CID as doc_id,plan as doc_plan\n    if spec["course_id"]==doc_id:return doc_plan()["expected_course"]')
        rep('def fee_error(tuition,source):','def fee_error(tuition,source):\n    from .documentary2027 import CID as doc_id,fee_error as doc_error\n    if tuition.course.pk==doc_id:return doc_error(tuition,source)')
    elif kind=='availability':
        rep('    if record is None:return None', '    '+MARKER+'\n    if record is None:\n        from .documentary2027 import CID as doc_id,availability as doc_availability\n        if cid==doc_id:record=doc_availability()\n    if record is None:return None')
    elif kind=='calculation':
        rep('def award_amount(spec,answers):','def award_amount(spec,answers):\n    '+MARKER+'\n    if spec and spec["funding_scope"]=="berlin_documentary_2027":\n        from .documentary2027 import award_amount as doc_award\n        return doc_award(spec,answers)')
        rep("    music=bool(s and s['funding_scope']", "    if s and s['funding_scope']=='berlin_documentary_2027':\n        from .documentary2027 import deposit as doc_deposit\n        return doc_deposit(s,academic_year)\n    music=bool(s and s['funding_scope']")
    elif kind=='intake_command':
        rep("from app.scraping.uk.bimm.w410 import CID", "from app.scraping.uk.bimm.w410 import CID\n"+MARKER+"\nfrom app.scraping.uk.bimm.documentary2027 import CID as DOC_ID")
        rep("set(specs)-{CID}!=original", "set(specs)-{CID,DOC_ID}!=original")
        rep("if cid==CID:pending.append(cid);continue", "if cid==DOC_ID:pending.append(cid);continue")
    elif kind=='w410_command':
        rep("            if len(original)!=53 or W.CID not in specs:", "            "+MARKER+"\n            protected_count=53+int('C_UK010_79' in specs)\n            if len(original)!=protected_count or W.CID not in specs:")
        rep("exact original 53 plus W410 required.","reviewed original scopes plus W410 required.")
        s=s.replace('original_fee_guards_passed=53','original_fee_guards_passed=protected_count')
        rep("+'; original verified fee guards: 53/53.'", "+'; protected verified fee guards: '+str(protected_count)+'/'+str(protected_count)+'.'")
    else:raise ValueError(kind)
    ast.parse(s);return s.replace('\n','\r\n') if crlf else s

def install(root,apply=False):
    paths={'core':root/'app/scraping/uk/bimm/core.py','availability':root/'app/scraping/uk/bimm/intake_availability.py','calculation':root/'app/scraping/uk/bimm/calculation.py','intake_command':root/'app/management/commands/review_bimm_intake53.py','w410_command':root/'app/management/commands/import_bimm_w410.py'}
    view=(root/'app/views.py').read_text(encoding='utf-8-sig')
    if '# BIMM current-intake availability v1' not in view or '# BIMM course-country routing v1' not in view:raise ValueError('Install existing country and intake53 connectors first.')
    updates=[]
    for kind,path in paths.items():
        old=path.read_bytes();s=old.decode('utf-8-sig');new=patch(s,kind)
        if new!=s:updates.append((path,old,(b'\xef\xbb\xbf' if old.startswith(b'\xef\xbb\xbf') else b'')+new.encode('utf-8')))
    if not updates:return 'Three-routes connected; zero changes.'
    if not apply:return 'Preview: '+str(len(updates))+' Three-routes integration files; no writes.'
    folder=root/'logs/bimm'/('three-routes-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
    for path,old,new in updates:
        target=folder/path.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(old)
    written=[]
    try:
        for path,old,new in updates:
            temp=path.with_name(path.name+'.three-routes-tmp');temp.write_bytes(new);os.replace(temp,path);written.append((path,old))
    except BaseException:
        for path,old in reversed(written):path.write_bytes(old)
        raise
    return 'Three-routes connected; backup: '+str(folder)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');o=parser.parse_args();print(install(ROOT,o.apply))
