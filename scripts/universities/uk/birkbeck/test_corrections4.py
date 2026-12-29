"""Read-only API, receipt, funding and duplicate-reference regression after all four imports."""
import copy,json,re
from datetime import date,timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import patch
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from pathlib import Path
from app.models import Course,University,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.birkbeck import core as B,corrections4 as C,corrections5 as C5
models=[Course,University,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy]
def snapshot():return {m.__name__:list(m.objects.order_by(m._meta.pk.name).values()) for m in models}
def no_writes(execute,sql,params,many,context):
    assert re.match(r'^\s*(SELECT|PRAGMA|EXPLAIN)\b',sql,re.I),sql[:120]
    return execute(sql,params,many,context)
before=snapshot();factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
specs=C.manifest();assert len(B.manifest())==65 and len(B.comparison_manifest())==74 and len(specs)==4
checked=max(date.fromisoformat(TuitionSource.objects.get(tuition__course_id=cid,tuition__residency='INTL').raw_fees['evidence']['checked_on']) for cid in specs)
def application(s):
    a={k:s[k] for k in ['course_id','academic_year','intake_year','intake_month','qualification','study_mode','delivery']};a.update(deadline_category='student_visa_differential_evidence',category_confirmed=True,confirmation_source_url='https://www.bbk.ac.uk/international/entry-requirements',checked_on=checked.isoformat(),valid_until=min(checked+timedelta(days=7),date(2026,11,9)).isoformat());return {'application_eligibility':{'UK011':{s['course_id']:a}}}
def api(c,s=None,session=None,params=None,destination='UK'):
    global calls
    q={'destination':destination,'programme':c.level,'subject':c.title,'comparison_basis':'annual'}
    if s:q.update(study_mode=s['study_mode'],delivery=s['delivery'])
    q.update(params or {});request=factory.get('/api/compare-tuition/',q);request.session=session if session is not None else application(s) if s and s['intake_month']=='January' else {};response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1
    assert response.status_code==200,response.content[:400]
    return [r for r in json.loads(response.content)['results'] if r['course_id']==c.pk]
def unavailable(rows):
    assert len(rows)==1,rows;r=rows[0];assert r['fee_available'] is False,r
    for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']:assert r.get(k) is None,(k,r)
    assert r['eligibility_questions']=={'scholarship':[],'deposit':[]}
