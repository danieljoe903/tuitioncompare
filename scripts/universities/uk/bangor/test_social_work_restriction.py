"""Read-only restriction metadata, audit and API checks."""
import json
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionUpdateAudit
from app.scraping.uk.bangor.commands.reconcile_bangor_social_work_restriction import CID,KEY,NOTE
c=Course.objects.get(university_id='UK008',course_id=CID,is_active=True)
t=Tuition.objects.get(course=c,residency='INTL');assert t.source_metadata.raw_fees[KEY]['restricted'] is True
hist=[a for a in TuitionUpdateAudit.objects.filter(course_identifier=CID,residency='INTL').order_by('-created_at') if isinstance(a.after,dict) and a.after.get('importer')==KEY]
assert hist,'Missing restriction audit'
a=hist[0];assert a.before['course']==a.after['course'] and a.before['tuition']==a.after['tuition'],'Audit changed course or monetary values'
e=resolve('/api/compare-tuition/');req=RequestFactory().get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});req.session={}
r=e.func(req,*e.args,**e.kwargs)
if hasattr(r,'render'):r.render()
assert r.status_code==200,r.content[:500]
rows=[x for x in json.loads(r.content)['results'] if x['course_id']==CID];assert len(rows)==1,rows
row=rows[0];assert row['fee_available'] is False and row['fee_verified'] is False,row
assert row['fee_note']==NOTE,row
assert all(row.get(k) is None for k in ('tuition_fee','scholarship','net_tuition','tuition_deposit')),row
print('PASS: course remains active; international restriction reason returned; no unsupported monetary amounts; audit preserves course and money.')
print('Read-only checks. No database records changed.')
