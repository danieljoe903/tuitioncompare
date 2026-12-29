"""Exercise the real comparison endpoint with synthetic saved scholarship facts."""
import json
from decimal import Decimal
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
endpoint=resolve('/api/compare-tuition/');factory=RequestFactory();passed=0
for cid in ['C_UK008_26','C_UK008_27']:
 c=Course.objects.get(course_id=cid,university_id='UK008')
 def compare(answers=None,year='2026/27'):
  request=factory.get('/api/compare-tuition/',{'destination':'UK','programme':'UG','subject':c.title});request.session={}
  if answers is not None:request.session={'scholarship_eligibility':{'UK008':{cid:{'academic_year':year,'answers':answers}}}}
  response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
  if hasattr(response,'render'):response.render()
  assert response.status_code==200,response.content[:1000]
  rows=[r for r in json.loads(response.content)['results'] if r['course_id']==cid];assert len(rows)==1,(cid,rows)
  return rows[0]
 yes={'bangor_award_confirmed':True,'bangor_award_amount':'4000.00','bangor_self_or_part_funded':True,'bangor_overseas_fee_status':True}
 for args,expected in [(None,0),(yes,4000),({**yes,'bangor_award_confirmed':False},0),({**yes,'bangor_award_amount':'20000'},0),({**yes,'bangor_award_amount':'invalid'},0),({**yes,'bangor_self_or_part_funded':False},0)]:
  row=compare(args);assert Decimal(str(row['tuition_fee']))==19000 and Decimal(str(row['scholarship']))==expected and Decimal(str(row['net_tuition']))==19000-expected,row
  assert row['tuition_deposit'] is None and row['deposit_calculation']['rule']=='offer_letter',row
  assert row['eligibility_questions']['scholarship']==[],row;passed+=1
 assert Decimal(str(compare(yes,year='2030/31')['scholarship']))==0;passed+=1
 print('PASS',cid,': annual fee, confirmed-amount deduction, missing facts, offer-letter deposit and blank residence.')
print('Passed Bangor synthetic API scenarios:',passed,'No database records changed.')