with connection.execute_wrapper(no_writes),patch.object(B,'today_local',return_value=checked):
    for cid,s in B.comparison_manifest().items():
        c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');src=TuitionSource.objects.get(tuition=t);assert B.fee_error(t,src) is None,(cid,B.fee_error(t,src));r=api(c,s)[0]
        assert r['fee_available'] and r['fee_verified'],(cid,r);assert Decimal(str(r['tuition_fee']))==Decimal(s['amount']);assert r['net_tuition']==r['tuition_fee'] and r['scholarship']==0 and r['tuition_deposit'] is None
        assert r['study_mode']==s['study_mode'] and r['intake_month']==s['intake_month'] and r['academic_year']==s['academic_year'];assert r['eligibility_questions']=={'scholarship':[],'deposit':[]}
        if cid not in specs:
            old=api(c,s)
            with patch.object(C,'fee_error',return_value='new-four regression sentinel'):assert api(c,s)==old,cid
    for cid,s in specs.items():
        c=Course.objects.get(pk=cid)
        for bad in [{'academic_year':'2026/27'},{'intake_month':'January'},{'intake_year':'2026'},{'study_mode':'part_time'},{'delivery':'online'},{'study_year':'2'},{'comparison_basis':'programme_total'},{'qualification':'PG Cert'}]:unavailable(api(c,s,params=bad))
        for future in [checked+timedelta(days=15),date(2027,10,1)]:
            with patch.object(B,'today_local',return_value=future):unavailable(api(c,s))
        answers={k:True for k in ['offer_scope_confirmed','international_fee_status_confirmed','award_confirmed','tuition_reduction_confirmed','eligibility_confirmed','scheme_terms_confirmed_for_intake','comparison_period_confirmed']};answers.update(other_discount_or_scholarship=False,award_key='individual_offer',award_letter_reference='TEST-OFFER',confirmed_award_source_url='https://www.bbk.ac.uk/student-services/financial-support/international',award_verified_on=checked.isoformat(),award_valid_until=(checked+timedelta(days=7)).isoformat(),confirmed_award_amount='1000')
        entry={k:s[k] for k in ['academic_year','currency','study_mode','delivery','intake_year','intake_month','qualification','comparison_period','study_year']};entry['answers']=answers;session={'scholarship_eligibility':{'UK011':{cid:entry}}};row=api(c,s,session=session)[0];assert row['scholarship']==1000 and Decimal(str(row['net_tuition']))==Decimal(s['amount'])-1000
        for change in [{'delivery':'online'},{'study_mode':'part_time'},{'intake_year':2026},{'qualification':'PG Cert'},{'academic_year':'2026/27'}]:
            bad=copy.deepcopy(session);bad['scholarship_eligibility']['UK011'][cid].update(change);assert api(c,s,session=bad)[0]['scholarship']==0
        for change in [{'award_key':'lifelong_learning'},{'other_discount_or_scholarship':True},{'award_confirmed':False},{'confirmed_award_amount':'NaN'}]:
            bad=copy.deepcopy(session);bad['scholarship_eligibility']['UK011'][cid]['answers'].update(change);assert api(c,s,session=bad)[0]['scholarship']==0
        dep=copy.deepcopy(session);dep['scholarship_eligibility']['UK011'][cid]['answers'].update(student_visa_required=True,deposit_confirmed_for_offer=True,deposit_terms_confirmed_for_intake=True,deposit_deadline_confirmed=True,full_funding_exemption_confirmed=False,confirmed_deposit_amount='5000',confirmed_deposit_deadline=(checked+timedelta(days=20)).isoformat());d=api(c,s,session=dep)[0];assert d['tuition_deposit']==5000 and d['net_tuition']==row['net_tuition']
        dep['scholarship_eligibility']['UK011'][cid]['answers']['full_funding_exemption_confirmed']=True;assert api(c,s,session=dep)[0]['tuition_deposit'] is None
        original=C.fee_error
        def changed_scope(t,source):
            t.course.ucas_cao_code='Unreviewed';return original(t,source)
        with patch.object(C,'fee_error',side_effect=changed_scope):unavailable(api(c,s))
    # All 34 remaining records, including both duplicate candidates, stay quote-free.
    for c in Course.objects.filter(university_id='UK011').exclude(pk__in=B.comparison_manifest()):
        for basis in ['annual','programme_total']:unavailable(api(c,params={'comparison_basis':basis}))
    for cid,s in C5.manifest().items():
        c=Course.objects.get(pk=cid)
        if s['intake_month']=='January':
            unavailable(api(c,s,session={}))
            with patch.object(B,'today_local',return_value=date(2026,11,10)):unavailable(api(c,s))
        if s['explicit_selection_required']:unavailable(api(c,s,params={'study_mode':'','delivery':''}))
    from app.scraping.uk.bimm import core as M,remaining47 as G,intake_availability as I
    assert len(M.comparison_manifest())==55
    with patch.object(I,'today_local',return_value=date(2026,10,31)):
        for cid,s in M.comparison_manifest().items():
            c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');assert M.fee_error(t,TuitionSource.objects.get(tuition=t)) is None,cid
            params={'comparison_basis':'programme_total' if s['fee_basis']=='full_time_course_fee' else 'annual'};old=api(c,params=params,destination=G.country_for(c) or 'UK')
            with patch.object(C,'fee_error',return_value='new-four regression sentinel'):assert api(c,params=params,destination=G.country_for(c) or 'UK')==old,cid
    output=StringIO();call_command('review_birkbeck_duplicate_references',stdout=output)
    for pair in C.plan()['duplicate_pairs']:
        assert Course.objects.get(pk=pair['course_id']).is_active and Course.objects.get(pk=pair['canonical_candidate']).is_active
assert snapshot()==before,'Read-only regression changed database records.'
print(f'PASS: {calls} real comparison API calls; 74 Birkbeck and 55 BIMM receipt guards, original 70 results preserved, 34 pending quote-free, qualification/intake/mode mismatches, confirmed awards and tuition-credit deposits, expiry, retained January guards and duplicate pairs, no database writes. Fixed regression assessment: {checked}; no live source recheck by tests.')
