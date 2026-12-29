"""Install exact backed-up source hooks; does not import or write to a database."""
import argparse
import json
import sys
from datetime import datetime,timezone
from pathlib import Path
roots=list(Path(__file__).resolve().parents)+[Path.cwd(),*Path.cwd().parents]
root=next((p for p in roots if (p/'manage.py').is_file() and (p/'app').is_dir()),None)
if root is None:raise RuntimeError('Run from the Academy project containing manage.py.')
sys.path.insert(0,str(root))
from app.scraping.uk.brunel import import10_connector as C
parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');args=parser.parse_args()
folder=root/'logs/brunel'/('guarded10-connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
result=C.install(root,folder,args.apply)
if args.apply:folder.mkdir(parents=True,exist_ok=True);(folder/'installation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2));print('No import or database writes.')
