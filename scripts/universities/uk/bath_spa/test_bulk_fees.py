"""Read-only comparison checks for verified fees and all pending amount guards."""
import json
from pathlib import Path
from decimal import Decimal
from django.conf import settings
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
plan=json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bath_spa/bulk_fee_plan.json').read_text(encoding='utf-8'))
endpoint=resolve('/api/compare-tuition/');factory=RequestFactory();passed=0
for spec in plan['proposals']:
    c=Course.objects.get(pk=spec['course_id']);amount=Decimal(spec['amount'])
    for answers in [None,{'bath_spa_exact_award_confirmed':True,'bath_spa_confirmed_award_amount':'5000'},{'bath_spa_confirmed_award_amount':'NaN'}]:
        req=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});req.session={}
        if answers is not None:req.session={'scholarship_eligibility':{'UK009':{c.pk:{'academic_year':'2027/28','answers':answers}}}}
        response=endpoint.func(req,*endpoint.args,**endpoint.kwargs)
        if hasattr(response,'render'):response.render()
        assert response.status_code==200,response.content[:1000]
        rows=[x for x in json.loads(response.content)['results'] if x['course_id']==c.pk];assert len(rows)==1,(c.pk,rows);row=rows[0]
        assert row['fee_available'] is True and row['fee_verified'] is True,(c.pk,row)
        assert row['academic_year']=='2027/28' and row['start_date']=='September 2027',(c.pk,row)
        assert Decimal(str(row['tuition_fee']))==amount and Decimal(str(row['scholarship']))==0 and Decimal(str(row['net_tuition']))==amount,(c.pk,row)
        assert row['tuition_deposit'] is None and row['eligibility_questions']['scholarship']==[],(c.pk,row)
        passed+=1
    print('PASS',c.pk,'annual fee, year, no unapproved deduction or numeric deposit.')
for item in plan['pending']:
    c=Course.objects.get(pk=item['course_id']);req=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});req.session={}
    response=endpoint.func(req,*endpoint.args,**endpoint.kwargs)
    if hasattr(response,'render'):response.render()
    assert response.status_code==200
    rows=[x for x in json.loads(response.content)['results'] if x['course_id']==c.pk]
    assert len(rows)==1,(c.pk,'Missing pending row')
    assert rows[0]['fee_available'] is False and all(rows[0].get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit']),(c.pk,rows[0]);passed+=1
assert passed==202,passed
print('Passed',passed,'read-only synthetic API scenarios: 47 fee routes, 61 pending amount guards. No database writes or real award verification.')
