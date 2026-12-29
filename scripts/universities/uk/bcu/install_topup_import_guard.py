"""Preview/install source guard with original-file backup; never runs an import."""
import argparse,importlib.util
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('topup_guard_connector',ROOT/'app/topup_guard_connector.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');o=p.parse_args()
f=ROOT/'app/management/commands/import_topup.py';raw=f.read_bytes();new=C.patch(raw)
if new==raw:print('Top-up/MRes guard already installed. No changes.');raise SystemExit(0)
if not o.apply:print('Preview: guard all four CSV datasets before legacy writes and support UTF-8 BOM readers. No changes.');raise SystemExit(0)
folder=ROOT/'logs/bcu'/('topup-import-guard-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);backup=folder/'import_topup.py';backup.write_bytes(raw)
if f.read_bytes()!=raw:raise RuntimeError('Importer changed during preparation; no overwrite.')
f.write_bytes(new)
print('Top-up/MRes source guard installed. Backup: '+str(backup)+'. No import or database writes.')
