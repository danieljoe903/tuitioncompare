"""Safely extend the installed Bangor adapter and prevent old imports shrinking scope."""
import argparse
import hashlib
import shutil
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[4]
paths = {
    root / 'app/scraping/uk/bangor/calculation.py': ('c7cbd2aa471ac913797aa4b634627c5cd4d3abbc36655853618e6fb1489702e6', "IDS=UG_IDS|MBA_IDS", "PG_EXTRA_IDS={'C_UK008_13'}\nIDS=UG_IDS|MBA_IDS|PG_EXTRA_IDS"),
    root / 'app/scraping/uk/bangor/commands/import_bangor_january_mbas.py': ('046289678bcd572e8d2e0b5447300f7b7dbd5ae4bb818b411ecc664c445418f0', "def pg_rule():\n r=ug_rule();r['conditions']={'course_id':sorted(MBA_IDS),'fee_status':['INTL']};return r", "def pg_rule():\n r=ug_rule();r['conditions']={'course_id':sorted(MBA_IDS|{'C_UK008_13'}),'fee_status':['INTL']};return r"),
}
parser=argparse.ArgumentParser()
parser.add_argument('--apply', action='store_true')
args=parser.parse_args()
updates=[]
for path,(expected,old,new) in paths.items():
    raw=path.read_bytes(); text=raw.decode('utf-8')
    if new in text:
        continue
    if hashlib.sha256(raw).hexdigest()!=expected or text.count(old)!=1:
        raise SystemExit('File differs from reviewed version: '+str(path))
    updates.append((path,raw,text.replace(old,new,1).encode('utf-8')))
print('Bangor comparison integration:', 'update' if updates else 'unchanged')
if args.apply and updates:
    backup=root/'script_backups'/('bangor-banking-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    for path,raw,_ in updates:
        target=backup/path.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    for path,_,replacement in updates:
        path.write_bytes(replacement)
    print('Applied. Backup:',backup)
else:
    print('No files changed.')
