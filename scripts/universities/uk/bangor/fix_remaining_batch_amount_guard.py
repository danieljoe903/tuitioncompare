"""Compare the reviewed fee numerically, preserving all other checks."""
import argparse,ast
from pathlib import Path
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[4];p=root/'app/scraping/uk/bangor/calculation.py'
a=argparse.ArgumentParser();a.add_argument('--apply',action='store_true');o=a.parse_args()
raw=p.read_bytes();s=raw.decode('utf-8-sig');ast.parse(s)
old='str(tuition.tuition_fee)==expected';new='Decimal(str(tuition.tuition_fee))==Decimal(expected)'
if 'Bangor remaining bulk fee guard v1' not in s:raise SystemExit('Bulk guard not installed. Run the bulk connector first; no files changed.')
if new in s and old not in s:print('Bulk numeric guard: unchanged');raise SystemExit(0)
if s.count(old)!=1:raise SystemExit('Unexpected guard version; no files changed.')
u=s.replace(old,new,1);compile(u,str(p),'exec');print('Bulk numeric guard: update')
if o.apply:
 b=root/'script_backups'/('bangor-bulk-numeric-fix-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))/'calculation.py';b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(raw);p.write_text(u,encoding='utf-8');print('Applied. Backup:',b)
else:print('Preview only. No files changed.')
