"""Actual project API checks; synthetic saved answers, no writes or real awards."""
import json
from decimal import Decimal
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
from app.scraping.uk.bath_spa.calculation import comparison_manifest
from app.scraping.uk.bath_spa.policies import TRUE_KEYS,scope
from app.scraping.uk.bath_spa import study_scopes as S
factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');specs=comparison_manifest();passed=0
assert len(specs)==62
base_yes={**{k:True for k in TRUE_KEYS},'bath_spa_education_bursary':False,'bath_spa_iro_amount':'2000.00'}
london_yes={**{k:True for k in S.TRUE_KEYS},'bath_spa_london_award_amount':'4000.00'}
def compare(c,answers=None,year='2027/28'):
    request=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title});request.session={}
    if answers is not None:request.session={'scholarship_eligibility':{'UK009':{c.pk:{'academic_year':year,'answers':answers}}}}
    response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
    if hasattr(response,'render'):response.render()
    assert response.status_code==200,response.content[:1000]
    rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk];assert len(rows)==1,(c.pk,rows)
    return rows[0]
for cid,spec in specs.items():
    c=Course.objects.get(pk=cid);year=spec['academic_year'];gross=Decimal(spec['amount']);answers=london_yes if cid==S.LONDON else base_yes;award=4000 if cid==S.LONDON else 2000 if cid in scope() else 0
    wrong_amount={**answers,('bath_spa_london_award_amount' if cid==S.LONDON else 'bath_spa_iro_amount'):'NaN'}
    key=S.TRUE_KEYS[0] if cid==S.LONDON else TRUE_KEYS[0]
    cases=[(None,year,0),(answers,year,award),({},year,0),({k:v for k,v in answers.items() if k!=key},year,0),({**answers,key:False},year,0),(wrong_amount,year,0),(answers,'2025/26',0),({**answers,'bath_spa_iro_amount':'6000','bath_spa_london_award_amount':'6000'},year,0),({**answers,'bath_spa_iro_amount':'Infinity','bath_spa_london_award_amount':'Infinity'},year,0),({**answers,'bath_spa_iro_amount':'abc','bath_spa_london_award_amount':'abc'},year,0)]
    for profile,profile_year,expected in cases:
        row=compare(c,profile,profile_year);assert row['fee_available'] is True and row['fee_verified'] is True,(cid,row)
        assert Decimal(str(row['tuition_fee']))==gross and Decimal(str(row['scholarship']))==expected and Decimal(str(row['net_tuition']))==gross-expected,(cid,row)
        assert row['academic_year']==year and row['fee_basis']=='annual_tuition' and row['comparison_period']=='annual',(cid,row)
        assert row['intake_year']==2027 and row['duration_verified'] is True and row['programme_total'] is None,(cid,row)
        assert row['study_mode']==('part_time' if cid in {S.ONLINE,'C_UK009_79'} else 'full_time'),(cid,row)
        expected_scope=spec.get('comparison_scope');assert (row['duration_min_months'],row['duration_max_months'])==((expected_scope['duration_min_months'],expected_scope['duration_max_months']) if expected_scope else (int(spec['course_changes']['duration'].split()[0])*12,)*2),(cid,row)
        assert row['tuition_deposit'] is None and row['deposit_calculation']['amount'] is None,(cid,row)
        assert row['deposit_calculation']['rule']==('individual_confirmation' if cid in scope() or cid==S.LONDON else None),(cid,row)
        assert row['eligibility_questions']['scholarship']==[],(cid,row)
        if cid=='C_UK009_60':assert row['visa_sponsorship_available'] is False and row['existing_right_to_study_required'] is True and row['intake_date'] is None and row['intake_date_precision']=='month',(cid,row)
        if cid=='C_UK009_45':assert row['delivery_mode']=='distance_learning',(cid,row)
        passed+=1
    print('PASS',cid,'verified scope, matching confirmed deduction/net, missing/invalid answers, year, duration and deposit guard.')
for c in Course.objects.filter(university_id='UK009').exclude(pk__in=specs):
    row=compare(c,{**base_yes,**london_yes});assert row['fee_available'] is False and all(row.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit']),(c.pk,row);passed+=1
assert passed==666,passed
print('Passed 666 read-only synthetic API scenarios: 62 verified fees, 46 pending fee guards; 55 Bath IRO scopes and one separate London waiver scope. No real applicant award independently verified.')
