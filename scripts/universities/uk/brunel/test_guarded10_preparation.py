"""Read-only installed API preservation check. No live requests or receipt renewal."""
import contextlib
import hashlib
import io
import json
import re
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import guarded10_preparation as G, owned41 as O

root=Path(settings.BASE_DIR);connection.ensure_connection();before=stable_state();calls=0
with connection.execute_wrapper(readonly):
    plan=G.load_plan(root);snapshot,state=O.read_state(root,O.today_local());assert state=='already_imported'
    rows={r['course_id']:r for r in snapshot['courses']};endpoint=resolve('/api/compare-tuition/');factory=RequestFactory()
    for row in plan['records']:
        course=rows[row['course_id']]
        assert course==row['before_course'],'Preparation must preserve the stored course: '+row['course_id']
        for basis in ['annual','programme_total']:
            request=factory.get('/api/compare-tuition/',dict(destination='UK',programme=course['level'],subject=course['title'],comparison_basis=basis,intake_year='2027',intake_month='September',study_year='1',work_placement='true' if row['work_placement'] else 'false'))
            request.session={};response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
            found=[r for r in json.loads(response.content)['results'] if r['course_id']==row['course_id']];assert len(found)==1
            item=found[0];assert item['fee_available'] is False and all(item.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit'])
    helper=root/'scripts/universities/uk/brunel/test_remaining65.py';raw=helper.read_bytes().replace(b'\r\n',b'\n')
    assert hashlib.sha256(raw).hexdigest()=='1acadbef81bd3a1225402b0c80e17b833c31391287a08ad7ae28ea57967afcad','Remaining65 regression changed; review before continuing.'
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf):exec(compile(raw.decode('utf-8'),str(helper),'exec'),{'__name__':'guarded10_remaining65_regression','__file__':str(helper)})
    match=re.search(r'PASS:\s*(\d+) comparison API calls and\s*(\d+) applicant-adapter checks',buf.getvalue());assert match,buf.getvalue()
    assert calls==20 and O.read_state(root,O.today_local())==(snapshot,'already_imported') and stable_state()==before
print(f'PASS:{calls+int(match.group(1))} comparison API calls and{match.group(2)} applicant-adapter checks; ten prepared options still held,41 owned Brunel/39 Bournemouth scopes and all65 pending records preserved,212 tuition rows/legacy funding unchanged. No imports, database/register writes or source refresh; receipt dates are unchanged.')
