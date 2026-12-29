"""Read-only synthetic eligibility scenarios; no real applicant award verified."""
import json
from pathlib import Path
from decimal import Decimal
from django.conf import settings
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
from app.scraping.uk.bath_spa.policies import TRUE_KEYS,scope
plan=json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bath_spa/bulk_fee_plan.json').read_text(encoding='utf-8'));review=json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bath_spa/remaining_review_plan.json').read_text(encoding='utf-8'));plan['proposals']+=review['proposals'];new_ids={r['course_id'] for r in review['proposals']};plan['pending']=[r for r in plan['pending'] if r['course_id'] not in new_ids];endpoint=resolve('/api/compare-tuition/');factory=RequestFactory();passed=0;eligible=set(scope())
yes={**{k:True for k in TRUE_KEYS},'bath_spa_education_bursary':False,'bath_spa_iro_amount':'2000.00'}
for spec in plan['proposals']:
    c=Course.objects.get(pk=spec['course_id']);gross=Decimal(spec['amount'])
    def compare(answers=None,year='2027/28'):
        req=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});req.session={}
        if answers is not None:req.session={'scholarship_eligibility':{'UK009':{c.pk:{'academic_year':year,'answers':answers}}}}
        response=endpoint.func(req,*endpoint.args,**endpoint.kwargs)
        if hasattr(response,'render'):response.render()
        assert response.status_code==200,response.content[:1000]
        rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk];assert len(rows)==1,(c.pk,rows)
        return rows[0]
    cases=[(None,'2027/28',0),(yes,'2027/28',2000 if c.pk in eligible else 0),({**yes,'bath_spa_offer_accepted':False},'2027/28',0),({**yes,'bath_spa_education_bursary':True},'2027/28',0),({k:v for k,v in yes.items() if k!='bath_spa_education_bursary'},'2027/28',0),({**yes,'bath_spa_iro_amount':'NaN'},'2027/28',0),({**yes,'bath_spa_iro_amount':'4000'},'2027/28',0),(yes,'2026/27',0),({**yes,'bath_spa_tuition_reduction_confirmed':False},'2027/28',0),({**yes,'bath_spa_first_year_2027_confirmed':False},'2027/28',0)]
    for answers,year,amount in cases:
        row=compare(answers,year)
        assert row['fee_available'] is True and row['fee_verified'] is True and row['academic_year']=='2027/28',(c.pk,row)
        assert Decimal(str(row['tuition_fee']))==gross and Decimal(str(row['scholarship']))==amount and Decimal(str(row['net_tuition']))==gross-amount,(c.pk,amount,row)
        assert row['tuition_deposit'] is None and row['deposit_calculation']['amount'] is None,(c.pk,row)
        assert row['deposit_calculation']['rule']==('individual_confirmation' if c.pk in eligible else None),(c.pk,row)
        assert row['eligibility_questions']['scholarship']==[],(c.pk,row);passed+=1
    print('PASS',c.pk,'confirmed first-year scope, missing/excluded facts, wrong year/amount and individual deposit.')
for item in plan['pending']:
    c=Course.objects.get(pk=item['course_id']);req=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});req.session={'scholarship_eligibility':{'UK009':{c.pk:{'academic_year':'2027/28','answers':yes}}}}
    response=endpoint.func(req,*endpoint.args,**endpoint.kwargs)
    if hasattr(response,'render'):response.render()
    assert response.status_code==200
    rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk];assert len(rows)==1
    assert rows[0]['fee_available'] is False and all(rows[0].get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit']),(c.pk,rows[0]);passed+=1
assert passed==603,passed
print('Passed 603 synthetic API scenarios: 55 verified fee routes, 53 conditional campus scopes, 2 excluded modes/durations and 53 pending fee guards. No database writes or real awards independently verified.')
