"""Add exact W410 hooks without replacing existing university integrations."""
import ast,argparse,os,shutil
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
MARKER='# BIMM W410 guarded year-one v1'

def patch(text,kind):
    crlf='\r\n' in text;s=text.replace('\r\n','\n')
    if MARKER in s:
        ast.parse(s)
        if s.count(MARKER)!=1:raise ValueError('Duplicate W410 connector marker.')
        return text
    def replace(old,new):
        nonlocal s
        if s.count(old)!=1:raise ValueError('Expected exact '+kind+' anchor: '+old[:80])
        s=s.replace(old,new)
    if kind=='core':
        replace('    return {**manifest(),**extra(),**fee_specs()}','    '+MARKER+'\n    from .w410 import CID,spec\n    return {**manifest(),**extra(),**fee_specs(),CID:spec()}')
        replace('def expected_course(spec):','def expected_course(spec):\n    from .w410 import CID,plan as w410_plan\n    if spec["course_id"]==CID:return w410_plan()["expected_course"]')
        replace('def fee_error(tuition,source):','def fee_error(tuition,source):\n    from .w410 import CID,fee_error as w410_error\n    if tuition.course.pk==CID:return w410_error(tuition,source)')
    elif kind=='availability':
        replace("    if record is None:return None","    "+MARKER+"\n    if record is None:\n        from .w410 import CID,availability\n        if cid==CID:record=availability()\n    if record is None:return None")
    elif kind=='calculation':
        replace("    result.setdefault('notes',[]).append(NOTE);result['eligibility_location']='scholarship_page';return result","    "+MARKER+"\n    if s and s['funding_scope']=='w410_2027_pending':\n        result.setdefault('notes',[]).append('Scholarship applicability awaiting confirmation; no deduction approved for September 2027 W410.')\n    result.setdefault('notes',[]).append(NOTE);result['eligibility_location']='scholarship_page';return result")
        replace("    return dict(fee_label=", "    return dict(**({'scholarship_status':'awaiting_confirmation','deposit_status':'awaiting_confirmation','fee_study_year':1,'second_year_fee_verified':False} if s['course_id']=='C_UK010_29' else {}),fee_label=")
    else:raise ValueError(kind)
    ast.parse(s);return s.replace('\n','\r\n') if crlf else s

def install(root,apply=False):
    paths={'core':root/'app/scraping/uk/bimm/core.py','availability':root/'app/scraping/uk/bimm/intake_availability.py','calculation':root/'app/scraping/uk/bimm/calculation.py'}
    view=(root/'app/views.py').read_text(encoding='utf-8-sig')
    if '# BIMM current-intake availability v1' not in view or '# BIMM course-country routing v1' not in view:raise ValueError('Install existing country and intake53 connectors first.')
    updates=[]
    for kind,path in paths.items():
        old=path.read_bytes();s=old.decode('utf-8-sig');new=patch(s,kind)
        if new!=s:updates.append((path,old,(b'\xef\xbb\xbf' if old.startswith(b'\xef\xbb\xbf') else b'')+new.encode('utf-8')))
    if not updates:return 'W410 connected; zero changes.'
    if not apply:return 'Preview: '+str(len(updates))+' W410 integration files; no writes.'
    folder=root/'logs/bimm'/('w410-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
    for path,old,new in updates:
        target=folder/path.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(old)
    written=[]
    try:
        for path,old,new in updates:
            temp=path.with_name(path.name+'.w410-tmp');temp.write_bytes(new);os.replace(temp,path);written.append((path,old))
    except BaseException:
        for path,old in reversed(written):path.write_bytes(old)
        raise
    return 'W410 connected; backup: '+str(folder)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');o=parser.parse_args();print(install(ROOT,o.apply))
