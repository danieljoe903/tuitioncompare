"""Installed API regression before/after ten import. Read-only; no live source refresh."""
import contextlib,hashlib,io,json,re
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Tuition
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import owned10 as N,owned41 as O,guarded10_preparation as G,guarded10 as API10,guarded41 as API41,awards10 as A10,awards41 as A41

root=Path(settings.BASE_DIR);connection.ensure_connection();before=stable_state();plan=N.load_plan(root);prior=O.load_plan(root);snapshot,state=N.read_state(root,N.today_local());assert state in ('ready','already_imported')
owned={r['course_id']:(r,prior,O,API41,A41) for r in prior['records']}
if state=='already_imported':owned.update({r['course_id']:(r,plan,N,API10,A10) for r in plan['records']})
courses={r['course_id']:r for r in snapshot['courses']};factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0;financial_cases=0

def query(course,**extra):
 global calls
 q=dict(destination='UK',programme=course['level'],subject=course['title'],comparison_basis='annual');q.update(extra)
 req=factory.get('/api/compare-tuition/',q);req.session={};response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
 items=[r for r in json.loads(response.content)['results'] if r['course_id']==course['course_id']];assert len(items)==1;return items[0]
def held(item):
 assert item['fee_available'] is False
 assert all(item.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit'])
def profile(row):
 return dict(course_id=row['course_id'],start_month='September',start_year=2027,academic_year='2027/28',study_year=1,study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],work_placement=row['work_placement'],fee_status='overseas',currency='GBP',other_awards=[],offer_reference='SYNTHETIC',offer_conditions_met=True,offer_valid_on_assessment=True,pathway_entry_or_progression=False,self_funded=True,pg_excellence_academic_requirement_confirmed=True,pg_bursary_academic_requirement_confirmed=True,deposit_received_gbp='5000.00',deposit_received_on='2026-11-06',deposit_receipt_reference='SYNTHETIC',eu_national=True,currently_living_uk_or_eu=True,requires_visa=True,current_beaconhouse_student_in_pakistan=True,direct_year_one_entry=True,brunel_alumni_intended_award_achieved=True,fully_enrolled=False)
def confirmation(row,scheme,amount):
 return dict(course_id=row['course_id'],scheme=scheme,academic_year='2027/28',start_month='September',start_year=2027,study_year=1,currency='GBP',study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],work_placement=row['work_placement'],amount_gbp=amount,verified=True,university_evidence_reference='SYNTHETIC-NOT-A-REAL-AWARD',verified_on='2026-11-08',valid_until='2026-11-14')
with connection.execute_wrapper(readonly):
 for cid,course in courses.items():
  item=query(course);held(query(course,comparison_basis='programme_total'))
  if cid not in owned:held(item);continue
  row,p,module,adapter,awards=owned[cid];fresh=G.fresh(p,module.today_local()) and module.today_local()<module.INTAKE
  if fresh:
   assert item['fee_available'] and item['tuition_fee']==item['net_tuition']==float(row['gross_annual_tuition_gbp']) and item['scholarship']==0 and item['tuition_deposit'] is None
   assert item['eligibility_questions']=={'scholarship':[],'deposit':[]}
  else:held(item)
  for key,value in [('intake_year','2028'),('intake_month','January'),('study_year','2'),('work_placement','false' if row['work_placement'] else 'true'),('delivery','online'),('study_mode','part_time'),('residency','EU')]:held(query(course,**{key:value}))
  held(query(course,intake_year=['2027','2028']))
  with patch.object(module,'today_local',return_value=date(2026,11,15)):held(query(course))
 # Synthetic signed applicant evidence exercises the actual adapters, without storing any awards.
 checked=date(2026,11,8)
 for cid,(row,p,module,adapter,awards) in owned.items():
  tuition=Tuition.objects.select_related('course').get(course_id=cid,residency='INTL');source=tuition.source_metadata
  scheme='pg_excellence' if row['before_course']['level']=='PG' else 'beaconhouse_ug';amount=next(s['deduction_gbp'] for s in row['conditional_net_previews'] if s['scheme']==scheme)
  req=factory.get('/',dict(comparison_basis='annual'));req.user=SimpleNamespace(is_authenticated=True,pk='synthetic-import10-applicant');req.session={'scholarship_eligibility':{'UK015':{cid:{'answers':{'applicant_award_confirmed':True,'confirmed_award_amount':'99999'}}}}}
  with patch.object(module,'today_local',return_value=checked):
   result=adapter.comparison_result(tuition.course,req,lambda reason:dict(fee_available=False,fee_note=reason));financial_cases+=1;assert result['scholarship']==0
   token=awards.seal_verified_assessment(p,row,tuition,source,applicant='user:synthetic-import10-applicant',scheme=scheme,profile=profile(row),confirmation=confirmation(row,scheme,amount),verification_reference='SYNTHETIC-NOT-A-REAL-AWARD')
   key='brunel10_verified_award_token' if cid in N.IDS else 'brunel_verified_award_token';req.session['scholarship_eligibility']['UK015'][cid][key]=token
   result=adapter.comparison_result(tuition.course,req,lambda reason:dict(fee_available=False,fee_note=reason));financial_cases+=1
   if scheme=='pg_excellence':assert result['scholarship']==0 and result['scholarship_calculation']['conditional_discount']==6000
   else:assert result['scholarship']==float(amount) and result['net_tuition']==float(row['gross_annual_tuition_gbp'])-float(amount)
   req.user.pk='different-applicant';result=adapter.comparison_result(tuition.course,req,lambda reason:dict(fee_available=False,fee_note=reason));financial_cases+=1;assert result['scholarship']==0
 previous=root/'scripts/universities/uk/bournemouth/test_supported4.py';raw=previous.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha256(raw).hexdigest()=='651f03a747947aae9a8c5c87ebaa300e28bb24f71945960599f14ffebe822e03','Prior Bournemouth regression changed.'
 buf=io.StringIO()
 with contextlib.redirect_stdout(buf):exec(compile(raw.decode('utf-8'),str(previous),'exec'),{'__name__':'guarded10_previous_bournemouth','__file__':str(previous)})
 match=re.search(r'PASS: (\d+) comparison API calls',buf.getvalue());assert match,buf.getvalue()
 assert N.read_state(root,N.today_local())==(snapshot,state) and stable_state()==before
print(f'PASS:{calls+int(match.group(1))} comparison API calls and{financial_cases} signed/unsigned applicant adapter checks; ten-import state={state};{len(owned)} Brunel scopes,39 Bournemouth receipts,{106-len(owned)} pending holds,212 tuition rows/legacy funding preserved. Exact placement,entry-year,request/expiry guards and conditional awards checked. No writes or live source refresh; synthetic receipt-date checks do not renew evidence.')
