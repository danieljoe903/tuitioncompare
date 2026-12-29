"""Read-only database reconciliation and real API checks after retirement."""
import json,re,io
from datetime import date
from unittest.mock import patch
from django.core.management import call_command
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource
from app.management.commands.review_birkbeck_remaining32 import reconcile,stable_state
from app.scraping.uk.birkbeck import core as B,retirement_audit as A
from app.scraping.uk.bimm import core as M,intake_availability as I

def readonly(execute,sql,params,many,context):
 assert re.match(r'^\s*(SELECT|PRAGMA|EXPLAIN)\b',sql,re.I),sql[:160]
 return execute(sql,params,many,context)
before=stable_state();factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
with connection.execute_wrapper(readonly):
 result=reconcile();assert result['assessed']==32 and result['verified_fee_guards_passed']==74 and result['actionable_import_proposals']==0
 call_command('review_birkbeck_remaining32',stdout=io.StringIO(),verbosity=0)
 for x in result['records']:
  c=Course.objects.get(pk=x['course_id']);assert c.is_active
  for basis in ['annual','programme_total']:
   request=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title,'comparison_basis':basis});request.session={};response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200,response.content[:300]
   rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk];assert len(rows)==1,(c.pk,rows);row=rows[0];assert row['fee_available'] is False,(c.pk,row)
   for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']:assert row.get(k) is None,(c.pk,k,row)
   assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
 assert not Tuition.objects.filter(course_id='C_BIR011_01',residency='INTL').exists(),'Missing tuition row was filled without provenance.'
 for cid in A.candidate_ids():
  c=Course.objects.get(pk=cid);assert not c.is_active
  for basis in ['annual','programme_total']:
   request=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title,'comparison_basis':basis});request.session={};response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
   assert not any(r['course_id']==cid for r in json.loads(response.content)['results'])
 assert all(Course.objects.get(pk=cid).is_active for cid in A.canonical_ids())
 assert len(M.comparison_manifest())==55
 with patch.object(I,'today_local',return_value=date(2026,10,31)):
  for cid in M.comparison_manifest():
   t=Tuition.objects.get(course_id=cid,residency='INTL');assert M.fee_error(t,TuitionSource.objects.get(tuition=t)) is None,cid
assert stable_state()==before,'Review changed database state.'
print(f'PASS: {calls} real comparison API calls across 32 pending and two retired routes; 74 Birkbeck and 55 BIMM receipt guards, missing tuition row preserved, canonical routes active, no monetary quotes or database writes. Captured evidence assessed 2 November 2026; live fee expiry remains active. BIMM regression date: 31 October 2026. Tests do not refresh live sources.')
