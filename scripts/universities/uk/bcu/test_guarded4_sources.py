"""Read-only source retrieval/connector guards; manage.py shell, no live HTTP."""
import copy,tempfile
from datetime import date
from pathlib import Path
from unittest.mock import patch
import requests
from django.conf import settings
from django.db import connection
from django.core.management import call_command
from django.core.management.base import CommandError
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
from app.management.commands.import_bcu_january4 import source_check
from app.scraping.uk.bcu import guarded4 as G,january4 as J
from app.scraping.uk.bcu.guarded_connector import patch_text,BLOCK
from app.scraping.uk.bcu.quote_hold import BLOCK as OLD
before=stable_state();r,_=G.review();s=r['records'][0];src=r['sources'][s['source_key']];raw=(Path(settings.BASE_DIR)/J.REL/src['file']).read_bytes();checks=0

def response(status=200,blob=raw,url=src['url']):
    x=requests.Response();x.status_code=status;x._content=blob;x.url=url;return x

def rejected(fn):
    global checks
    try:fn()
    except (ValueError,requests.RequestException,CommandError):checks+=1
    else:raise AssertionError('Expected a source/import guard to reject this case.')
with connection.execute_wrapper(readonly),tempfile.TemporaryDirectory() as td,patch.object(G,'today_local',return_value=date(2026,11,3)):
    folder=Path(td)
    with patch('requests.get',return_value=response()):
        _,ev=source_check(s['source_key'],src,s,folder,False);assert ev['method']=='live_http_validated';checks+=1
    with patch('requests.get',return_value=response(403)):
        rejected(lambda:source_check(s['source_key'],src,s,folder,False))
        _,ev=source_check(s['source_key'],src,s,folder,True);assert ev['method']=='reviewed_capture_after_http_failure' and ev['checked_on']=='2026-11-03';checks+=1
    for bad in [response(404),response(blob=raw.replace(b'18,970',b'18,971')),response(blob=raw.replace(b'Jan 2027',b'Sep 2027')),response(url='https://www.bcu.ac.uk/changed')]:
        with patch('requests.get',return_value=bad):rejected(lambda:source_check(s['source_key'],src,s,folder,True))
    key=r['application_dates_source_key'];policy=r['sources'][key];praw=(Path(settings.BASE_DIR)/J.REL/policy['file']).read_bytes()
    with patch('requests.get',return_value=response(blob=praw+b'<p>Application deadlines changed</p>',url=policy['url'])):rejected(lambda:source_check(key,policy,None,folder,True))
    with patch.object(G,'today_local',return_value=date(2026,11,18)),patch('requests.get',return_value=response(403)):rejected(lambda:source_check(s['source_key'],src,s,folder,True))
    # Missing consent rejects apply before any HTTP/SQL mutation.
    rejected(lambda:call_command('import_bcu_january4',apply=True))
    # Exact source-byte preservation for LF, CRLF and already-connected views.
    for newline in ['\n','\r\n']:
        original=('def compare_tuition():\n'+OLD+'        pass\n').replace('\n',newline);out=patch_text(original);assert out.replace(BLOCK.replace('\n',newline),OLD.replace('\n',newline),1)==original;assert patch_text(out)==out;checks+=1
    rejected(lambda:patch_text('def compare_tuition():\n    pass\n'))
    # The public parser must reject duplicate hidden identifiers even if the final value matches.
    field=s['application_form']['hidden_fields']['mcr'];needle=('name="mcr"').encode()
    assert needle in raw
    bad=raw.replace(needle,('name="mcr" value="'+field+'"><input name="mcr"').encode())
    rejected(lambda:J.validate_course(s,bad))
assert stable_state()==before
print(f'PASS: {checks} guarded source/connector checks; reviewed fallback cannot bypass changed price, intake, policy, redirect, 404 or expiry; explicit intake approval required, Windows CRLF preserved and duplicate application IDs rejected. No database writes or live requests.')
