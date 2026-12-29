"""Real installed comparison view checks. No database writes or source refresh."""
import io,json
from datetime import date
from unittest.mock import patch
from django.core.management import call_command
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource
from app.management.commands.review_bcu_intakes184 import reconcile
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
from app.scraping.uk.bimm import core as M,intake_availability as I
before=stable_state();factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
with connection.execute_wrapper(readonly):
 report=reconcile();assert report['assessed']==184 and report['prior_birkbeck_fee_guards_passed']==74;assert report['actionable_import_proposals']==0 and report['fee_review_candidate_count']==75
 call_command('review_bcu_intakes184',stdout=io.StringIO(),verbosity=0)
 for x in report['records']:
  c=Course.objects.get(pk=x['course_id']);assert c.is_active
  for basis in ['annual','programme_total']:
   request=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title,'comparison_basis':basis});request.session={};response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200,response.content[:300]
   rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk];assert len(rows)==1,(c.pk,rows);r=rows[0];assert r['fee_available'] is False,(c.pk,r)
   for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']:assert r.get(k) is None,(c.pk,k,r)
   assert r['eligibility_questions']=={'scholarship':[],'deposit':[]}
 for cid in report['baseline_inventory']['missing_international_tuition_course_ids']:assert not Tuition.objects.filter(course_id=cid,residency='INTL').exists()
 assert not TuitionSource.objects.filter(tuition__course__university_id='UK012').exists()
 assert len(M.comparison_manifest())==55
 with patch.object(I,'today_local',return_value=date(2026,10,31)):
  for cid in M.comparison_manifest():
   t=Tuition.objects.get(course_id=cid,residency='INTL');assert M.fee_error(t,TuitionSource.objects.get(tuition=t)) is None,cid
assert stable_state()==before,'Initial BCU review altered database rows.'
print(f'PASS: {calls} real comparison API calls across all 184 BCU records; no legacy fee, scholarship or deposit quotes; missing tuition rows preserved; 74 Birkbeck and 55 BIMM receipt guards intact; no database writes. Initial captured intake assessment: 2 November 2026. BIMM fixed regression date: 31 October 2026. No live source refresh by tests.')
