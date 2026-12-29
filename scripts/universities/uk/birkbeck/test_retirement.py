"""Read-only verification after both duplicate retirements. No restore/write is performed."""
import json,re
from datetime import date,timedelta
from decimal import Decimal
from unittest.mock import patch
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.birkbeck import core as B,corrections4 as C4,corrections5 as C5,retirement_audit as A,retirement_service as S

def readonly(execute,sql,params,many,context):
    assert re.match(r'^\s*(SELECT|PRAGMA|EXPLAIN)\b',sql,re.I),sql[:120]
    return execute(sql,params,many,context)
original=A.preservation();current=A.course_rows(A.candidate_ids());finance=A.candidate_finance();factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
assert len(current)==2 and all(c['is_active'] is False for c in current)
receipt_path,receipt=S.latest_matching_receipt(current);assert receipt['candidate_financial_hashes']==finance

def context(s,day):
    a={k:s[k] for k in ['course_id','academic_year','intake_year','intake_month','qualification','study_mode','delivery']};a.update(deadline_category='student_visa_differential_evidence',category_confirmed=True,confirmation_source_url='https://www.bbk.ac.uk/international/entry-requirements',checked_on=day.isoformat(),valid_until=min(day+timedelta(days=7),date(2026,11,9)).isoformat());return {'application_eligibility':{'UK011':{s['course_id']:a}}}
def query(c,s=None,day=None,params=None,session=None):
    global calls
    q={'destination':'UK','programme':c.level,'subject':c.title,'comparison_basis':'annual'}
    if s:q.update(study_mode=s['study_mode'],delivery=s['delivery'])
    q.update(params or {});r=factory.get('/api/compare-tuition/',q);r.session=session if session is not None else context(s,day) if s and s['intake_month']=='January' else {};response=endpoint.func(r,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200,response.content[:300]
    return [row for row in json.loads(response.content)['results'] if row['course_id']==c.pk]
def no_quote(rows):
    assert len(rows)==1 and rows[0]['fee_available'] is False,rows
    for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']:assert rows[0].get(k) is None,(k,rows)
with connection.execute_wrapper(readonly):
    guards=A.fee_guards();assert guards['receipt_guards_passed']==74
    assert Course.objects.filter(university_id='UK011').count()==108
    assert Course.objects.filter(university_id='UK011',is_active=True).count()==106
    assert all(Course.objects.get(pk=cid).is_active for cid in A.canonical_ids())
    specs=B.comparison_manifest();assert len(specs)==74
    for cid,s in specs.items():
        c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');src=TuitionSource.objects.get(tuition=t);day=date.fromisoformat(src.raw_fees['evidence']['checked_on'])
        with patch.object(B,'today_local',return_value=day):
            assert B.fee_error(t,src) is None,cid;rows=query(c,s,day);assert len(rows)==1 and rows[0]['fee_available'] and rows[0]['fee_verified'],(cid,rows);row=rows[0]
            assert Decimal(str(row['tuition_fee']))==Decimal(s['amount']) and row['net_tuition']==row['tuition_fee'];assert row['scholarship']==0 and row['tuition_deposit'] is None
            assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
            if s['intake_month']=='January':
                no_quote(query(c,s,day,session={}))
                with patch.object(B,'today_local',return_value=date(2026,11,10)):no_quote(query(c,s,day))
            if s.get('explicit_selection_required'):no_quote(query(c,s,day,params={'study_mode':'','delivery':''}))
        if cid in A.canonical_ids():
            with patch.object(B,'today_local',return_value=day+timedelta(days=15)):no_quote(query(c,s,day))
    pending=Course.objects.filter(university_id='UK011',is_active=True).exclude(pk__in=specs);assert pending.count()==32
    for c in pending:
        for basis in ['annual','programme_total']:no_quote(query(c,params={'comparison_basis':basis}))
    for cid in A.candidate_ids():
        c=Course.objects.get(pk=cid)
        for basis in ['annual','programme_total']:assert query(c,params={'comparison_basis':basis})==[]
    from app.scraping.uk.bimm import core as M,intake_availability as I
    assert len(M.comparison_manifest())==55
    with patch.object(I,'today_local',return_value=date(2026,10,31)):
        for cid in M.comparison_manifest():
            t=Tuition.objects.get(course_id=cid,residency='INTL');assert M.fee_error(t,TuitionSource.objects.get(tuition=t)) is None,cid
assert A.preservation()==original and A.course_rows(A.candidate_ids())==current and A.candidate_finance()==finance,'Read-only verification changed database records.'
print(f'PASS: {calls} real comparison API calls; 74 Birkbeck and 55 BIMM receipt guards, canonical rows active, both duplicate IDs absent from comparison, 32 active pending routes quote-free, all linked financial/source/audit rows retained, owned recovery receipt valid, expiry/January/mode guards active, no database writes. API checks use each fee receipt date, not a live source recheck. Recovery receipt: {receipt_path}')
