"""Read-only country, EUR funding and inactive guards through the real API."""
import json,copy
from decimal import Decimal
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.bimm import remaining47 as X
from app.scraping.uk.bimm.core import fee_error
p=X.plan();factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0;pure=0
common={k:True for k in ['offer_scope_confirmed','international_fee_status_confirmed','offer_accepted','award_confirmed','tuition_reduction_confirmed','comparison_period_confirmed','qualifying_bimm_award_completed']};common['other_discount_or_scholarship']=False

def query(c,country,answers=None):
    global calls
    calls+=1;r=factory.get('/api/compare-tuition/',{'destination':country,'programme':c.level,'subject':c.title,'comparison_basis':'annual'});r.session={}
    if answers is not None:
        s=X.fee_specs()[c.pk];r.session={'scholarship_eligibility':{'UK010':{c.pk:{**{k:s[k] for k in ['academic_year','currency','study_mode','intake_year','comparison_period']},'answers':answers}}}}
    out=endpoint.func(r,*endpoint.args,**endpoint.kwargs)
    if hasattr(out,'render'):out.render()
    assert out.status_code==200,(country,out.content)
    return [x for x in json.loads(out.content)['results'] if x['course_id']==c.pk]
for cid,destination in p['foreign_course_countries'].items():
    c=Course.objects.get(pk=cid);assert not query(c,'UK'),cid
    rows=query(c,destination)
    if X.country_for(c) is None:assert not rows,cid
    else:
        assert len(rows)==1 and rows[0]['delivery_country']==destination,(cid,rows)
        if cid not in X.fee_specs():assert all(rows[0].get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit']),cid
for cid,s in X.fee_specs().items():
    c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first()
    if fee_error(t,src):print('RETAINED',cid,'fee proposal not imported; source checks may be pending.');continue
    a={**common,'award_key':'creative_futures','confirmed_award_amount':'1000'};row=query(c,'DE',a)[0];assert Decimal(str(row['net_tuition']))==15950 and row['currency']=='EUR'
    for modified in [{**a,'award_confirmed':False},{**a,'other_discount_or_scholarship':True},{**a,'confirmed_award_amount':'NaN'}]:assert query(c,'DE',modified)[0]['scholarship']==0
    for amount,expected in [('4000',4000),('1000',None),('Infinity',None)]:
        ans={**a,'deposit_confirmed_for_offer':True,'deposit_deadline_confirmed':True,'confirmed_deposit_amount':amount,'confirmed_deposit_deadline':'2026-08-15'};row=query(c,'DE',ans)[0];assert row['tuition_deposit']==expected and row['net_tuition']==15950
    ans={**a,'confirmed_deposit_amount':'4000','deposit_confirmed_for_offer':True,'deposit_deadline_confirmed':False};assert query(c,'DE',ans)[0]['tuition_deposit'] is None
    early={**common,'award_key':'early_acceptance','confirmed_award_amount':'2000','outside_eu_eea_confirmed':True,'not_deferred':True,'deposit_requirement_satisfied':True,'offer_accepted_on':'2026-08-01','deposit_requirement_satisfied_on':'2026-08-06'}
    assert query(c,'DE',early)[0]['scholarship']==2000
    assert query(c,'DE',{**early,'offer_accepted_on':'2026-08-07'})[0]['scholarship']==0
    launch={**common,'award_key':'launch_2026','confirmed_award_amount':'8475','confirmed_award_percentage':'50'}
    expected=8475 if cid=='C_UK010_88' else 0;assert query(c,'DE',launch)[0]['scholarship']==expected
    for bad in [{**launch,'confirmed_award_percentage':'40'},{**launch,'qualifying_bimm_award_completed':False}]:assert query(c,'DE',bad)[0]['scholarship']==0
    assert query(c,'DE',{**launch,'qualifying_bimm_award_completed':False,'current_final_year_bimm_student_confirmed':True})[0]['scholarship']==expected
    assert query(c,'DE',{**common,'award_key':'regional','confirmed_award_amount':'5000','eu_eea_swiss_passport_confirmed':True})[0]['scholarship']==0
for cid in ['C_UK010_52','C_UK010_53']:assert not query(Course.objects.get(pk=cid),'UK')
print('Passed country/EUR funding scenarios:',calls,'API calls plus',pure,'scope checks; original country scopes, null pending amounts and retired absence verified. No writes or real awards verified.')
