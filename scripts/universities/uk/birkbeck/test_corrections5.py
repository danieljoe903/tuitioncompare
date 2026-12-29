"""Read-only regression for original 65 routes plus the five guarded corrections."""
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
    for c in Course.objects.filter(university_id='UK011').exclude(pk__in=B.comparison_manifest()):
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
print(f'PASS: {calls} real comparison API calls; 65 Birkbeck and original 55 BIMM fee guards, 38 unresolved routes quote-free, scoped confirmed awards, conditional deposit, expiry, request/scope mismatches and no database writes. Birkbeck receipt-date regression: {assessment_date}; BIMM fixed assessment date: 31 October 2026. Live expiry remains active; tests do not recheck sources.')

from app.scraping.uk.birkbeck import corrections5 as C5
from django.db import connection
from decimal import Decimal
from datetime import date,timedelta
from django.test import RequestFactory
from django.urls import resolve
import re,hashlib,tempfile
from pathlib import Path
from django.conf import settings
from unittest.mock import patch

specs5=C5.manifest();assert len(specs5)==5 and len(B.comparison_manifest())==70
before5=snapshot();base_calls=calls
receipt_date=max(date.fromisoformat(TuitionSource.objects.get(tuition__course_id=cid,tuition__residency='INTL').raw_fees['evidence']['checked_on']) for cid in specs5)
# Date-controlled regression only. Runtime deadline/expiry guards are never disabled by installation.
def context(s,**overrides):
    today=receipt_date;a={k:s[k] for k in ['course_id','academic_year','intake_year','intake_month','qualification','study_mode','delivery']};a.update(deadline_category='student_visa_differential_evidence',category_confirmed=True,confirmation_source_url='https://www.bbk.ac.uk/international/entry-requirements',checked_on=today.isoformat(),valid_until=min(today+timedelta(days=7),date(2026,11,9)).isoformat());a.update(overrides);return {'application_eligibility':{'UK011':{s['course_id']:a}}}
def api5(c,s,*,session=None,params=None):
    global calls
    q={'destination':'UK','programme':c.level,'subject':c.title,'comparison_basis':'annual','study_mode':s['study_mode'],'delivery':s['delivery']};q.update(params or {});request=factory.get('/api/compare-tuition/',q);request.session=session if session is not None else context(s);response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1
    assert response.status_code==200,response.content[:500]
    return [x for x in json.loads(response.content)['results'] if x['course_id']==c.pk]
def no_writes(execute,sql,params,many,context):
    assert re.match(r'^\s*(SELECT|PRAGMA|EXPLAIN)\b',sql,re.I),sql[:120]
    return execute(sql,params,many,context)
with connection.execute_wrapper(no_writes),patch.object(B,'today_local',return_value=receipt_date):
    for cid,s in specs5.items():
        c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');source=TuitionSource.objects.get(tuition=t);assert C5.fee_error(t,source) is None,(cid,C5.fee_error(t,source))
        row=api5(c,s)[0];assert row['fee_available'] and row['fee_verified'];assert Decimal(str(row['tuition_fee']))==Decimal(s['amount']);assert row['net_tuition']==row['tuition_fee'];assert row['scholarship']==0 and row['tuition_deposit'] is None
        for k in ['study_mode','delivery','intake_year','intake_month','duration_months','qualification']:assert row[k]==s[k],(cid,k,row[k],s[k])
        assert row['eligibility_questions']=={'scholarship':[],'deposit':[]};assert row['fee_study_year']==1 and row['academic_year']==s['academic_year']
        if s['delivery']=='online':assert row['campus']=='Online'
        for bad in [{'academic_year':'2025/26'},{'intake_year':'2026'},{'intake_month':'April'},{'study_year':'2'},{'study_mode':'part_time' if s['study_mode']=='full_time' else 'full_time'},{'delivery':'on_campus' if s['delivery']=='online' else 'online'},{'comparison_basis':'programme_total'},{'qualification':'PG Cert'}]:unavailable(api5(c,s,params=bad))
        if s['explicit_selection_required']:unavailable(api5(c,s,params={'study_mode':'','delivery':''}))
        if s['intake_month']=='January':
            unavailable(api5(c,s,session={}));unavailable(api5(c,s,session={},params={'deadline_category':'student_visa_differential_evidence'}))
            for change in [{'deadline_category':'student_visa_financial_documents_and_interview'},{'deadline_category':'no_student_visa'},{'category_confirmed':False},{'intake_month':'October'},{'delivery':'online'},{'valid_until':'2026-11-30'},{'checked_on':'2026-12-01'},{'confirmation_source_url':'https://example.com'}]:unavailable(api5(c,s,session=context(s,**change)))
            for day in [date(2026,11,10),date(2027,1,1)]:
                with patch.object(B,'today_local',return_value=day):unavailable(api5(c,s))
        with patch.object(B,'today_local',return_value=receipt_date+timedelta(days=15)):unavailable(api5(c,s))
        # Saved award confirmation is scoped to both mode and delivery for these corrections.
        a=dict(answers);a['award_verified_on']=receipt_date.isoformat();a['award_valid_until']=(receipt_date+timedelta(days=7)).isoformat()
        award_scope=dict(academic_year=s['academic_year'],currency='GBP',study_mode=s['study_mode'],delivery=s['delivery'],intake_year=s['intake_year'],intake_month=s['intake_month'],comparison_period='annual',study_year=1,qualification=s['qualification'],answers=a)
        session=context(s);session['scholarship_eligibility']={'UK011':{cid:award_scope}};confirmed=api5(c,s,session=session)[0];assert confirmed['scholarship']==1000 and Decimal(str(confirmed['net_tuition']))==Decimal(s['amount'])-1000,(cid,confirmed,a)
        for change in [{'delivery':'wrong'},{'study_mode':'wrong'},{'academic_year':'wrong'},{'intake_month':'wrong'},{'qualification':'PG Cert'}]:
            changed=copy.deepcopy(session);changed['scholarship_eligibility']['UK011'][cid].update(change);assert api5(c,s,session=changed)[0]['scholarship']==0
        # Online and part-time modes never acquire an inherited CAS deposit, even with prior campus answers.
        dep=copy.deepcopy(session);dep['scholarship_eligibility']['UK011'][cid]['answers'].update(student_visa_required=True,deposit_confirmed_for_offer=True,deposit_terms_confirmed_for_intake=True,deposit_deadline_confirmed=True,full_funding_exemption_confirmed=False,confirmed_deposit_amount='5000',confirmed_deposit_deadline=(receipt_date+timedelta(days=20)).isoformat())
        dr=api5(c,s,session=dep)[0]
        if s['delivery']=='online' or s['study_mode']=='part_time':assert dr['tuition_deposit'] is None
        else:assert dr['tuition_deposit']==5000 and dr['net_tuition']==confirmed['net_tuition']
        # Corrupt only objects in memory: live API and provenance must fail closed.
        original=C5.fee_error
        def scope_drift(t,source):
            t.course.duration='Unreviewed';return original(t,source)
        with patch.object(C5,'fee_error',side_effect=scope_drift):unavailable(api5(c,s))
assert snapshot()==before5,'Five-route regression changed database records.'
print(f'PASS: {calls} total real comparison API calls; original 65 and five corrected scopes, 55 BIMM guards, 38 pending routes quote-free, January category/deadline enforcement, online/part-time selection, award/deposit scope, expiry and no database writes. Fixed regression receipt date: {receipt_date}; no live source recheck by tests.')
