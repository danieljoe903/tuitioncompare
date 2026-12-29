"""Read-only audit-preservation and comparison checks after identity updates."""
import json
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course, TuitionUpdateAudit
from app.scraping.uk.bangor.commands.reconcile_bangor_identity_three import OWNER,ROUTES
endpoint=resolve('/api/compare-tuition/');factory=RequestFactory()
for cid,spec in ROUTES.items():
 c=Course.objects.get(course_id=cid,university_id='UK008',is_active=True)
 assert c.course_url==spec['url'],(cid,c.course_url)
 if spec['proposed_code']:assert c.ucas_cao_code==spec['proposed_code'],(cid,c.ucas_cao_code)
 audits=[a for a in TuitionUpdateAudit.objects.filter(course_identifier=cid,residency='INTL').order_by('-created_at') if isinstance(a.after,dict) and a.after.get('importer')==OWNER]
 assert audits,(cid,'Missing correction audit')
 a=audits[0];assert a.before['tuition']==a.after['tuition'],(cid,'Numeric values changed in audit')
 keys=set(a.before['course'])-{'course_url','ucas_cao_code'}
 assert all(a.before['course'][k]==a.after['course'][k] for k in keys),(cid,'Other course fields changed')
 req=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});req.session={}
 response=endpoint.func(req,*endpoint.args,**endpoint.kwargs)
 if hasattr(response,'render'):response.render()
 assert response.status_code==200,response.content[:500]
 rows=[r for r in json.loads(response.content)['results'] if r['course_id']==cid];assert len(rows)==1,(cid,rows)
 r=rows[0];assert r['course_url']==spec['url'],r
 assert r['fee_available'] is False and r['fee_verified'] is False,r
 assert all(r.get(k) is None for k in ('tuition_fee','scholarship','net_tuition','tuition_deposit')),r
 print('PASS',cid,': identity details audited; other values preserved; unverified fees/deductions not displayed.')
print('Passed identity/audit/API checks: 3 courses. No database records changed by tests.')
