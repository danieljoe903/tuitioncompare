"""Read-only verification using the project's real comparison endpoint."""
import json,copy
from datetime import date
from unittest.mock import patch
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource,Scholarship,ScholarshipRule,DepositPolicy,TuitionUpdateAudit
from app.scraping.uk.bimm import w410 as W,intake_availability as A
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm.remaining47 import country_for
specs=comparison_manifest();assert len(specs)==54 and W.CID in specs,'Install connector and import W410 first.'
factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
models=[Course,Tuition,TuitionSource,Scholarship,ScholarshipRule,DepositPolicy,TuitionUpdateAudit]
def snapshot():return {m.__name__:list(m.objects.order_by(m._meta.pk.name).values()) for m in models}
before=snapshot()
def query(c,s,answers=None,unfiltered=False,basis=None):
    global calls
    params={'destination':country_for(c) or 'UK','programme':c.level,'subject':c.title,'comparison_basis':basis or ('programme_total' if s['fee_basis']=='full_time_course_fee' else 'annual')}
    request=factory.get('/api/compare-tuition/',params);request.session={}
    if answers is not None:request.session={'scholarship_eligibility':{'UK010':{c.pk:{**{k:s[k] for k in ['academic_year','currency','study_mode','intake_year','comparison_period']},'answers':answers}}}}
    def run():
        global calls
        calls+=1;response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
        if hasattr(response,'render'):response.render()
        assert response.status_code==200,response.content[:500]
        return [r for r in json.loads(response.content)['results'] if r['course_id']==c.pk]
    if unfiltered:
        with patch.object(A,'apply_results',side_effect=lambda results:results):return run()
    return run()
common={k:True for k in ['offer_scope_confirmed','international_fee_status_confirmed','offer_accepted','award_confirmed','tuition_reduction_confirmed','comparison_period_confirmed','qualifying_bimm_award_completed','qualifying_bimm_or_metfilm_award_completed']};common['other_discount_or_scholarship']=False
# Freeze only the test date, so these fixed assessment tests remain reproducible.
# Real runtime continues to use today's Lagos date and its evidence expiry guards.
with patch.object(A,'today_local',return_value=date(2026,10,31)):
 for cid,s in specs.items():
    c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');assert fee_error(t,TuitionSource.objects.filter(tuition=t).first()) is None,cid
    decision=A.status_for(cid,s)
    for answers in [None,{**common,'award_key':'creative_futures','confirmed_award_amount':'1000','deposit_confirmed_for_offer':True,'deposit_deadline_confirmed':True,'confirmed_deposit_amount':'4000','confirmed_deposit_deadline':str(s['intake_year'])+'-08-15'},{**common,'award_key':'early_acceptance','confirmed_award_amount':'2000','other_discount_or_scholarship':True}]:
        old=query(c,s,answers,True);new=query(c,s,answers);assert len(old)==len(new)==1,cid
        old,new=old[0],new[0];assert new['registration_status']==decision['status'],cid
        if decision['eligible_for_current_comparison']:
            for k,v in old.items():assert new[k]==v,(cid,k,'current-route calculation changed')
        else:
            assert new['fee_available'] is False and all(new.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']),cid
        if cid==W.CID:
            assert new['fee_verified'] is True and new['fee_available'] is True
            from decimal import Decimal
            assert Decimal(str(new['tuition_fee']))==Decimal('23950') and Decimal(str(new['net_tuition']))==Decimal('23950'),new
            assert Decimal(str(new['scholarship']))==0 and new['tuition_deposit'] is None,new
            assert new['published_provisional'] is True and 'year one only' in new['fee_note'].casefold(),new
            assert new['eligibility_questions']=={'scholarship':[],'deposit':[]}
            assert new['scholarship_status']==new['deposit_status']=='awaiting_confirmation' and new['fee_study_year']==1 and new['second_year_fee_verified'] is False
 c=Course.objects.get(pk=W.CID);s=specs[W.CID]
 for key,amount in [('regional','6000'),('early_acceptance','2000'),('creative_futures','1000')]:
    rows=query(c,s,{**common,'award_key':key,'confirmed_award_amount':amount,'eu_eea_swiss_passport_confirmed':True,'outside_eu_eea_confirmed':True,'deposit_requirement_satisfied':True,'not_deferred':True,'offer_accepted_on':'2026-08-01','deposit_requirement_satisfied_on':'2026-08-01','deposit_confirmed_for_offer':True,'deposit_deadline_confirmed':True,'funding_type':'self_funded','confirmed_deposit_amount':'4000','confirmed_deposit_deadline':'2027-08-01'})
    assert rows[0]['scholarship']==0 and rows[0]['tuition_deposit'] is None
 wrong=query(c,s,basis='programme_total');assert len(wrong)==1 and wrong[0]['fee_available'] is False,'Year-one fee was treated as programme total.'
 for current in [date(2026,10,30),date(2026,11,15),date(2027,9,1)]:
    rows=A.apply_results([{'university_id':'UK010','course_id':W.CID,'fee_verified':True,'tuition_fee':23950,'scholarship':0,'net_tuition':23950}],today=current)
    assert rows[0]['fee_available'] is False and rows[0]['tuition_fee'] is None
 assert A.status_for(W.CID,{**s,'intake_year':2028},date(2026,10,31))['status']=='scope_needs_recheck'
 for destination in ['UK','IE','DE']:
    request=factory.get('/api/compare-tuition/',{'destination':destination,'programme':'UG','subject':'Other','comparison_basis':'annual'});request.session={}
    def broad():
        global calls
        calls+=1;response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
        if hasattr(response,'render'):response.render()
        assert response.status_code==200
        return {r['course_id']:r for r in json.loads(response.content)['results'] if r['university_id']!='UK010'}
    normal=broad()
    with patch.object(A,'apply_results',side_effect=lambda results:results):original=broad()
    assert normal==original
probe={'university_id':'UK999','course_id':'other','tuition_fee':12345,'net_tuition':10000,'tuition_deposit':2000}
assert A.apply_results([probe])[0] is probe
assert snapshot()==before,'Database changed during read-only tests'
print('PASS:',calls,'real comparison API calls; original 53 plus W410 fee guards, past-intake suppression, provisional year-one scope, no inherited award/deposit, evidence expiry and scope-change checks. No writes. Test assessment date: 31 October 2026; live expiry guards remain active.')
