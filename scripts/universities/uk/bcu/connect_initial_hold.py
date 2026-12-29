"""Install only the BCU quote hold, preserving original source and DB values."""
import argparse,hashlib,importlib.util,json,os
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
p=ROOT/'app/scraping/uk/bcu/quote_hold.py';spec=importlib.util.spec_from_file_location('bcu_quote_hold',p);Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
def install(root,apply=False):
    root=Path(root);p=root/'app/views.py';blob=p.read_bytes();old=blob.decode('utf-8');new=Q.patch_text(old)
    if new==old:return 'BCU initial quote hold already connected; zero file changes. No database writes.'
    if not apply:return 'Preview passed: only BCU unverified quotes will be held; no files or database rows changed. Use --apply to install.'
    folder=root/'logs/bcu'/('initial-hold-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);(folder/'views.py').write_bytes(blob)
    temp=p.with_name('views.py.bcu-initial-tmp');out=new.encode('utf-8');created=False
    try:
        with temp.open('xb') as h:created=True;h.write(out);h.flush();os.fsync(h.fileno())
        if p.read_bytes()!=blob:raise ValueError('Comparison view changed during installation; no overwrite.')
        os.replace(temp,p)
    finally:
        if created:temp.unlink(missing_ok=True)
    (folder/'installation.json').write_text(json.dumps({'scope':'BCU only; initial unverified quote hold','original_sha256':hashlib.sha256(blob).hexdigest(),'installed_sha256':hashlib.sha256(out).hexdigest(),'backup':str(folder/'views.py'),'database_changes':False},indent=2)+'\n',encoding='utf-8')
    return 'BCU quote hold installed. Original view backup: '+str(folder/'views.py')+'. No database writes.'
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');args=parser.parse_args();print(install(ROOT,args.apply))
