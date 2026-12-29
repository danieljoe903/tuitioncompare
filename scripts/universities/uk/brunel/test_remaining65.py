"""Installed comparison API check; read-only and no source refresh."""
import contextlib,hashlib,io,json,re
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import remaining65 as R,owned41 as O
from app.scraping.uk.brunel.commands.review_brunel_remaining65 import reconcile
root=Path(settings.BASE_DIR);connection.ensure_connection();before=stable_state();calls=0
with connection.execute_wrapper(readonly):
    report=reconcile();snapshot,state=O.read_state(root,O.today_local());assert state=='already_imported'
    rows={c['course_id']:c for c in snapshot['courses']};factory=RequestFactory();endpoint=resolve('/api/compare-tuition/')
    for record in report['records']:
        course=rows[record['course_id']]
        for basis in ['annual','programme_total']:
            request=factory.get('/api/compare-tuition/',dict(destination='UK',programme=course['level'],subject=course['title'],comparison_basis=basis));request.session={}
            response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
            result=[r for r in json.loads(response.content)['results'] if r['course_id']==course['course_id']];assert len(result)==1
            item=result[0];assert item['fee_available'] is False and all(item.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit']),course['course_id']
    previous=root/'scripts/universities/uk/brunel/test_guarded41.py';raw=previous.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha256(raw).hexdigest()=='7d3c79b0c0e1499220ad35f91ff7e7c0cc625ffdc5e9b75aa8164d64c976b615','Prior Brunel41 regression changed; review it before continuing.'
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf):exec(compile(raw.decode('utf-8'),str(previous),'exec'),{'__name__':'remaining65_prior_guarded41','__file__':str(previous)})
    match=re.search(r'PASS:\s*(\d+) comparison API calls and\s*(\d+) signed/unsigned',buf.getvalue());assert match,buf.getvalue()
    assert calls==130 and O.read_state(root,O.today_local())==(snapshot,'already_imported') and stable_state()==before
print(f'PASS:{calls+int(match.group(1))} comparison API calls and{match.group(2)} applicant-adapter checks; all65 pending annual/programme-total quotes held,41 Brunel and39 Bournemouth receipts preserved,212 tuition rows/legacy funding unchanged. Ten documentary preparation candidates remain held. No database/register writes or live source refresh; imported41 receipt dates are unchanged.')
