"""Read-only endpoint tests with synthetic applicant facts."""
import json
from decimal import Decimal
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
endpoint=resolve('/api/compare-tuition/');factory=RequestFactory();passed=0
for cid in ['C_UK008_26','C_UK008_27','C_UK008_38','C_UK008_39','C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45','C_UK008_36','C_UK008_37','C_UK008_66','C_UK008_67','C_UK008_48','C_UK008_62','C_UK008_18','C_UK008_23','C_UK008_40','C_UK008_41']:
 c=Course.objects.get(course_id=cid,university_id='UK008');gross=Decimal('22500' if cid=='C_UK008_23' else '19000' if c.level=='UG' or cid in ('C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_48','C_UK008_62','C_UK008_18','C_UK008_40') else '20500')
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
  row=compare(facts)
  assert row.get('fee_available') is True and all(row.get(k) is not None for k in ('tuition_fee','scholarship','net_tuition')), {'course_id':cid,'problem':'Verified amounts withheld: check completed bulk import and fee guard. Do not convert missing values to zero.','api_row':row}
  assert Decimal(str(row['tuition_fee']))==gross and Decimal(str(row['scholarship']))==Decimal(expected) and Decimal(str(row['net_tuition']))==gross-Decimal(expected),row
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

from app.scraping.uk.bangor.remaining_bulk_plan import TARGET_IDS
from app.scraping.uk.bangor.calculation import fee_error
from app.models import TuitionSource
pending=0
for cid in TARGET_IDS:
 c=Course.objects.get(pk=cid);ts=list(c.tuitions.filter(residency='INTL'))
 if len(ts)!=1:pending+=1;continue
 source=TuitionSource.objects.filter(tuition=ts[0]).first()
 if fee_error(ts[0],source) is not None:
  pending+=1
  req=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});req.session={}
  response=endpoint.func(req,*endpoint.args,**endpoint.kwargs)
  if hasattr(response,'render'):response.render()
  assert response.status_code==200
  for row in json.loads(response.content)['results']:
   if row['course_id']==cid:
    assert row['fee_available'] is False and all(row.get(k) is None for k in ('tuition_fee','scholarship','net_tuition','tuition_deposit')),row
print('Bulk outstanding records with no unsupported amounts:',pending)
assert pending == 57, ('Expected 57 outstanding after the flyer import', pending)
assert passed == 147, passed
print('No database writes; no real applicant award verified.')
