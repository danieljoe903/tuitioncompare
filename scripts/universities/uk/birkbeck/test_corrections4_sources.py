"""Read-only pinned source and HTTP-fallback checks; no network or database mutations."""
from pathlib import Path
from datetime import date
from tempfile import TemporaryDirectory
from unittest.mock import patch
from types import SimpleNamespace
import requests
from django.conf import settings
from app.scraping.uk.birkbeck import core as B,corrections4 as C
from app.management.commands.import_birkbeck_corrections4 import source_check

def rejects(fn):
    try:fn()
    except (ValueError,requests.RequestException):return
    raise AssertionError('Invalid source accepted')
checks=0;root=Path(settings.BASE_DIR)/C.REL
for s in C.manifest().values():
    blob=C.capture(s);assert C.validate_source(s,blob);checks+=1
    price=('£'+format(int(float(s['amount'])),',')).encode();changed=blob.replace(price,('£'+str(int(float(s['amount']))+1)).encode());assert changed!=blob;rejects(lambda:C.validate_source(s,changed));checks+=1
    changed=blob.replace(s['application_route']['url'].encode(),b'https://invalid.example/changed');assert changed!=blob;rejects(lambda:C.validate_source(s,changed));checks+=1
    rejects(lambda:C.validate_source({**s,'academic_year':'2026/27'},blob));checks+=1
    for key,fn in [(s['identity_key'],lambda b:C.validate_identity(s,b)),(s['admissions_key'],lambda b:C.validate_admissions(s,b))]:
        data=(root/C.plan()['sources'][key]['html_file']).read_bytes();assert fn(data);checks+=1
    rejects(lambda:C.validate_identity(s,b'changed qualification specification'));checks+=1
    guide=(root/C.plan()['sources'][s['admissions_key']]['html_file']).read_bytes();bad=guide.replace(b'October 2027',b'October 2028');assert bad!=guide;rejects(lambda:C.validate_admissions(s,bad));checks+=1
s=C.manifest()['C_UK011_100'];src=C.plan()['sources'][s['redirect_key']]
with TemporaryDirectory() as t,patch.object(B,'today_local',return_value=date(2026,11,2)):
    folder=Path(t);path=root/src['html_file'];valid=lambda b:C.validate_source(s,b)
    for status in [403,429]:
        with patch('app.management.commands.import_birkbeck_corrections4.requests.get',side_effect=requests.HTTPError(response=SimpleNamespace(status_code=status))):
            receipt,day=source_check(src['url'],valid,path,src['sha256'],folder,True,expected_final_url=s['course_url']);assert receipt['final_url']==s['course_url'] and day.isoformat()==C.plan()['assessment_date'];checks+=1
    for status in [404,500]:
        with patch('app.management.commands.import_birkbeck_corrections4.requests.get',side_effect=requests.HTTPError(response=SimpleNamespace(status_code=status))):rejects(lambda:source_check(src['url'],valid,path,src['sha256'],folder,True,expected_final_url=s['course_url']));checks+=1
    response=SimpleNamespace(content=path.read_bytes(),url='https://www.bbk.ac.uk/courses/postgraduate/law',raise_for_status=lambda:None)
    with patch('app.management.commands.import_birkbeck_corrections4.requests.get',return_value=response):rejects(lambda:source_check(src['url'],valid,path,src['sha256'],folder,True,expected_final_url=s['course_url']));checks+=1
    response=SimpleNamespace(content=b'<h1>Changed identity</h1>',url=s['course_url'],raise_for_status=lambda:None)
    with patch('app.management.commands.import_birkbeck_corrections4.requests.get',return_value=response):rejects(lambda:source_check(src['url'],valid,path,src['sha256'],folder,True,expected_final_url=s['course_url']));checks+=1
    with patch.object(B,'today_local',return_value=date(2026,11,16)),patch('app.management.commands.import_birkbeck_corrections4.requests.get',side_effect=requests.Timeout()):rejects(lambda:source_check(src['url'],valid,path,src['sha256'],folder,True,expected_final_url=s['course_url']));checks+=1
print(f'PASS: {checks} exact award/fee/intake, specification, admissions, redirect and HTTP fallback checks. No database or network writes; changed content, wrong redirect, 404 and expired captures cannot use fallback.')
