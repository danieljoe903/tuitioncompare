"""Backed-up exact-anchor country routing connector; idempotent and CRLF-safe."""
import argparse,ast,shutil
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
MARKER='# BIMM course-country routing v1'
def patch(original):
    crlf='\r\n' in original;text=original.replace('\r\n','\n')
    if MARKER in text:ast.parse(text);return original
    def rep(old,new):
        nonlocal text
        if text.count(old)!=1:raise ValueError('Expected one country-routing anchor: '+old)
        text=text.replace(old,new)
    rep('    comparison_basis = request.GET.get("comparison_basis", "annual").strip()', '    '+MARKER+'\n    from app.scraping.uk.bimm.remaining47 import country_query as bimm_country_query, country_for as bimm_country_for\n    comparison_basis = request.GET.get("comparison_basis", "annual").strip()')
    rep('        "IRELAND": "IE",\n        "IE": "IE",','        "IRELAND": "IE",\n        "IE": "IE",\n        "GERMANY": "DE",\n        "DE": "DE",')
    rep('        .filter(\n            university__country=country,\n            is_active=True,','        .filter(\n            bimm_country_query(country),\n            is_active=True,')
    rep('        bimm = country == "UK" and university_id == "UK010"','        bimm = university_id == "UK010"\n        if bimm and bimm_country_for(course) != country:\n            continue')
    rep('        def unavailable(reason):','        if bimm:\n            base.update(delivery_country=bimm_country_for(course), parent_university_country=university.country, delivery_country_status="Recorded campus routing; exact course and fee verification remain separate.")\n\n        def unavailable(reason):')
    rep('                "currency": university.currency,','                "currency": None if bimm and country != "UK" else university.currency,')
    ast.parse(text);return text.replace('\n','\r\n') if crlf else text
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');o=parser.parse_args();p=ROOT/'app/views.py';blob=p.read_bytes();old=blob.decode('utf-8-sig');new=patch(old)
    if new==old:print('Remaining-47 country routing already connected.')
    elif not o.apply:print('Preview: country routing connector would change views.py; use --apply.')
    else:
        folder=ROOT/'logs/bimm'/('country-routing-backup-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);shutil.copy2(p,folder/'views.py');p.write_bytes((b'\xef\xbb\xbf' if blob.startswith(b'\xef\xbb\xbf') else b'')+new.encode('utf-8'));print('BIMM course-country routing connected; backup: '+str(folder))
