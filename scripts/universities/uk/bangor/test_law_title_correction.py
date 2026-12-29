"""Read-only audit and API checks after the accepted award correction."""
import json
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course, Tuition, TuitionUpdateAudit
from app.scraping.uk.bangor.commands.reconcile_bangor_law_title import CID,NEW_TITLE,URL,OWNER
c=Course.objects.get(university_id='UK008',course_id=CID,is_active=True)
assert c.title==NEW_TITLE and c.course_url==URL,(c.title,c.course_url)
audits=[a for a in TuitionUpdateAudit.objects.filter(course_identifier=CID,residency='INTL').order_by('-created_at') if isinstance(a.after,dict) and a.after.get('importer')==OWNER]
assert audits,'Expected a saved correction audit.'
a=audits[0]
assert a.before['tuition']==a.after['tuition'],'Audit shows numeric tuition changes.'
assert {k:v for k,v in a.before['course'].items() if k not in ('title','course_url')}=={k:v for k,v in a.after['course'].items() if k not in ('title','course_url')},'Audit shows other course changes.'
endpoint=resolve('/api/compare-tuition/');request=RequestFactory().get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});request.session={}
r=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
if hasattr(r,'render'):r.render()
assert r.status_code==200,r.content[:500]
rows=[x for x in json.loads(r.content)['results'] if x['course_id']==CID]
assert len(rows)==1,(CID,rows)
row=rows[0]
assert row['course_title']==NEW_TITLE and row['course_url']==URL,row
assert row['fee_available'] is False and row['fee_verified'] is False,row
assert all(row.get(k) is None for k in ('tuition_fee','scholarship','net_tuition','tuition_deposit')),row
print('PASS: LLM title/URL returned; correction audited; other course and numeric values preserved in audit; unverified amounts withheld.')
other=Course.objects.get(course_id='C_UK008_47',university_id='UK008')
assert other.is_active and other.title=='LLM International Criminal Law and Human Rights', 'Second Law record unexpectedly changed.'
print('PASS: second Law record remains active with its original title; duplicate identity remains pending.')
print('Read-only checks. No database records changed.')
