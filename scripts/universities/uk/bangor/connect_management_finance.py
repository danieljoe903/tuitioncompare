"""Extend the reviewed Bangor adapter and preserve existing postgraduate scope."""
import argparse
import hashlib
from datetime import datetime, timezone
from pathlib import Path

root=Path(__file__).resolve().parents[4]
rules={
 root/'app/scraping/uk/bangor/calculation.py': (
  '75125e853a0efd9eadb9ed997ec21666842e18877fb69bfd3c0c469e5eea5762',
  "PG_EXTRA_IDS={'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49'}",
  "PG_EXTRA_IDS={'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24'}"),
 root/'app/scraping/uk/bangor/commands/import_bangor_january_mbas.py': (
  'e4b30efddfb59c8db7385ac3055ec3c11de8839f382b7d389cc53920aafe4e4b',
  "sorted(MBA_IDS|{'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49'})",
  "sorted(MBA_IDS|{'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24'})"),
}
parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');args=parser.parse_args()
updates=[]
for path,(expected,old,new) in rules.items():
 raw=path.read_bytes();text=raw.decode('utf-8')
 if new in text:continue
 if hashlib.sha256(raw).hexdigest()!=expected or text.count(old)!=1:
  raise SystemExit('File differs from reviewed version: '+str(path))
 updates.append((path,raw,text.replace(old,new,1).encode('utf-8')))
print('Bangor comparison integration:', 'update' if updates else 'unchanged')
if args.apply and updates:
 backup=root/'script_backups'/('bangor-management-finance-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
 for path,raw,_ in updates:
  target=backup/path.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 for path,_,replacement in updates:path.write_bytes(replacement)
 print('Applied. Backup:',backup)
else:print('No files changed.')
