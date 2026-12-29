"""Read-only real API comparisons against the same original fee/funding calculations."""
import copy,json
from datetime import date
from unittest.mock import patch
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource,Scholarship,ScholarshipRule,DepositPolicy,TuitionUpdateAudit
from app.scraping.uk.bimm import intake_availability as A
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm.remaining47 import country_for
specs=comparison_manifest();assert len(specs)==53
factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
models=[Course,Tuition,TuitionSource,Scholarship,ScholarshipRule,DepositPolicy,TuitionUpdateAudit]
def snapshot():return {m.__name__:list(m.objects.order_by(m._meta.pk.name).values()) for m in models}
before=snapshot()
def query(c,s,answers=None,unfiltered=False):
    global calls
    params={'destination':country_for(c) or 'UK','programme':c.level,'subject':c.title,'comparison_basis':'programme_total' if s['fee_basis']=='full_time_course_fee' else 'annual'}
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
common={k:True for k in ['offer_scope_confirmed','international_fee_status_confirmed','offer_accepted','award_confirmed','tuition_reduction_confirmed','comparison_period_confirmed','qualifying_bimm_award_completed']};common['other_discount_or_scholarship']=False
for cid,s in specs.items():
    c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');assert fee_error(t,TuitionSource.objects.filter(tuition=t).first()) is None,cid
    decision=A.status_for(cid,s)
    for answers in [None,{**common,'award_key':'creative_futures','confirmed_award_amount':'1000','deposit_confirmed_for_offer':True,'deposit_deadline_confirmed':True,'confirmed_deposit_amount':'4000','confirmed_deposit_deadline':str(s['intake_year'])+'-08-15'},{**common,'award_key':'early_acceptance','confirmed_award_amount':'2000','other_discount_or_scholarship':True}]:
        old=query(c,s,answers,True);new=query(c,s,answers);assert len(old)==len(new)==1,cid
        old,new=old[0],new[0];assert new['registration_status']==decision['status'],cid
        if decision['eligible_for_current_comparison']:
            for k,v in old.items():assert new[k]==v,(cid,k,'advertised-route calculation changed')
        else:
            assert new['fee_available'] is False and new['fee_verified']==old['fee_verified'],cid
            assert all(new.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']),cid
            assert new['registration_message'] and new['historical_fee_verified']==old['fee_verified'],cid
# Non-BIMM responses remain byte-equivalent as data, including their calculations.
for destination in ['UK','IE','DE']:
    request=factory.get('/api/compare-tuition/',{'destination':destination,'programme':'UG','subject':'Other','comparison_basis':'annual'});request.session={}
    def broad():
        global calls
        calls+=1;response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
        if hasattr(response,'render'):response.render()
        assert response.status_code==200,response.content[:500]
        return {r['course_id']:r for r in json.loads(response.content)['results'] if r['university_id']!='UK010'}
    normal=broad()
    with patch.object(A,'apply_results',side_effect=lambda results:results):original=broad()
    assert normal==original,destination
# Explicitly prevent stale open status and automatic scope rollover.
for cid,s in specs.items():
    if s['intake_year']==2027:
        assert A.status_for(cid,s,date(2026,11,14))['status']=='availability_needs_recheck'
        assert A.status_for(cid,{**s,'intake_year':2028},date(2026,10,30))['status']=='scope_needs_recheck'
probe={'university_id':'UK999','course_id':'other','tuition_fee':12345,'net_tuition':10000,'tuition_deposit':2000}
assert A.apply_results([probe])[0] is probe,'Other-university row changed'
assert snapshot()==before,'Database changed during read-only tests'
print('PASS:',calls,'real API calls; all 53 fee guards intact; past-intake amounts suppressed; current advertised-route calculations and other universities preserved; stale/scope-change guards passed. No database writes.')
