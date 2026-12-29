"""Install three exact source hooks with backups; no database access."""
import argparse,os,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from app.scraping.uk.brunel.import41_connector import changes

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');args=parser.parse_args();items=changes(ROOT)
    if not items:print('Brunel41 source hooks already installed. No changes.');return
    if not args.apply:print('Preview: install Brunel41 comparison and ownership hooks. No changes.');return
    folder=ROOT/'logs/brunel'/('import41-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
    for path,old,new in items:
        target=folder/path.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(old)
    done=[]
    try:
        for path,old,new in items:
            if path.read_bytes()!=old:raise ValueError('Source changed during installation; no overwrite.')
            temp=path.with_name(path.name+'.brunel41.tmp');temp.write_bytes(new);os.replace(temp,path);done.append((path,old,new))
    except Exception:
        for path,old,new in reversed(done):
            if path.read_bytes()==new:path.write_bytes(old)
        raise
    print('Brunel41 source hooks installed. Backups: '+str(folder)+'. No database writes.')
if __name__=='__main__':main()
