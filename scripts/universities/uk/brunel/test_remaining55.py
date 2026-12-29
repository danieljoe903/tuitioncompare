"""Installed API all55 hold check plus existing51/Bournemouth regression. No writes."""
import contextlib,hashlib,io,json,re
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import owned10 as N
from app.scraping.uk.brunel.commands.review_brunel_remaining55 import reconcile
root=Path(settings.BASE_DIR);connection.ensure_connection();before=stable_state();calls=0
with connection.execute_wrapper(readonly):
 report=reconcile();snapshot,state=N.read_state(root,N.today_local());assert state=='already_imported' and len(snapshot['sources'])==51
 courses={r['course_id']:r for r in snapshot['courses']};factory=RequestFactory();endpoint=resolve('/api/compare-tuition/')
 for record in report['records']:
  course=courses[record['course_id']]
  for basis in ['annual','programme_total']:
   req=factory.get('/api/compare-tuition/',dict(destination='UK',programme=course['level'],subject=course['title'],comparison_basis=basis));req.session={};response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
   found=[r for r in json.loads(response.content)['results'] if r['course_id']==course['course_id']];assert len(found)==1;item=found[0]
   assert item['fee_available'] is False and all(item.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit']),course['course_id']
 helper=root/'scripts/universities/uk/brunel/test_guarded10.py';raw=helper.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha256(raw).hexdigest()=='d53d0c4dd82e8d1aaaf0f8732e99f9f4bff3f7c3caaaf1a430d7de85f7a47c83','Prior51 regression changed; review before continuing.'
 buf=io.StringIO()
 with contextlib.redirect_stdout(buf):exec(compile(raw.decode('utf-8'),str(helper),'exec'),{'__name__':'remaining55_prior51_regression','__file__':str(helper)})
 match=re.search(r'PASS:\s*(\d+) comparison API calls and\s*(\d+) signed/unsigned applicant adapter checks',buf.getvalue());assert match,buf.getvalue()
 assert calls==110 and N.read_state(root,N.today_local())==(snapshot,state) and stable_state()==before
print(f'PASS:{calls+int(match.group(1))} comparison API calls and{match.group(2)} applicant-adapter checks; all55 pending routes quote-free,51 Brunel/39 Bournemouth receipts and212 tuition rows/legacy funding preserved. Medicine preparation lead/four alternative-month proposals do not activate imports. No writes or live source refresh; receipt dates unchanged.')
