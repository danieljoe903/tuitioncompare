"""Read-only installed checks. Works before or after the supported MBA import."""
import copy,json,tempfile
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
import requests
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
from app.management.commands.import_bcu_january4 import validate_scope,prior_guards
from app.management.commands.import_bcu_supported_mba import source_check
from app.scraping.uk.bcu import mba_supported as M,guarded4 as G
from app.scraping.uk.bcu.mba_connector import connected
assert connected(settings.BASE_DIR)
before=stable_state();calls=0;checks=0;factory=RequestFactory();endpoint=resolve('/api/compare-tuition/')
def request(c,query=None,session=None):
    global calls
    q=dict(destination='UK',programme=c.level,subject=c.title);q.update(query or {})
    req=factory.get('/api/compare-tuition/',q);req.session=session or {};response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
    rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk];assert len(rows)==1
    return rows[0]
def held(r):
    assert r['fee_available'] is False
    assert all(r.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation'])
    assert r['eligibility_questions']=={'scholarship':[],'deposit':[]}
connection.ensure_connection()
with connection.execute_wrapper(readonly):
    M.review();assert validate_scope(list(G.manifest().values()))==set(G.IDS);guards=prior_guards();assert guards['birkbeck_receipt_guards']==74 and guards['bimm_receipt_guards']==55
    for c in Course.objects.filter(university_id='UK012'):
        for basis in ['annual','programme_total']:held(request(c,{'comparison_basis':basis}))
    t=Tuition.objects.select_related('course').get(course_id=M.CID,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first();owned=bool(src and src.raw_fees.get('importer')==M.OWNER)
    if owned:
        checked=date.fromisoformat(src.raw_fees['evidence']['checked_on']);expires=src.raw_fees['evidence']['expires_on']
        answers=dict(application_scope_verified_on=checked.isoformat(),application_scope_valid_until=expires,application_domicile_confirmed=True,application_route_confirmed=True,domicile_country='Nigeria')
        scope=dict(academic_year='2026/27',currency='GBP',study_mode='full_time',delivery='on_campus',intake_year=2027,intake_month='January',comparison_period='annual',study_year=1,qualification='MBA',duration_months=15,answers=answers)
        def session(e):return {'scholarship_eligibility':{'UK012':{M.CID:e}}}
        with patch.object(G,'today_local',return_value=checked):
            assert M.fee_error(t,src,today=checked) is None
            r=request(t.course,session=session(scope));assert r['fee_available'] and r['tuition_fee']==20370 and r['scholarship']==0 and r['net_tuition']==20370 and r['tuition_deposit'] is None and r['qualification']=='MBA' and r['duration_months']==15
            for k,v in [('qualification','MSc'),('duration_months','18'),('work_placement','true'),('intake_month','September'),('academic_year','2027/28'),('comparison_basis','programme_total')]:held(request(t.course,{k:v},session(scope)))
            for key,val in [('qualification','MSc'),('duration_months',12),('intake_year',2028)]:
                wrong=copy.deepcopy(scope);wrong[key]=val;held(request(t.course,session=session(wrong)))
            for country in ['Sri Lanka','']:
                wrong=copy.deepcopy(scope);wrong['answers']['domicile_country']=country;held(request(t.course,session=session(wrong)))
            confirmed=copy.deepcopy(scope);a=confirmed['answers']
            a.update({k:True for k in ['offer_scope_confirmed','self_funded_confirmed','international_fee_status_confirmed','individual_award_confirmed','tuition_reduction_confirmed','scheme_terms_confirmed_for_intake','enrolment_conditions_confirmed','first_time_joining_confirmed']})
            a.update(other_discount_or_scholarship=False,excluded_course_or_partner_scope=False,bcuic_pre_masters_progression=False,award_verified_on=checked.isoformat(),award_valid_until=expires,confirmed_award_source_url='https://www.bcu.ac.uk/international/fees-costs-and-scholarships/pg-scholarships',award_letter_reference='fixture-confirmed-offer',award_key='international_pg_3000',confirmed_award_amount='3000.00')
            r=request(t.course,session=session(confirmed));assert r['scholarship']==3000 and r['net_tuition']==17370 and r['tuition_deposit'] is None
            for field,value in [('other_discount_or_scholarship',True),('excluded_course_or_partner_scope',True),('confirmed_award_amount','4000'),('confirmed_award_source_url','https://example.org/award')]:
                wrong=copy.deepcopy(confirmed);wrong['answers'][field]=value;r=request(t.course,session=session(wrong));assert r['scholarship']==0 and r['net_tuition']==20370
            a.update(award_key='graduate_20',confirmed_award_amount='4074.00',eligible_full_bcu_award_confirmed=True,first_eligible_postgraduate_enrolment_confirmed=True,graduate_processing_confirmed=True)
            r=request(t.course,session=session(confirmed));assert r['scholarship']==4074 and r['net_tuition']==16296
            a.update({k:True for k in ['offer_deposit_balance_confirmed','gross_fee_basis_confirmed','credited_payments_confirmed','payment_category_confirmed','deposit_conflicts_resolved','deposit_deadline_confirmed']})
            due=M.review()['january_application_windows'][G.deadline_group(a)]['CAS_deposit_due']
            a.update(deposit_verified_on=checked.isoformat(),deposit_valid_until=expires,confirmed_deposit_source_url='https://www.bcu.ac.uk/international/how-to-pay',deposit_letter_reference='fixture-confirmed-deposit',applying_from_country='Nigeria',applying_from_region='Africa',confirmed_deposit_balance='10000.00',confirmed_deposit_deadline=due)
            r=request(t.course,session=session(confirmed));assert r['tuition_deposit']==10000 and r['deposit_calculation']['included_in_tuition']
            for value in ['0','-1','20371','NaN']:
                wrong=copy.deepcopy(confirmed);wrong['answers']['confirmed_deposit_balance']=value;assert request(t.course,session=session(wrong))['tuition_deposit'] is None
        closed=date.fromisoformat(M.review()['january_application_windows']['Ghana_India_Iran_Nepal_Nigeria_Sierra_Leone_Somalia']['applications_close'])+timedelta(days=1)
        with patch.object(G,'today_local',return_value=closed):held(request(t.course,session=session(scope)))
        with patch.object(G,'today_local',return_value=date.fromisoformat(expires)+timedelta(days=1)):held(request(t.course,session=session(scope)))
    else:held(request(t.course))
    # Test the HTTP guard with fixture responses only. It must never hide source changes.
    p=M.review();key=next(k for k in p['mba_required_source_keys'] if p['sources'][k]['url']==M.spec()['final_url']);s=p['sources'][key];raw=(Path(settings.BASE_DIR)/M.REL/s['file']).read_bytes()
    class Response:
        url=s['final_url'];content=raw
        def raise_for_status(self):pass
    with tempfile.TemporaryDirectory() as tmp,patch.object(G,'today_local',return_value=date(2026,11,3)):
        folder=Path(tmp)
        with patch('requests.get',return_value=Response()):assert source_check(key,s,folder,False)[1]['method']=='live_http_validated';checks+=1
        for old,new in [(b'20,370',b'20,371'),(b'Jan 2027',b'Jan 2028'),(b'15 Months',b'18 Months')]:
            r=Response();r.content=raw.replace(old,new)
            with patch('requests.get',return_value=r):
                try:source_check(key,s,folder,True)
                except ValueError:checks+=1
                else:raise AssertionError('Changed MBA scope accepted.')
        r=Response();r.url='https://www.bcu.ac.uk/courses/other'
        with patch('requests.get',return_value=r):
            try:source_check(key,s,folder,True)
            except ValueError:checks+=1
            else:raise AssertionError('Unexpected redirect accepted.')
        with patch('requests.get',side_effect=requests.Timeout('fixture timeout')):assert source_check(key,s,folder,True)[1]['checked_on']=='2026-11-03';checks+=1
        policy_key=next(k for k in p['mba_required_source_keys'] if k!=key);policy=p['sources'][policy_key];r=Response();r.url=policy['final_url'];r.content=(Path(settings.BASE_DIR)/M.REL/policy['file']).read_bytes()+b'<p>Policy changed</p>'
        with patch('requests.get',return_value=r):
            try:source_check(policy_key,policy,folder,True)
            except ValueError:checks+=1
            else:raise AssertionError('Changed policy accepted.')
        for status in [403,429]:
            error=requests.HTTPError('fixture status');error.response=type('ErrorResponse',(),{'status_code':status})()
            with patch('requests.get',side_effect=error):assert source_check(key,s,folder,True)[1]['method']=='reviewed_capture_after_http_failure';checks+=1
        with patch.object(G,'today_local',return_value=date(2026,11,18)),patch('requests.get',side_effect=requests.Timeout('fixture timeout')):
            try:source_check(key,s,folder,True)
            except ValueError:checks+=1
            else:raise AssertionError('Expired fallback accepted.')
        for status in [404,500]:
            error=requests.HTTPError('fixture status');error.response=type('ErrorResponse',(),{'status_code':status})()
            with patch('requests.get',side_effect=error):
                try:source_check(key,s,folder,True)
                except requests.RequestException:checks+=1
                else:raise AssertionError('HTTP failure bypassed.')
assert stable_state()==before
print(f'PASS: {calls} real comparison API calls; {checks} HTTP/source checks; supported MBA owned={owned}; original4 January/74 Birkbeck/55 BIMM receipt guards, other179 BCU scopes and15 correction holds preserved. No database writes. Receipt-date regression only; tests do not refresh live pages.')
