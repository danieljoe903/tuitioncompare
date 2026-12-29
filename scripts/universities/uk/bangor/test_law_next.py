"""Read-only endpoint tests with synthetic applicant facts."""
import json
from decimal import Decimal
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
endpoint=resolve('/api/compare-tuition/');factory=RequestFactory();passed=0
for cid in ['C_UK008_26','C_UK008_27','C_UK008_38','C_UK008_39','C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45','C_UK008_36','C_UK008_37','C_UK008_66','C_UK008_67','C_UK008_48','C_UK008_62','C_UK008_18']:
 c=Course.objects.get(course_id=cid,university_id='UK008');gross=Decimal('19000' if c.level=='UG' or cid in ('C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_48','C_UK008_62','C_UK008_18') else '20500')
 def compare(answers=None,year='2026/27'):
  req=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});req.session={}
  if answers is not None:req.session={'scholarship_eligibility':{'UK008':{cid:{'academic_year':year,'answers':answers}}}}
  response=endpoint.func(req,*endpoint.args,**endpoint.kwargs)
  if hasattr(response,'render'):response.render()
  assert response.status_code==200,response.content[:1000]
  rows=[r for r in json.loads(response.content)['results'] if r['course_id']==cid];assert len(rows)==1,(cid,rows)
  return rows[0]
 amount=Decimal('4000' if c.level=='UG' else '6000')
 yes={'bangor_award_confirmed':True,'bangor_award_amount':str(amount),'bangor_self_or_part_funded':True,'bangor_overseas_fee_status':True}
 for facts,expected in [(None,0),(yes,amount),({**yes,'bangor_award_confirmed':False},0),({**yes,'bangor_award_amount':'999999'},0),({**yes,'bangor_award_amount':'invalid'},0),({**yes,'bangor_self_or_part_funded':False},0)]:
  row=compare(facts);assert Decimal(str(row['tuition_fee']))==gross and Decimal(str(row['scholarship']))==Decimal(expected) and Decimal(str(row['net_tuition']))==gross-Decimal(expected),row
  assert row['tuition_deposit'] is None and row['deposit_calculation']['rule']=='offer_letter',row
  assert row['eligibility_questions']['scholarship']==[],row;passed+=1
  if cid in ('C_UK008_46','C_UK008_49'):
   assert row['duration_verified'] is False and 'general January' in row['published_duration'],row
  if cid=='C_UK008_45':
   assert row['duration_verified'] is False and '1–3 years' in row['published_duration'] and 'confirm' in row['fee_note'].lower(),row
 assert Decimal(str(compare(yes,year='2030/31')['scholarship']))==0;passed+=1
 if cid=='C_UK008_18':
  row=compare();assert row['start_date']=='January 2027' and row['duration_verified'] is True,row
  assert 'Law subject-band' in row['fee_note'],row
 print('PASS',cid,': fee, confirmed award, missing facts and offer-letter deposit.')
print('Synthetic saved answers only; no real award or letter independently verified.')
print('Passed Bangor synthetic API scenarios:',passed,'No database records changed.')
