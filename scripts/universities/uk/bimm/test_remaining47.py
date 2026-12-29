"""Read-only actual comparison API tests; answers are synthetic, not real award checks."""
import copy,json
from decimal import Decimal
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.bimm.core import comparison_manifest as manifest,plan,fee_error,digest
from app.scraping.uk.bimm.calculation import award_amount
from app.scraping.uk.bimm.remaining47 import country_for,plan as remaining47_plan
factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');all_specs=manifest();specs={};passed=0;api_calls=0
original_ids=set(remaining47_plan()['protected_verified_ids'])
for cid,s in all_specs.items():
    ts=list(Tuition.objects.filter(course_id=cid,residency='INTL'));source=TuitionSource.objects.filter(tuition=ts[0]).first() if len(ts)==1 else None
    error=fee_error(ts[0],source) if len(ts)==1 else 'Missing/ambiguous fee'
    if error is None:specs[cid]=s
    elif cid in original_ids:raise AssertionError(cid+': original verified fee guard failed.')
common={k:True for k in ['offer_scope_confirmed','international_fee_status_confirmed','offer_accepted','award_confirmed','tuition_reduction_confirmed','comparison_period_confirmed','deposit_requirement_satisfied','not_deferred','outside_eu_eea_confirmed','qualifying_bimm_award_completed','qualifying_bimm_or_metfilm_award_completed']};common.update(other_discount_or_scholarship=False,offer_accepted_on='2026-08-01',deposit_requirement_satisfied_on='2026-08-06')
def compare(c,s,answers=None,scope_changes=None,basis=None):
    global api_calls
    api_calls+=1
    request=factory.get('/api/compare-tuition/',{'destination':country_for(c) or 'UK','programme':c.level,'subject':c.title,'comparison_basis':basis or ('programme_total' if s and s['fee_basis']=='full_time_course_fee' else 'annual')});request.session={}
    if answers is not None:
        scope={k:s[k] for k in ['academic_year','currency','study_mode','intake_year','comparison_period']};scope.update(scope_changes or {});scope['answers']=answers;request.session={'scholarship_eligibility':{'UK010':{c.pk:scope}}}
    response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
    if hasattr(response,'render'):response.render()
    assert response.status_code==200,response.content[:1000]
    rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk]
    if not c.is_active or country_for(c) is None:
        assert not rows,(c.pk,'retired course must be absent from comparison',rows)
        return None
    assert len(rows)==1,(c.pk,c.title,rows,json.loads(response.content),list(Course.objects.filter(pk=c.pk).values('title','level','is_active','university__country')))
    return rows[0]
for cid,s in specs.items():
    c=Course.objects.get(pk=cid);ts=list(Tuition.objects.filter(course=c,residency='INTL'));assert len(ts)==1,cid;assert fee_error(ts[0],TuitionSource.objects.filter(tuition=ts[0]).first()) is None,cid
    if s['funding_scope'] in ['music_2026','metstudios_2026','metstudios_design_2026']:yes={**common,'award_key':'early_acceptance','confirmed_award_amount':'2000'};amount=2000
    elif s['funding_scope'] in ['metfilm_pg_2027','berlin_music_2026']:yes={**common,'award_key':'creative_futures','confirmed_award_amount':'1000'};amount=1000
    else:yes={**common,'award_key':'early_acceptance','confirmed_award_amount':'2000'};amount=0
    for answers,scope,expected in [(None,None,0),(yes,None,amount),({},None,0),({**yes,'award_confirmed':False},None,0),({**yes,'comparison_period_confirmed':False},None,0),({**yes,'other_discount_or_scholarship':True},None,0),({**yes,'confirmed_award_amount':'NaN'},None,0),({**yes,'confirmed_award_amount':'999999'},None,0),(yes,{'academic_year':'2025/26'},0),(yes,{'currency':'GBP' if s['currency']=='EUR' else 'EUR'},0),(yes,{'study_mode':'part_time'},0),(yes,{'intake_year':2030},0),(yes,{'comparison_period':'wrong'},0)]:
        row=compare(c,s,answers,scope);gross=Decimal(s['amount']);assert row['fee_available'] is True and row['fee_verified'] is True,(cid,row)
        assert Decimal(str(row['tuition_fee']))==gross and Decimal(str(row['scholarship']))==expected and Decimal(str(row['net_tuition']))==gross-expected,(cid,row)
        assert row.get('published_provisional',False)==s.get('published_provisional',False),(cid,row)
        assert row['academic_year']==s['academic_year'] and row['fee_basis']==s['fee_basis'] and row['comparison_period']==s['comparison_period'] and row['delivery_country']==s['delivery_country'],(cid,row)
        assert row['eligibility_questions']=={'scholarship':[],'deposit':[]} and row['tuition_deposit'] is None,(cid,row);passed+=1
    opposite='annual' if s['fee_basis']=='full_time_course_fee' else 'programme_total';assert compare(c,s,basis=opposite)['fee_available'] is False;passed+=1
    if s['funding_scope'] in ['music_2026','metstudios_2026','metstudios_design_2026']:
        for kind,value,expected in [('self_funded','4000',4000),('government_loan_or_grant','1000',1000),('personal_loan','1000',None),('other_or_unknown','4000',None),('self_funded','1000',None),('self_funded','Infinity',None)]:
            a={**yes,'funding_type':kind,'deposit_confirmed_for_offer':True,'deposit_deadline_confirmed':True,'confirmed_deposit_amount':value,'confirmed_deposit_deadline':'2026-08-20'};row=compare(c,s,a);assert row['tuition_deposit']==expected,(cid,row);assert Decimal(str(row['net_tuition']))==Decimal(s['amount'])-amount;passed+=1
        assert award_amount(s,{**yes,'deposit_requirement_satisfied_on':'2026-08-07'}) is None;assert award_amount(s,{**yes,'offer_accepted_on':'2026-08-07'}) is None;passed+=2
    if s['funding_scope'] in ['music_2026','metstudios_design_2026']:
        a={**common,'award_key':'regional','confirmed_award_amount':'6000','eu_eea_swiss_passport_confirmed':True};row=compare(c,s,a);assert row['scholarship']==6000;passed+=1
        assert award_amount(s,{**a,'eu_eea_swiss_passport_confirmed':False}) is None;passed+=1
    print('PASS',cid,'fee, cohort, mode, period, confirmed/unknown award, net and deposit scope.')
for c in Course.objects.filter(university_id='UK010').exclude(pk__in=specs):
    row=compare(c,None)
    if c.is_active and country_for(c) is not None:assert row['fee_available'] is False and all(row.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit']),(c.pk,row)
    else:assert row is None,c.pk
    passed+=1
early=sum(s['funding_scope'] in ['music_2026','metstudios_2026','metstudios_design_2026'] for s in specs.values());regional=sum(s['funding_scope'] in ['music_2026','metstudios_design_2026'] for s in specs.values())
assert api_calls==13*len(specs)+6*early+regional+102 and passed-api_calls==2*early+regional,(api_calls,passed)
print('Passed BIMM read-only synthetic API scenarios:',api_calls,'plus',passed-api_calls,'funding scope checks across',len(specs),'verified fee routes and',Course.objects.filter(university_id='UK010',is_active=True).exclude(pk__in=specs).count(),'active unverified guards and',Course.objects.filter(university_id='UK010',is_active=False).count(),'inactive absence checks. No writes or real applicant award verification.')
