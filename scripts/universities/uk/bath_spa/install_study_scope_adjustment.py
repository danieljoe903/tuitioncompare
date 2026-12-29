"""Back up and install reviewed integrations; reject unexpected local edits."""
import argparse,hashlib,json,datetime,ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');args=p.parse_args()
base=ROOT/'data/universities/uk/bath_spa/study-integration';checks=json.loads((base/'checksums.json').read_text());todo=[]
for name,spec in checks.items():
 target=ROOT/'app/scraping/uk/bath_spa'/name;raw=target.read_bytes();text=raw.decode('utf-8-sig').replace('\r\n','\n');sha=hashlib.sha256(text.encode()).hexdigest();replacement=(base/name).read_text(encoding='utf-8')
 if hashlib.sha256(replacement.encode()).hexdigest()!=spec['after_sha256']:raise SystemExit('Packaged integration checksum mismatch: '+name)
 if sha not in [spec['before_sha256'],spec['after_sha256']]:raise SystemExit('Current '+name+' differs from the confirmed 55-course package. No files changed. Share this file for a compatible patch.')
 todo.append((target,raw,replacement,sha!=spec['after_sha256']))
def patch_views(text):
    marker='# Bath Spa study scope messages v1'
    if marker in text:return text
    old='            scholarship_info = "Confirmed Bath Spa first-year IRO tuition reduction deducted." if discount > 0 else "Bath Spa IRO eligibility and exact first-year tuition-reduction confirmation required. Visit the scholarship page."'
    if text.count(old)!=1:raise SystemExit('Expected one prior Bath Spa scholarship message in app/views.py. No files changed.')
    new='            '+marker+'\n            from app.scraping.uk.bath_spa.calculation import scholarship_message as bath_spa_message\n            scholarship_info = bath_spa_message(course.course_id, discount)'
    text=text.replace(old,new,1);ast.parse(text);return text
views=ROOT/'app/views.py';raw=views.read_bytes();old=raw.decode('utf-8-sig').replace('\r\n','\n');new=patch_views(old);todo.append((views,raw,new,new!=old))
print('Integration files requiring changes:',sum(x[-1] for x in todo))
if args.apply:
 stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');backup=ROOT/'logs/bath_spa'/('study-scope-integration-backup-'+stamp);backup.mkdir(parents=True)
 for target,raw,replacement,changed in todo:
  if changed:(backup/(('views-' if target.name=='views.py' else '')+target.name)).write_bytes(raw);target.write_text(replacement,encoding='utf-8')
 print('Applied; prior bytes backed up in',backup)
else:print('Preview only; use --apply to install. No database writes.')
