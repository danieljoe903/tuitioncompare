"""Preview/install the ownership-normalization hook; no database access."""
import argparse,sys,types
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4];pkg=types.ModuleType('retirement_connector_only');pkg.__path__=[str(ROOT/'app/scraping/uk/bcu')];sys.modules[pkg.__name__]=pkg
from retirement_connector_only import retirement_connector as C
p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');o=p.parse_args();path=ROOT/'app/management/commands/import_bcu_january4.py';raw=path.read_bytes();new=C.patch(raw)
if new==raw:print('BCU retirement ownership hook already installed. No changes.');raise SystemExit(0)
if not o.apply:print('Preview: add one BCU owned retirement/recovery validation hook. No file or database changes.');raise SystemExit(0)
folder=ROOT/'logs/bcu'/('retirement-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);(folder/'import_bcu_january4.py').write_bytes(raw)
if path.read_bytes()!=raw:raise RuntimeError('Existing validator changed; no overwrite.')
path.write_bytes(new);print('BCU retirement ownership hook installed. Backup: '+str(folder)+'. No database writes.')
