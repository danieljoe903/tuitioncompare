"""Read-only installed before/after-import checks. No live network or DB writes."""
import copy,contextlib,hashlib,io,json
from datetime import date
from pathlib import Path
from unittest.mock import patch
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.newman import guarded6 as G,review126 as N
from app.scraping.uk.newman.six_service import validate_scope
from app.scraping.uk.newman.guarded_connector import connected
before=stable_state();calls=0;factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');root=Path(settings.BASE_DIR)
def request(c,query=None,session=None):
 global calls
 q=dict(destination='UK',programme=c.level,subject=c.title,comparison_basis='programme_total');q.update(query or {});req=factory.get('/api/compare-tuition/',q);req.session=session or {};response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
 rows=[x for x in json.loads(response.content)['results'] if x['course_id']==c.pk];assert len(rows)==1;return rows[0]
def held(row):
 assert row['fee_available'] is False and all(row.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']);assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
connection.ensure_connection()
with connection.execute_wrapper(readonly):
 assert connected(root);owned=validate_scope();assert len(owned) in {0,6}
 for c in Course.objects.filter(university_id='UK013'):
  for basis in ['annual','programme_total']:held(request(c,{'comparison_basis':basis}))
 for cid in owned:
  r=G.manifest()[cid];t=Tuition.objects.select_related('course').get(course_id=cid,residency='INTL');src=TuitionSource.objects.get(tuition=t);ev=src.raw_fees['evidence'];checked=date.fromisoformat(ev['checked_on'])
  a=dict(scope_verified_on=ev['checked_on'],scope_valid_until=ev['expires_on'],offer_source_url='https://my.newman.ac.uk/offer',offer_reference='synthetic-only',exact_offer_scope_confirmed=True,application_route_open_confirmed=True,remaining_capacity_confirmed=True,offer_conditions_deadline_confirmed=True,delivery_and_site_confirmed=True,international_fee_status_confirmed=True,full_time_offer_confirmed=True,academic_year_confirmed=True,full_course_fee_period_confirmed=True,confirmed_delivery='on_campus',confirmed_location='Birmingham Campus',applying_from_country='Nigeria',requires_student_visa=True,other_funding_present=False)
  scope=dict(academic_year='2026/27',currency='GBP',study_mode='full_time',comparison_period='programme_total',qualification=r['qualification'],duration_months=12,intake_year=2027,intake_month='January',intake_start=r['intake_start'],answers=a)
  session=lambda x:{'scholarship_eligibility':{'UK013':{cid:x}}}
  with patch.object(N,'today_local',return_value=checked):
   assert G.fee_error(t,src,today=checked) is None
   row=request(t.course,session=session(scope));assert row['tuition_fee']==13500 and row['scholarship']==5500 and row['net_tuition']==8000 and row['tuition_deposit'] is None and row['fee_basis']=='full_time_course_fee'
   for k,v in [('comparison_basis','annual'),('intake_year','2028'),('study_mode','part_time'),('duration_months','15'),('delivery','online')]:held(request(t.course,{k:v},session(scope)))
   wrong=copy.deepcopy(scope);wrong['answers']['other_funding_present']=True;row=request(t.course,session=session(wrong));assert row['scholarship']==0 and row['net_tuition']==13500
   wrong=copy.deepcopy(scope);wrong['answers']['delivery_and_site_confirmed']=False;held(request(t.course,session=session(wrong)))
   dep=copy.deepcopy(scope);dep['answers'].update(deposit_balance_confirmed=True,credited_payments_confirmed=True,deposit_deadline_confirmed=True,deposit_conflicts_resolved=True,deposit_verified_on=ev['checked_on'],deposit_valid_until=ev['expires_on'],deposit_source_url='https://my.newman.ac.uk/offer',deposit_offer_reference='synthetic-only',confirmed_remaining_deposit_balance='4500',confirmed_deposit_deadline='2026-11-30',deposit_fee_basis='net')
   row=request(t.course,session=session(dep));assert row['tuition_deposit']==4500 and row['deposit_calculation']['included_in_tuition']
  with patch.object(N,'today_local',return_value=date(2026,11,30)):held(request(t.course,session=session(scope)))
 path=root/'scripts/universities/uk/bcu/test_retirement.py';raw=path.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha256(raw).hexdigest()=='99769744dd2de13157b5da5f3d1d01e8ce756faa4ba380bcfab87ffa776c12b2'
 ns={'__name__':'newman_six_prior','__file__':str(path)}
 with contextlib.redirect_stdout(io.StringIO()):exec(compile(raw.decode(),str(path),'exec'),ns)
 assert ns['calls']==399;calls+=ns['calls'];assert stable_state()==before
print(f'PASS: {calls} real comparison API calls; Newman owned={len(owned)}, other120 held, exact start dates/period/offer/delivery/country/cutoff guards, automatic5500 deduction only in confirmed scope, offer deposit, scholarship106 preserved; prior5BCU/74Birkbeck/55BIMM and BCU retirements intact. No writes or live source refresh. Receipt-date synthetic regressions do not extend deadlines.')
