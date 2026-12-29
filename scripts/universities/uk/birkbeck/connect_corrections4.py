"""Install a hash-guarded extension for four Birkbeck corrections. No database writes."""
import ast,hashlib,json
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
MARKER='# Birkbeck guarded corrections4 v1'
CORE_SHA='ec11ffdabf05cef81be4366854b4d828c4a7ac81a20f1b8fc48f7383d80ade41'
CALC_SHA='848a15585b2a3ba6ad73efb58fd953ab1e3748ab5995e43733e85062bbde0e74'
def transform(s):
    s=s.replace('        from . import corrections5 as C5','        from . import corrections4 as C4\n        if str(t.course.pk) in C4.manifest():return C4.fee_error(t,source)\n        from . import corrections5 as C5',1)
    anchor='def selection_error(request,cid):\n    try:'
    s=s.replace(anchor,anchor+'\n        from . import corrections4 as C4\n        if cid in C4.manifest():return C4.selection_error(request,C4.manifest()[cid])',1)
    anchor='    return {**original,**extra}'
    if s.count(anchor)!=1:raise ValueError('Existing 70-route manifest anchor differs.')
    s=s.replace(anchor,'    from .corrections4 import manifest as four_manifest\n    corrections=four_manifest()\n    if (set(original)|set(extra))&set(corrections):raise ValueError("Birkbeck correction identity overlap.")\n    return {**original,**extra,**corrections}',1)
    s+='\n'+MARKER+'\n';ast.parse(s);return s
def main():
    data=ROOT/'data/universities/uk/birkbeck/corrections4/plan.json'
    value=json.loads(data.read_text(encoding='utf-8-sig'))
    if hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()!='dcd2ed4a51b6828570415c50fb626372043d0cf2086d2810c9146c27bad07aa5':raise ValueError('Copy the complete reviewed corrections4 package before installing the connector.')
    if not (ROOT/'app/scraping/uk/birkbeck/corrections4.py').is_file():raise ValueError('Missing corrections4 adapter; no core change.')
    core=ROOT/'app/scraping/uk/birkbeck/core.py';calc=ROOT/'app/scraping/uk/birkbeck/calculation.py';blob=core.read_bytes();s=blob.decode('utf-8-sig').replace('\r\n','\n')
    c=calc.read_text(encoding='utf-8-sig').replace('\r\n','\n')
    if hashlib.sha256(c.encode()).hexdigest()!=CALC_SHA:raise ValueError('Birkbeck calculation adapter differs from the reviewed corrections5 installation; no file changed.')
    if MARKER in s:print('Birkbeck corrections4 connector already installed.');return
    if hashlib.sha256(s.encode()).hexdigest()!=CORE_SHA:raise ValueError('Birkbeck core differs from reviewed 70-route installation; no file changed.')
    out=transform(s);backup=ROOT/'logs/birkbeck'/('corrections4-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));backup.mkdir(parents=True);(backup/'core.py').write_bytes(blob)
    try:core.write_text(out,encoding='utf-8')
    except Exception:core.write_bytes(blob);raise
    print('Installed Birkbeck corrections4 connector. Original 65 and five corrections preserved. Backup: '+str(backup))
if __name__=='__main__':main()
