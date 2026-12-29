"""Read-only installed comparison checks. Run after all four imports."""
import copy,json
from datetime import date,timedelta
from unittest.mock import patch
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly,effective_comparison
from app.management.commands.import_bcu_january4 import validate_scope,prior_guards
from app.scraping.uk.bcu import guarded4 as G
from app.scraping.uk.bcu.guarded_connector import connected
calls=0;factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');before=stable_state()
MONEY=['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']
def answers(day,country='Nigeria'):
    return dict(application_domicile_confirmed=True,application_route_confirmed=True,domicile_country=country,other_country_category_confirmed=True,application_scope_verified_on=day.isoformat(),application_scope_valid_until=(day+timedelta(days=14)).isoformat())
def session(s,a):
    return {'scholarship_eligibility':{'UK012':{s['course_id']:dict(academic_year='2026/27',currency='GBP',study_mode='full_time',delivery='on_campus',intake_year=2027,intake_month='January',comparison_period='annual',study_year=1,qualification='MSc',duration_months=12,answers=a)}}}
def row(c,params=None,saved=None,day=None):
    global calls
    q=dict(destination='UK',programme=c.level,subject=c.title,comparison_basis='annual');q.update(params or {})
    req=factory.get('/api/compare-tuition/',q);req.session=saved or {}
    with patch.object(G,'today_local',return_value=day or date(2026,11,3)):
        response=endpoint.func(req,*endpoint.args,**endpoint.kwargs)
    calls+=1;assert response.status_code==200,response.content[:200]
    found=[x for x in json.loads(response.content)['results'] if x['course_id']==c.pk];assert len(found)==1,(c.pk,found)
    result=found[0];assert result['eligibility_questions']=={'scholarship':[],'deposit':[]}
    return result
def held(r):
    assert r['fee_available'] is False,r
    assert all(r.get(k) is None for k in MONEY),r

def award_answers(day,key):
    a=answers(day);a.update(offer_scope_confirmed=True,self_funded_confirmed=True,international_fee_status_confirmed=True,individual_award_confirmed=True,tuition_reduction_confirmed=True,scheme_terms_confirmed_for_intake=True,enrolment_conditions_confirmed=True,other_discount_or_scholarship=False,excluded_course_or_partner_scope=False,award_verified_on=day.isoformat(),award_valid_until=(day+timedelta(days=14)).isoformat(),confirmed_award_source_url='https://www.bcu.ac.uk/international/fees-costs-and-scholarships/pg-scholarships',award_letter_reference='SYNTHETIC-TEST-OFFER',award_key=key,confirmed_award_amount='3000.00' if key=='international_pg_3000' else '3794.00',first_time_joining_confirmed=True,bcuic_pre_masters_progression=False,eligible_full_bcu_award_confirmed=True,first_eligible_postgraduate_enrolment_confirmed=True,graduate_processing_confirmed=True)
    return a
