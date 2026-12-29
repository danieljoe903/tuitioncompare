"""Read-only real comparison endpoint checks after import. No fixture writes."""
import copy,json
from datetime import date,timedelta
from decimal import Decimal
from unittest.mock import patch
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,University,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.birkbeck import core as B

models=[University,Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy]
def snapshot():return {m.__name__:list(m.objects.order_by(m._meta.pk.name).values()) for m in models}
before=snapshot();specs=B.manifest();assert len(specs)==65
assessment_date=max(date.fromisoformat(TuitionSource.objects.get(tuition__course_id=cid,tuition__residency='INTL').raw_fees['evidence']['checked_on']) for cid in specs)
factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
def query(c,s=None,answers=None,overrides=None,params=None):
    global calls
    q={'destination':'UK','programme':c.level,'subject':c.title,'comparison_basis':'annual'};q.update(params or {})
    request=factory.get('/api/compare-tuition/',q);request.session={}
    if answers is not None and s:
        scope=dict(academic_year=s['academic_year'],currency='GBP',study_mode='full_time',intake_year=2027,intake_month=s['intake_month'],comparison_period='annual',study_year=1,qualification=s['qualification']);scope.update(overrides or {})
        request.session={'scholarship_eligibility':{'UK011':{c.pk:{**scope,'answers':answers}}}}
    response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1
    if hasattr(response,'render'):response.render()
    assert response.status_code==200,response.content[:500]
    return [r for r in json.loads(response.content)['results'] if r['course_id']==c.pk]
def unavailable(rows):
    assert len(rows)==1
    row=rows[0];assert row['fee_available'] is False,row
    for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']:assert row.get(k) is None,(k,row)
    assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}

answers={k:True for k in ['offer_scope_confirmed','international_fee_status_confirmed','award_confirmed','tuition_reduction_confirmed','eligibility_confirmed','scheme_terms_confirmed_for_intake','comparison_period_confirmed']}
answers.update(other_discount_or_scholarship=False,award_key='individual_offer',award_letter_reference='TEST-CONFIRMED-OFFER',confirmed_award_source_url='https://www.bbk.ac.uk/student-services/financial-support/international',award_verified_on=assessment_date.isoformat(),award_valid_until=(assessment_date+timedelta(days=14)).isoformat(),confirmed_award_amount='1000')
with patch.object(B,'today_local',return_value=assessment_date):
    for cid,s in specs.items():
        c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');source=TuitionSource.objects.get(tuition=t)
        assert B.fee_error(t,source) is None,(cid,B.fee_error(t,source))
        for saved in [None,{},dict(answers),{**answers,'other_discount_or_scholarship':True},{**answers,'award_key':'lifelong_learning','confirmed_award_amount':'5000'},{**answers,'confirmed_award_amount':'NaN'}]:
            row=query(c,s,saved)[0];confirmed=saved==answers
            assert row['fee_available'] is True and row['fee_verified'] is True,(cid,row)
            assert Decimal(str(row['tuition_fee']))==Decimal(s['amount'])
            assert Decimal(str(row['scholarship']))==(1000 if confirmed else 0),(cid,row)
            assert Decimal(str(row['net_tuition']))==Decimal(s['amount'])-(1000 if confirmed else 0)
            assert row['tuition_deposit'] is None
            assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
            assert row['comparison_period']=='annual' and row['fee_study_year']==1
        for scope in [{'intake_year':2026},{'intake_month':'January'},{'academic_year':'2026/27'},{'currency':'EUR'},{'study_year':2},{'study_mode':'part_time'},{'qualification':'PG Dip'}]:
            row=query(c,s,answers,overrides=scope)[0];assert row['scholarship']==0 and row['tuition_deposit'] is None
        for bad in [{'academic_year':'2026/27'},{'study_mode':'part_time'},{'comparison_basis':'programme_total'},{'study_year':'2'}]:unavailable(query(c,s,params=bad))
        with patch.object(B,'today_local',return_value=assessment_date+timedelta(days=15)):unavailable(query(c,s))
        # Corrupt only the queried in-memory object; no model save/update is used.
        original=B.fee_error
        def changed_scope(t,source):
            t.course.duration='Unreviewed duration';return original(t,source)
        with patch.object(B,'fee_error',side_effect=changed_scope):unavailable(query(c,s))
    # Conditional deposit is quoted only with exact saved offer confirmation and is not deducted from net tuition.
    c=Course.objects.get(pk='C_UK011_22');s=specs[c.pk]
    deposit_answers={**answers,'student_visa_required':True,'deposit_confirmed_for_offer':True,'deposit_terms_confirmed_for_intake':True,'deposit_deadline_confirmed':True,'full_funding_exemption_confirmed':False,'confirmed_deposit_amount':'5000','confirmed_deposit_deadline':(assessment_date+timedelta(days=30)).isoformat()}
    row=query(c,s,deposit_answers)[0];assert Decimal(str(row['tuition_deposit']))==5000 and Decimal(str(row['net_tuition']))==Decimal(s['amount'])-1000
    for bad in [{'full_funding_exemption_confirmed':True},{'student_visa_required':False},{'confirmed_deposit_amount':'3000'},{'deposit_terms_confirmed_for_intake':False}]:assert query(c,s,{**deposit_answers,**bad})[0]['tuition_deposit'] is None
    row=query(c,s,{**deposit_answers,'confirmed_award_amount':s['amount']})[0]
    assert Decimal(str(row['net_tuition']))==0 and row['tuition_deposit'] is None
    for c in Course.objects.filter(university_id='UK011').exclude(pk__in=specs):
        for basis in ['annual','programme_total']:unavailable(query(c,params={'comparison_basis':basis}))
    # Earlier university results are unaffected even if the Birkbeck guard rejects every UK011 row.
    def other_results():
        global calls
        request=factory.get('/api/compare-tuition/',{'destination':'UK','programme':'PG','subject':'a','comparison_basis':'annual'});request.session={};calls+=1
        response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
        return [r for r in json.loads(response.content)['results'] if r['university_id']!='UK011']
    previous=other_results()
    with patch.object(B,'fee_error',return_value='Birkbeck regression sentinel'):assert other_results()==previous
    from app.scraping.uk.bimm.core import comparison_manifest as bimm_manifest,fee_error as bimm_fee_error
    from app.scraping.uk.bimm import intake_availability as bimm_availability
    from app.scraping.uk.bimm.remaining47 import country_for as bimm_country
    previous_specs=bimm_manifest();assert len(previous_specs)==55
    with patch.object(bimm_availability,'today_local',return_value=date(2026,10,31)):
        for cid,s in previous_specs.items():
            c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');src=TuitionSource.objects.get(tuition=t)
            assert bimm_fee_error(t,src) is None,cid
            params={'destination':bimm_country(c) or 'UK','comparison_basis':'programme_total' if s['fee_basis']=='full_time_course_fee' else 'annual'}
            original_rows=query(c,params=params)
            with patch.object(B,'fee_error',return_value='Birkbeck regression sentinel'):assert query(c,params=params)==original_rows,cid
assert snapshot()==before,'Read-only tests changed database records.'
print(f'PASS: {calls} real comparison API calls; 65 Birkbeck and original 55 BIMM fee guards, 43 unresolved routes quote-free, scoped confirmed awards, conditional deposit, expiry, request/scope mismatches and no database writes. Birkbeck receipt-date regression: {assessment_date}; BIMM fixed assessment date: 31 October 2026. Live expiry remains active; tests do not recheck sources.')
