"""Preview/install the Brunel hold only; no database access."""
import argparse,importlib,sys,types
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from app.scraping.uk.brunel.connector import patch
p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');args=p.parse_args();path=ROOT/'app/views.py';old=path.read_bytes();new=patch(old)
if old==new:print('Brunel initial quote hold already installed. No changes.');raise SystemExit(0)
if not args.apply:print('Preview: add the Brunel initial quote hold; preserve all previous adapters. No changes.');raise SystemExit(0)
folder=ROOT/'logs/brunel'/('initial-hold-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);(folder/'views.py').write_bytes(old)
if path.read_bytes()!=old:raise RuntimeError('Comparison source changed; no overwrite.')
path.write_bytes(new);print('Brunel quote hold installed. Backup: '+str(folder/'views.py')+'. No database writes.')
