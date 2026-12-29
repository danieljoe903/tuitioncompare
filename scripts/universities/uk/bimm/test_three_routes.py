"""Read-only 55-route real comparison API checks, including pending routes."""
import json
from datetime import date
from decimal import Decimal
from unittest.mock import patch
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource,Scholarship,ScholarshipRule,DepositPolicy,TuitionUpdateAudit
from app.scraping.uk.bimm import documentary2027 as D,intake_availability as A
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm.remaining47 import country_for
models=[Course,Tuition,TuitionSource,Scholarship,ScholarshipRule,DepositPolicy,TuitionUpdateAudit]
def snapshot():return {m.__name__:list(m.objects.order_by(m._meta.pk.name).values()) for m in models}
before=snapshot();specs=comparison_manifest();assert len(specs)==55
factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0

def query(c,s,answers=None,basis=None,overrides=None):
    global calls
    params={'destination':country_for(c) or 'UK','programme':c.level,'subject':c.title,'comparison_basis':basis or ('programme_total' if s and s['fee_basis']=='full_time_course_fee' else 'annual')}
    request=factory.get('/api/compare-tuition/',params);request.session={}
    if answers is not None:
        saved={k:s[k] for k in ['academic_year','currency','study_mode','intake_year','comparison_period']};saved.update(overrides or {})
        request.session={'scholarship_eligibility':{'UK010':{c.pk:{**saved,'answers':answers}}}}
    calls+=1;response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
    if hasattr(response,'render'):response.render()
    assert response.status_code==200,response.content[:500]
    return [r for r in json.loads(response.content)['results'] if r['course_id']==c.pk]
common={k:True for k in ['offer_scope_confirmed','international_fee_status_confirmed','offer_accepted','award_confirmed','tuition_reduction_confirmed','comparison_period_confirmed','qualifying_bimm_award_completed','qualifying_bimm_or_metfilm_award_completed']};common['other_discount_or_scholarship']=False
with patch.object(A,'today_local',return_value=date(2026,10,31)):
 for cid,s in specs.items():
    c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');assert fee_error(t,TuitionSource.objects.filter(tuition=t).first()) is None,cid
    decision=A.status_for(cid,s);assert decision,cid
    for answers in [None,{**common,'award_key':'creative_futures','confirmed_award_amount':'1000','deposit_confirmed_for_offer':True,'deposit_deadline_confirmed':True,'funding_type':'self_funded','confirmed_deposit_amount':'4000','confirmed_deposit_deadline':'2027-08-01'},{**common,'award_key':'early_acceptance','confirmed_award_amount':'2000','other_discount_or_scholarship':True}]:
        old=query(c,s,answers)
        # Availability must not change any calculations for current advertised routes.
        with patch.object(A,'apply_results',side_effect=lambda results:results):raw=query(c,s,answers)
        assert len(old)==len(raw)==1,cid
        row,baseline=old[0],raw[0]
        if decision['eligible_for_current_comparison']:
            for k,v in baseline.items():assert row[k]==v,(cid,k)
        else:assert row['fee_available'] is False and all(row.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation'])
        if cid=='C_UK010_29':
            assert Decimal(str(row['tuition_fee']))==23950 and row['scholarship']==0 and row['tuition_deposit'] is None and row['published_provisional'] is True
        if cid==D.CID:
            confirmed=answers and answers.get('award_key')=='creative_futures'
            assert row['currency']=='EUR' and Decimal(str(row['tuition_fee']))==20500 and row['comparison_period']=='programme_total'
            assert Decimal(str(row['scholarship']))==(1000 if confirmed else 0) and Decimal(str(row['net_tuition']))==(19500 if confirmed else 20500),row
            assert row['tuition_deposit'] is None and row['deposit_calculation']['currency']=='EUR'
            assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
 c=Course.objects.get(pk=D.CID);s=specs[D.CID]
 answers={**common,'award_key':'creative_futures','confirmed_award_amount':'1000'}
 for key in ['offer_scope_confirmed','international_fee_status_confirmed','offer_accepted','award_confirmed','tuition_reduction_confirmed','comparison_period_confirmed','qualifying_bimm_or_metfilm_award_completed']:
    row=query(c,s,{**answers,key:False})[0];assert row['scholarship']==0 and Decimal(str(row['net_tuition']))==20500,key
 for a in [{**answers,'other_discount_or_scholarship':True},{**answers,'confirmed_award_amount':'2000'},{**answers,'confirmed_award_amount':'NaN'}]:assert query(c,s,a)[0]['scholarship']==0
 for overrides in [{'currency':'GBP'},{'intake_year':2026},{'academic_year':'2026/27'},{'study_mode':'part_time'},{'comparison_period':'annual'}]:assert query(c,s,answers,overrides=overrides)[0]['scholarship']==0
 wrong=query(c,s,basis='annual');assert len(wrong)==1 and wrong[0]['fee_available'] is False
 # The two unresolved advertised routes remain unverified and quote-free.
 for cid in ['C_UK010_46','C_UK010_86']:
    c=Course.objects.get(pk=cid)
    for basis in ['annual','programme_total']:
        row=query(c,None,basis=basis)[0];assert row['fee_available'] is False and row['fee_verified'] is False
        for key in ['tuition_fee','scholarship','net_tuition','tuition_deposit']:assert row.get(key) is None,(cid,key,row)
 for cid in ['C_UK010_53','C_UK010_52']:
    c=Course.objects.get(pk=cid);assert not c.is_active and not query(c,None)
 for destination in ['UK','IE','DE']:
    request=factory.get('/api/compare-tuition/',{'destination':destination,'programme':'UG','subject':'Other','comparison_basis':'annual'});request.session={}
    def broad():
        global calls
        calls+=1;r=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
        if hasattr(r,'render'):r.render()
        assert r.status_code==200
        return {x['course_id']:x for x in json.loads(r.content)['results'] if x['university_id']!='UK010'}
    old=broad()
    with patch.object(A,'apply_results',side_effect=lambda results:results):new=broad()
    assert old==new
assert A.status_for(D.CID,specs[D.CID],date(2026,11,15))['status']=='availability_needs_recheck'
assert A.status_for(D.CID,{**specs[D.CID],'intake_year':2028},date(2026,10,31))['status']=='scope_needs_recheck'
assert snapshot()==before,'Database writes during read-only verification'
print('PASS:',calls,'real comparison API calls; 55 verified scope guards, W410 preserved, original past-intake suppression, EUR programme totals, conditional alumni scope/stacking checks, pending routes quote-free, retired rows absent. No writes. Fixed assessment test date: 31 October 2026; live expiry remains active.')
