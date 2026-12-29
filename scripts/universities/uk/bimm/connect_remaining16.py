"""Connect the extended BIMM comparison manifest without replacing other university logic."""
import ast,argparse,os
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
OLD='from app.scraping.uk.bimm.core import manifest as bimm_manifest'
NEW='from app.scraping.uk.bimm.core import comparison_manifest as bimm_manifest'
def patch(text):
    if NEW in text:
        if OLD in text:raise ValueError('Ambiguous duplicate BIMM selection import.')
        ast.parse(text);return text
    if text.count(OLD)!=1:raise ValueError('Expected one existing BIMM guard selection import; no views.py changes.')
    text=text.replace(OLD,NEW,1);ast.parse(text);return text
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');o=p.parse_args();f=ROOT/'app/views.py';raw=f.read_bytes();before=raw.decode('utf-8-sig');after=patch(before)
    if before==after:print('Remaining-16 comparison selection already connected; zero changes.')
    elif not o.apply:print('Remaining-16 comparison connector preview passed; no changes.')
    else:
        folder=ROOT/'logs/bimm'/('remaining16-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);(folder/'views.py').write_bytes(raw);tmp=f.with_name('views.py.bimm16-tmp');tmp.write_bytes((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+after.encode('utf-8'));os.replace(tmp,f);print('Remaining-16 selection connected; original views.py backed up to '+str(folder))
