"""Guarded integration of two additional reviewed postgraduate fee scopes."""
import argparse
import hashlib
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[4]
rules = {
    root / 'app/scraping/uk/bangor/calculation.py': {
        'sha': 'ba036b1f92dd19a0be4e5c2fba458fa974ece06fba4af579ddca237ecb54a28d',
        'edits': [
            ("PG_EXTRA_IDS={'C_UK008_13'}", "PG_EXTRA_IDS={'C_UK008_13','C_UK008_25','C_UK008_50'}"),
            ("Decimal('19000' if c.course_id in UG_IDS else '20500')", "Decimal('19000' if c.course_id in UG_IDS or c.course_id == 'C_UK008_50' else '20500')"),
            ("('19000.00' if c.course_id in UG_IDS else '20500.00')", "('19000.00' if c.course_id in UG_IDS or c.course_id == 'C_UK008_50' else '20500.00')"),
        ],
    },
    root / 'app/scraping/uk/bangor/commands/import_bangor_january_mbas.py': {
        'sha': 'ee0ea0c4a9a22ca6a6af3abe55979a19d57d527c69fb5a2ee8947968130cbd25',
        'edits': [("sorted(MBA_IDS|{'C_UK008_13'})", "sorted(MBA_IDS|{'C_UK008_13','C_UK008_25','C_UK008_50'})")],
    },
}
parser=argparse.ArgumentParser();parser.add_argument('--apply', action='store_true');args=parser.parse_args()
updates=[]
for path, rule in rules.items():
    raw=path.read_bytes();text=raw.decode('utf-8')
    if all(new in text for _,new in rule['edits']):
        continue
    if hashlib.sha256(raw).hexdigest()!=rule['sha']:
        raise SystemExit('File differs from reviewed version: '+str(path))
    for old,new in rule['edits']:
        if text.count(old)!=1: raise SystemExit('Expected code pattern missing: '+str(path))
        text=text.replace(old,new,1)
    updates.append((path,raw,text.encode('utf-8')))
print('Bangor comparison integration:', 'update' if updates else 'unchanged')
if args.apply and updates:
    backup=root/'script_backups'/('bangor-climate-heritage-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    for path,raw,_ in updates:
        target=backup/path.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    for path,_,replacement in updates:path.write_bytes(replacement)
    print('Applied. Backup:',backup)
else:
    print('No files changed.')
