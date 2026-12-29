"""Read-only comparison API checks for unverified fees after route changes."""
import json
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
from app.scraping.uk.bangor.commands.preview_bangor_undergraduate_2027 import ROUTES
endpoint=resolve('/api/compare-tuition/');factory=RequestFactory()
for cid in ROUTES:
 c=Course.objects.get(course_id=cid,university_id='UK008',is_active=True)
 assert c.start_year==2027,(cid,c.start_year)
 req=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});req.session={}
 response=endpoint.func(req,*endpoint.args,**endpoint.kwargs)
 if hasattr(response,'render'):response.render()
 assert response.status_code==200,response.content[:500]
 rows=[r for r in json.loads(response.content)['results'] if r['course_id']==cid]
 assert len(rows)==1,(cid,rows)
 r=rows[0]
 assert r['fee_available'] is False and r['fee_verified'] is False,r
 assert all(r.get(k) is None for k in ('tuition_fee','scholarship','net_tuition','tuition_deposit')),r
 assert r.get('eligibility_questions',{}).get('scholarship')==[],r
 print('PASS',cid,': 2027 route returned; unverified fee and deductions withheld.')
print('Passed pending-fee API checks:',len(ROUTES),'No database records changed.')
