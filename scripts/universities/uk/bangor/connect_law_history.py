"""Safely expand Bangor course and postgraduate rule scopes."""
import argparse
import hashlib
from datetime import datetime, timezone
from pathlib import Path

root=Path(__file__).resolve().parents[4]
rules={
 root/'app/scraping/uk/bangor/calculation.py': {
  'sha':'935cee126e29f66f0e18b27919056a218b04afd590ce6dd7060971592ba45237',
  'edits':[
   ("PG_EXTRA_IDS={'C_UK008_13','C_UK008_25','C_UK008_50'}", "PG_EXTRA_IDS={'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49'}"),
   ("c.course_id == 'C_UK008_50'", "c.course_id in {'C_UK008_50','C_UK008_46','C_UK008_49'}"),
   ("return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='January 2027 international annual tuition; later years may change.',duration_verified=True,published_duration='3 years' if raw.get('course_kind')=='undergraduate_taught' else '1 year full-time')", "return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='January 2027 international annual tuition; later years may change.' + (' One-year duration is from the general January intake statement; confirm with Bangor.' if raw.get('duration_evidence')=='general_january_statement' else ''),duration_verified=raw.get('duration_evidence')!='general_january_statement',published_duration=('1 year (general January intake statement)' if raw.get('duration_evidence')=='general_january_statement' else ('3 years' if raw.get('course_kind')=='undergraduate_taught' else '1 year full-time')))")],
 },
 root/'app/scraping/uk/bangor/commands/import_bangor_january_mbas.py': {
  'sha':'7b9f0c11c9853e0180edfa5435696e98057623ec41bb7c8637aa7ea80b48b718',
  'edits':[("sorted(MBA_IDS|{'C_UK008_13','C_UK008_25','C_UK008_50'})", "sorted(MBA_IDS|{'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49'})")],
 },
}
parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');args=parser.parse_args()
updates=[]
for path,rule in rules.items():
 raw=path.read_bytes();text=raw.decode('utf-8')
 if all(new in text for _,new in rule['edits']):continue
 if hashlib.sha256(raw).hexdigest()!=rule['sha']:raise SystemExit('File differs from reviewed version: '+str(path))
 for old,new in rule['edits']:
  expected=2 if old=="c.course_id == 'C_UK008_50'" else 1
  if text.count(old)!=expected:raise SystemExit('Expected code pattern missing: '+str(path))
  text=text.replace(old,new)
 updates.append((path,raw,text.encode('utf-8')))
print('Bangor comparison integration:', 'update' if updates else 'unchanged')
if args.apply and updates:
 backup=root/'script_backups'/('bangor-law-history-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
 for path,raw,_ in updates:
  target=backup/path.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 for path,_,replacement in updates:path.write_bytes(replacement)
 print('Applied. Backup:',backup)
else:print('No files changed.')
