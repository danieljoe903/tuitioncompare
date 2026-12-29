"""Change only the Bath Spa policy message; preserve earlier comparison branches."""
import argparse,ast
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4];MARK='# Bath Spa confirmed policy scopes v1'
def patch(text):
    if MARK in text:return text
    text=text.replace('\r\n','\n').replace('\r','\n')
    old='            scholarship_info = "Bath Spa scholarship eligibility and cohort scope are under review. Visit the scholarship page; no legacy deduction applied."'
    new='            '+MARK+'\n            scholarship_info = "Confirmed Bath Spa first-year IRO tuition reduction deducted." if discount > 0 else "Bath Spa IRO eligibility and exact first-year tuition-reduction confirmation required. Visit the scholarship page."'
    if text.count(old)!=1:raise ValueError('Expected one Bath Spa fee-only message; no files changed.')
    updated=text.replace(old,new,1);ast.parse(updated);return updated
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');o=p.parse_args();path=ROOT/'app/views.py';raw=path.read_bytes();old=raw.decode('utf-8-sig');new=patch(old)
    print('Bath Spa policy message integration:','unchanged' if new==old else 'update')
    if o.apply and new!=old:
        backup=ROOT/'script_backups'/('bath-spa-policy-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))/'app/views.py';backup.parent.mkdir(parents=True);backup.write_bytes(raw);path.write_text(new,encoding='utf-8');print('Applied. Backup:',backup)
    else:print('No files changed.')
