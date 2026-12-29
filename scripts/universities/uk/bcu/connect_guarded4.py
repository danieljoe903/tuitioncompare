"""Reversible, BCU-only comparison integration; no database access."""
import argparse,importlib.util,sys,types
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
# Load the small connector without Django setup or importing project models.
package=types.ModuleType('bcu_connector');package.__path__=[str(ROOT/'app/scraping/uk/bcu')];sys.modules['bcu_connector']=package
spec=importlib.util.spec_from_file_location('bcu_connector.guarded_connector',ROOT/'app/scraping/uk/bcu/guarded_connector.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');o=p.parse_args()
path=ROOT/'app/views.py';raw=path.read_bytes();original=raw.decode('utf-8');wanted=C.patch_text(original).encode('utf-8')
if wanted==raw:print('BCU guarded January4 integration already installed. No changes.');sys.exit(0)
if not o.apply:print('Preview: replace only the initial BCU hold with the guarded four-route adapter. No changes.');sys.exit(0)
folder=ROOT/'logs/bcu'/('guarded4-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);backup=folder/'views.py';backup.write_bytes(raw)
if path.read_bytes()!=raw:raise RuntimeError('View changed during preparation; no overwrite.')
path.write_bytes(wanted)
print('BCU guarded January4 adapter installed. Original view backup: '+str(backup)+'. No database writes. Other BCU routes remain held.')
