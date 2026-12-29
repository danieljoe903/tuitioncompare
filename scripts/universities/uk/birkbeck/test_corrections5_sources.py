"""Read-only source/HTTP guard checks. Run through manage.py shell; no network calls."""
import copy,hashlib,tempfile
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from datetime import date,timedelta
import requests
from django.conf import settings
from app.scraping.uk.birkbeck import core as B,corrections5 as C
from app.management.commands.import_birkbeck_corrections5 import source_check

def rejects(fn):
    try:fn()
    except (ValueError,requests.RequestException):return
    raise AssertionError('Invalid evidence accepted')
checks=0
for s in C.manifest().values():
    blob=C.capture(s);assert C.validate_source(s,blob);checks+=1
    amount=format(int(float(s['amount'])),',').encode()
    # Change only the selected international amount; home/other award prices cannot replace it.
    prefix=(('Full-time' if s['study_mode']=='full_time' else 'Part-time')+' international students:').encode()
    # HTML has tags between label and number: constrain mutation to the exact selected fee block.
    from app.scraping.uk.birkbeck.source_parser import section
    html=blob.decode('utf-8');block=section(html,'fees');index=block.find(s['fee_heading'])
    # Visible headings may encode punctuation; use the known selected international amount globally.
    bad=blob.replace(('£'+amount.decode()).encode(),('£'+str(int(float(s['amount']))+1)).encode())
    assert bad!=blob
    rejects(lambda:C.validate_source(s,bad));checks+=1
    bad=blob.replace(s['application_route']['url'].encode(),b'https://invalid.example/changed-route');assert bad!=blob
    rejects(lambda:C.validate_source(s,bad));checks+=1
    rejects(lambda:C.validate_source({**s,'academic_year':'2025/26'},blob));checks+=1
root=Path(settings.BASE_DIR)/C.REL;src=C.plan()['sources']['international--entry-requirements'];blob=(root/src['html_file']).read_bytes();assert C.validate_deadlines(blob);checks+=1
rejects(lambda:C.validate_deadlines(blob.replace(b'9 November 2026',b'8 November 2026')));checks+=1
src=C.plan()['sources']['spec-1'];blob=(root/src['html_file']).read_bytes();assert C.validate_identity(blob);checks+=1
rejects(lambda:C.validate_identity(blob+b'changed'));checks+=1
s=next(iter(C.manifest().values()));path=root/s['source_file'];old=B.today_local
with tempfile.TemporaryDirectory() as temp,patch.object(B,'today_local',return_value=date(2026,11,1)):
    folder=Path(temp)
    def http_error(status):return requests.HTTPError(response=SimpleNamespace(status_code=status))
    for status in [403,429]:
        with patch('app.management.commands.import_birkbeck_corrections5.requests.get',side_effect=http_error(status)):
            r,d=source_check(s['course_url'],lambda b:C.validate_source(s,b),path,s['source_sha256'],folder,True);assert r['method']=='reviewed_capture_after_http_failure' and d.isoformat()==C.plan()['assessment_date'];checks+=1
    for status in [404,500]:
        with patch('app.management.commands.import_birkbeck_corrections5.requests.get',side_effect=http_error(status)):
            rejects(lambda:source_check(s['course_url'],lambda b:C.validate_source(s,b),path,s['source_sha256'],folder,True));checks+=1
    response=SimpleNamespace(content=b'<h1>Changed identity</h1>',raise_for_status=lambda:None)
    with patch('app.management.commands.import_birkbeck_corrections5.requests.get',return_value=response):
        rejects(lambda:source_check(s['course_url'],lambda b:C.validate_source(s,b),path,s['source_sha256'],folder,True));checks+=1
    with patch.object(B,'today_local',return_value=date(2026,11,15)),patch('app.management.commands.import_birkbeck_corrections5.requests.get',side_effect=requests.Timeout()):
        rejects(lambda:source_check(s['course_url'],lambda b:C.validate_source(s,b),path,s['source_sha256'],folder,True));checks+=1
print(f'PASS: {checks} exact source/identity/deadline and HTTP fallback checks; no database or network writes. Reviewed captures never bypass changed content, 404, deadline or expiry.')
