"""Insert a guarded, metadata-backed restriction branch without changing other fee scopes."""
import argparse
import ast
from pathlib import Path
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[4]
path=root/'app/scraping/uk/bangor/calculation.py'
old='def fee_error(tuition,source):\n'
new='''def fee_error(tuition,source):
 # Bangor Social Work INTL restriction v1
 if tuition.course.course_id=='C_UK008_69' and tuition.residency=='INTL':
  raw=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
  restriction=raw.get('bangor_social_work_international_restriction_v1')
  if isinstance(restriction,dict) and restriction.get('restricted') is True and restriction.get('fee_status')=='INTL' and restriction.get('source_url')=='https://www.bangor.ac.uk/courses/postgraduate-taught/social-work-ma':
   return 'Bangor states that MA Social Work does not accept applications from international students. No international tuition comparison, scholarship deduction or deposit estimate is available for this course.'
'''
parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');o=parser.parse_args()
raw=path.read_bytes();text=raw.decode('utf-8');ast.parse(text)
if new in text:
 print('Social Work comparison integration: unchanged');raise SystemExit(0)
if 'Bangor Social Work INTL restriction v1' in text:raise SystemExit('A different restriction branch already exists; inspect first.')
if text.count(old)!=1 or "OWNER='bangor_jan27_v1'" not in text:raise SystemExit('Expected Bangor calculator pattern missing; no files changed.')
updated=text.replace(old,new,1);compile(updated,str(path),'exec')
print('Social Work comparison integration: update')
if o.apply:
 backup=root/'script_backups'/('bangor-social-work-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))/'app/scraping/uk/bangor/calculation.py';backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(raw);path.write_text(updated,encoding='utf-8');print('Applied. Backup:',backup)
else:print('Preview only. No files changed.')