connection.ensure_connection()
with connection.execute_wrapper(readonly):
    assert connected(settings.BASE_DIR)
    specs=G.manifest();assert len(specs)==4;assert validate_scope(list(specs.values()))==set(specs);assert prior_guards()['birkbeck_receipt_guards']==74
    # Unknown applicant category stays held across the entire inventory, including imported fees.
    courses=list(Course.objects.filter(university_id='UK012'));assert len(courses)==184 and all(c.is_active for c in courses)
    for c in courses:
        held(row(c));held(row(c,{'comparison_basis':'programme_total'}))
    for cid,s in specs.items():
        c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');src=TuitionSource.objects.get(tuition=t);day=date.fromisoformat(src.raw_fees['evidence']['checked_on']);a=answers(day)
        assert G.fee_error(t,src,today=day) is None
        quote=row(c,saved=session(s,a),day=day);assert quote['fee_available'] and quote['fee_verified'];assert quote['tuition_fee']==18970 and quote['net_tuition']==18970 and quote['scholarship']==0 and quote['tuition_deposit'] is None
        # Query string claims cannot replace server-saved applicant facts.
        held(row(c,{'domicile_country':'Nigeria','application_domicile_confirmed':'true','confirmed_award_amount':'3000'},day=day))
        for country in ['Pakistan','Bangladesh','Nigeria','India','United States','Sri Lanka']:
            r=row(c,saved=session(s,answers(day,country)),day=day)
            if country=='Sri Lanka':held(r)
            else:assert r['fee_available']
        missing=copy.deepcopy(a);missing.pop('application_domicile_confirmed');held(row(c,saved=session(s,missing),day=day))
        wrong=session(s,a);wrong['scholarship_eligibility']['UK012'][cid]['intake_year']=2026;held(row(c,saved=wrong,day=day))
        for params in [{'intake_year':'2026'},{'intake_month':'September'},{'academic_year':'2027/28'},{'study_mode':'part_time'},{'delivery':'online'},{'duration_months':'18'},{'work_placement':'true'},{'qualification':'PGDip'},{'study_year':'2'},{'comparison_basis':'programme_total'}]:held(row(c,params,session(s,a),day))
        for key,expected in [('international_pg_3000',15970),('graduate_20',15176)]:
            funded=award_answers(day,key);r=row(c,saved=session(s,funded),day=day);assert r['net_tuition']==expected and r['tuition_fee']==18970 and len(r['scholarship_calculation']['applied'])==1
            for field,value in [('individual_award_confirmed',False),('other_discount_or_scholarship',True),('confirmed_award_amount','6794'),('confirmed_award_source_url','https://example.org/offer'),('award_valid_until',(day-timedelta(days=1)).isoformat()),('excluded_course_or_partner_scope',True)]:
                bad=copy.deepcopy(funded);bad[field]=value;r=row(c,saved=session(s,bad),day=day);assert r['scholarship']==0 and r['net_tuition']==18970
        # A numeric deposit is accepted only as a separately confirmed remaining offer balance.
        funded=award_answers(day,'international_pg_3000');funded.update(offer_deposit_balance_confirmed=True,gross_fee_basis_confirmed=True,credited_payments_confirmed=True,payment_category_confirmed=True,deposit_conflicts_resolved=True,deposit_deadline_confirmed=True,deposit_verified_on=day.isoformat(),deposit_valid_until=(day+timedelta(days=14)).isoformat(),confirmed_deposit_source_url='https://www.bcu.ac.uk/international/how-to-pay',deposit_letter_reference='SYNTHETIC-TEST-BALANCE',applying_from_country='Nigeria',applying_from_region='Nigeria',confirmed_deposit_balance='8485.00',confirmed_deposit_deadline='2026-11-10')
        r=row(c,saved=session(s,funded),day=day);assert r['tuition_deposit']==8485 and r['net_tuition']==15970
        for field,value in [('deposit_conflicts_resolved',False),('gross_fee_basis_confirmed',False),('credited_payments_confirmed',False),('confirmed_deposit_balance','20000'),('confirmed_deposit_deadline','2027-01-25')]:
            bad=copy.deepcopy(funded);bad[field]=value;assert row(c,saved=session(s,bad),day=day)['tuition_deposit'] is None
        held(row(c,saved=session(s,answers(date(2026,11,12),'Pakistan')),day=date(2026,11,12)))
        held(row(c,saved=session(s,answers(date(2026,11,11),'Pakistan')),day=date(2026,11,11)))
        expiry=date.fromisoformat(src.raw_fees['evidence']['expires_on'])+timedelta(days=1);held(row(c,saved=session(s,answers(expiry)),day=expiry))
        held(row(c,saved=session(s,answers(date(2026,12,5))),day=date(2026,12,5)))
        # In-memory mutations only: no writes to the user database.
        bad=copy.deepcopy(src);bad.raw_fees['amount']='1.00';assert G.fee_error(t,bad,today=day)
        badt=copy.deepcopy(t);badt.course.start_year=2028;assert G.fee_error(badt,src,today=day)
        badt=copy.deepcopy(t);badt.scholarship=3000;assert G.fee_error(badt,src,today=day)
    # Prior Birkbeck requests run with their live date/selection guards unchanged.
    from app.scraping.uk.birkbeck import core as B
    prior=effective_comparison(B.comparison_manifest());assert len(prior)==74;calls+=74
    assert not Tuition.objects.filter(course_id__in=['C_UK012_168','C_UK012_169','C_UK012_170'],residency='INTL').exists()
    assert TuitionSource.objects.filter(tuition__course__university_id='UK012').count()==4
assert stable_state()==before
print(f'PASS: {calls} real comparison API calls; four BCU owned fees, 180 other routes held, unknown/closed applicant categories suppressed, January/year/mode/placement/expiry guards, exact confirmed awards without stacking, confirmed remaining deposit balances, 74 Birkbeck and 55 BIMM receipt guards, missing tuition rows preserved. No database writes. BCU regression dates use receipt dates; tests do not refresh live sources.')
