"""Guarded extension of the existing Bangor comparison adapter."""
import argparse
import hashlib
from datetime import datetime, timezone
from pathlib import Path

root=Path(__file__).resolve().parents[4]
old_ids="'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24'"
new_ids=old_ids+",'C_UK008_45'"
old_ids="'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45'"
new_ids="'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45','C_UK008_36','C_UK008_37','C_UK008_66','C_UK008_67'"
rules={
 root/'app/scraping/uk/bangor/calculation.py':{'sha':'230284fbff095d889e58d2c03315668b67a7b8966c36add6ce999ea651448ee4','edits':[("PG_EXTRA_IDS={"+old_ids+"}","PG_EXTRA_IDS={"+new_ids+"}")]},
 root/'app/scraping/uk/bangor/commands/import_bangor_january_mbas.py':{'sha':'f3e675b6b01f15cf92649f3daf75b163e6ef7961dc4e5c500cca9d415c34b222','edits':[("sorted(MBA_IDS|{"+old_ids+"})","sorted(MBA_IDS|{"+new_ids+"})")]},
}
parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');args=parser.parse_args()
updates=[]
for path,rule in rules.items():
 raw=path.read_bytes();text=raw.decode('utf-8')
 if all(new in text for _,new in rule['edits']):continue
 if hashlib.sha256(raw).hexdigest()!=rule['sha']:raise SystemExit('File differs from reviewed version: '+str(path))
 for old,new in rule['edits']:
  if text.count(old)!=1:raise SystemExit('Expected code pattern missing: '+str(path))
  text=text.replace(old,new,1)
 updates.append((path,raw,text.encode('utf-8')))
print('Bangor comparison integration:', 'update' if updates else 'unchanged')
if args.apply and updates:
 backup=root/'script_backups'/('bangor-four-computing-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
 for path,raw,_ in updates:
  target=backup/path.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 for path,_,replacement in updates:path.write_bytes(replacement)
 print('Applied. Backup:',backup)
else:print('No files changed.')
