"""Guarded extension of the existing Bangor comparison adapter."""
import argparse
import hashlib
from datetime import datetime, timezone
from pathlib import Path

root=Path(__file__).resolve().parents[4]
old_ids="'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24'"
new_ids=old_ids+",'C_UK008_45'"
old_duration="('3 Years' if c.course_id in UG_IDS else '1 Year')"
new_duration="('3 Years' if c.course_id in UG_IDS else ('1 to 3 Years' if c.course_id == 'C_UK008_45' else '1 Year'))"
old_metadata='def fee_metadata(source,raw):\n'
new_metadata="""def fee_metadata(source,raw):
 if raw.get('duration_evidence')=='published_range_with_general_january_note':
  return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='January 2027 MBA subject-band annual fee. Course page gives 1–3 years across full-time and part-time; the general January page says one year. Confirm the exact full-time duration with Bangor.',duration_verified=False,published_duration='1–3 years across study modes; January full-time duration to be confirmed')
"""
rules={
 root/'app/scraping/uk/bangor/calculation.py':{'sha':'159c39874f1284f5e43f33aa6b9d0ca14672553bd61662245621c37e6822336a','edits':[("PG_EXTRA_IDS={"+old_ids+"}","PG_EXTRA_IDS={"+new_ids+"}"),(old_duration,new_duration),(old_metadata,new_metadata)]},
 root/'app/scraping/uk/bangor/commands/import_bangor_january_mbas.py':{'sha':'f9aa4dcc94bdb00620612dd0965e67e34b17c92264d81c305d03b4366ec06863','edits':[("sorted(MBA_IDS|{"+old_ids+"})","sorted(MBA_IDS|{"+new_ids+"})")]},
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
 backup=root/'script_backups'/('bangor-environmental-mba-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
 for path,raw,_ in updates:
  target=backup/path.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 for path,_,replacement in updates:path.write_bytes(replacement)
 print('Applied. Backup:',backup)
else:print('No files changed.')
