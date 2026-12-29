"""Preview/install two source hooks only. No database access."""
import sys,argparse
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from app.scraping.uk.newman.guarded_connector import patch_view,patch_review
p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');o=p.parse_args();paths=[ROOT/'app/views.py',ROOT/'app/management/commands/review_newman126.py'];old=[x.read_bytes() for x in paths];new=[patch_view(old[0]),patch_review(old[1])]
if new==old:print('Newman guarded-six hooks already installed. No changes.');raise SystemExit(0)
if not o.apply:print('Preview: connect Newman guarded-six adapter and owned-state review; no changes.');raise SystemExit(0)
folder=ROOT/'logs/newman'/('guarded6-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
for path,raw in zip(paths,old):(folder/(path.name+'.backup')).write_bytes(raw)
changed=[]
try:
 for path,before,after in zip(paths,old,new):
  if path.read_bytes()!=before:raise ValueError('Source changed during installation; no overwrite.')
  if before!=after:path.write_bytes(after);changed.append((path,before,after))
except Exception:
 for path,before,after in reversed(changed):
  if path.read_bytes()!=after:raise RuntimeError('Concurrent source edit prevents rollback; review backups: '+str(folder))
  path.write_bytes(before)
 raise
print('Newman guarded-six source hooks installed. Backups: '+str(folder)+'. No database writes.')
