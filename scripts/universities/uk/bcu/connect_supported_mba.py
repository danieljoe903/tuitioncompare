"""Preview/install two bounded MBA hooks; backup original files, no DB access."""
import argparse,sys,types
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
pkg=types.ModuleType('mba_connector_only');pkg.__path__=[str(ROOT/'app/scraping/uk/bcu')];sys.modules['mba_connector_only']=pkg
from mba_connector_only import mba_connector as C
p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');o=p.parse_args();edits=C.changes(ROOT)
if all(old==new for _,old,new in edits):print('Supported MBA hooks already installed. No changes.');sys.exit(0)
if not o.apply:print('Preview: add one MBA-only comparison branch and one owned-state validation hook. No files changed.');sys.exit(0)
folder=ROOT/'logs/bcu'/('supported-mba-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
for path,old,new in edits:
    (folder/path.name).write_bytes(old)
    if path.read_bytes()!=old:raise RuntimeError('Source changed during preparation; nothing overwritten.')
written=[]
try:
    for path,old,new in edits:
        if path.read_bytes()!=old:raise RuntimeError('Concurrent source edit; installation aborted.')
        if new!=old:path.write_bytes(new);written.append((path,old,new))
except Exception:
    for path,old,new in reversed(written):
        if path.read_bytes()==new:path.write_bytes(old)
    raise
print('Supported MBA hooks installed. Original-file backups: '+str(folder)+'. No database writes; original January4 adapter retained.')
