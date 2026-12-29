"""Exact-anchor, backup-first BIMM availability connector. No database changes."""
import argparse,ast,shutil
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
MARKER='# BIMM current-intake availability v1'
INSERT='    '+MARKER+'\n    from app.scraping.uk.bimm.intake_availability import apply_results as bimm_apply_intake_status\n    results = bimm_apply_intake_status(results)\n\n'
def patch(original):
    crlf='\r\n' in original;text=original.replace('\r\n','\n')
    anchor='    results.sort(\n        key=lambda result: ('
    if MARKER in text:
        if text.count(INSERT)!=1:raise ValueError('Incomplete BIMM availability connector; refusing overwrite.')
        ast.parse(text);return original
    if '# BIMM course-country routing v1' not in text:raise ValueError('Existing BIMM country routing required first.')
    if text.count(anchor)!=1:raise ValueError('Expected one comparison sorting anchor.')
    text=text.replace(anchor,INSERT+anchor);ast.parse(text)
    return text.replace('\n','\r\n') if crlf else text
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');o=p.parse_args();path=ROOT/'app/views.py';blob=path.read_bytes();old=blob.decode('utf-8-sig');new=patch(old)
    if old==new:print('BIMM intake availability already connected; zero changes.')
    elif not o.apply:print('Preview: add BIMM comparison availability messages/filter. Use --apply.')
    else:
        folder=ROOT/'logs/bimm'/('intake53-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);shutil.copy2(path,folder/'views.py');path.write_bytes((b'\xef\xbb\xbf' if blob.startswith(b'\xef\xbb\xbf') else b'')+new.encode('utf-8'));print('BIMM intake availability connected. Backup: '+str(folder))
