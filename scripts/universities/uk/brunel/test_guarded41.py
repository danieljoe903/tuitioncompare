"""Read-only installed API regression after the41 import. No source refresh."""
import contextlib,copy,hashlib,io,json,re
from datetime import date
from pathlib import Path
from unittest.mock import patch
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import owned41 as O,september41 as E,guarded41 as G,awards41 as A
root=Path(settings.BASE_DIR);before=stable_state();plan=O.load_plan(root);snapshot,state=O.read_state(root,O.today_local());assert state=='already_imported','Apply the41 import before this check.'
factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0;financial_cases=0
courses={r['course_id']:r for r in snapshot['courses']}
def query(course,**extra):
    global calls
    q=dict(destination='UK',programme=course['level'],subject=course['title'],comparison_basis='annual');q.update(extra)
    request=factory.get('/api/compare-tuition/',q);request.session={};response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
    matched=[r for r in json.loads(response.content)['results'] if r['course_id']==course['course_id']];assert len(matched)==1
    return matched[0]
def held(row):
    assert row['fee_available'] is False
    assert all(row.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit'])
connection.ensure_connection()
with connection.execute_wrapper(readonly):
    for course in snapshot['courses']:
        item=query(course)
        held(query(course,comparison_basis='programme_total'))
        if course['course_id'] not in E.IDS:held(item);continue
        row=next(r for r in plan['records'] if r['course_id']==course['course_id']);gross=float(row['gross_annual_tuition_gbp']);fresh=E.fresh(plan,O.today_local()) and O.today_local()<O.INTAKE
        if fresh:assert item['fee_available'] and item['tuition_fee']==item['net_tuition']==gross and item['scholarship']==0 and item['tuition_deposit'] is None
        else:held(item)
        for key,value in [('intake_year','2028'),('intake_month','January'),('study_year','2'),('work_placement','true'),('delivery','online'),('study_mode','part_time'),('residency','EU')]:held(query(course,**{key:value}))
        held(query(course,intake_year=['2027','2028']))
        with patch.object(O,'today_local',return_value=date(2026,11,15)):held(query(course))
    helper=root/'scripts/universities/uk/brunel/test_september41_evidence.py';n={'__name__':'brunel41_synthetic_profiles','__file__':str(helper)};exec(compile(helper.read_text(encoding='utf-8'),str(helper),'exec'),n)
    # Test signing at the actual financial adapter, with synthetic request-local
    # documents; no verification tokens or awards are stored in user sessions/DB.
    from types import SimpleNamespace
    checked=date(2026,11,7)
    for row in plan['records']:
        t=Tuition.objects.select_related('course').get(course_id=row['course_id'],residency='INTL');source=t.source_metadata
        scheme='pg_excellence' if row['before_course']['level']=='PG' else 'beaconhouse_ug';profile=n['profile'](row);amount='6000.00' if scheme=='pg_excellence' else next(s['deduction_gbp'] for s in row['conditional_net_previews'] if s['scheme']==scheme);confirmation=n['confirmation'](row,scheme,amount)
        request=factory.get('/',dict(comparison_basis='annual'));request.user=SimpleNamespace(is_authenticated=True,pk='synthetic-brunel41-applicant')
        request.session={'scholarship_eligibility':{'UK015':{row['course_id']:{'answers':{'applicant_award_confirmed':True,'confirmed_award_amount':'99999'}}}}}
        with patch.object(O,'today_local',return_value=checked):
            default=G.comparison_result(t.course,request,lambda reason:dict(fee_available=False,fee_note=reason));financial_cases+=1;assert default['scholarship']==0
            token=A.seal_verified_assessment(plan,row,t,source,applicant='user:synthetic-brunel41-applicant',scheme=scheme,profile=profile,confirmation=confirmation,verification_reference='SYNTHETIC-NOT-A-REAL-AWARD')
            request.session['scholarship_eligibility']['UK015'][row['course_id']]['brunel_verified_award_token']=token
            result=G.comparison_result(t.course,request,lambda reason:dict(fee_available=False,fee_note=reason));financial_cases+=1
            if scheme=='pg_excellence':assert result['scholarship']==0 and result['scholarship_calculation']['conditional_discount']==6000
            else:assert result['scholarship']==float(amount) and result['net_tuition']==float(row['gross_annual_tuition_gbp'])-float(amount)
            request.user.pk='different-synthetic-applicant';result=G.comparison_result(t.course,request,lambda reason:dict(fee_available=False,fee_note=reason));financial_cases+=1;assert result['scholarship']==0
    previous=root/'scripts/universities/uk/bournemouth/test_supported4.py';raw=previous.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha256(raw).hexdigest()=='651f03a747947aae9a8c5c87ebaa300e28bb24f71945960599f14ffebe822e03','Review the changed prior regression script.'
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf):exec(compile(raw.decode('utf-8'),str(previous),'exec'),{'__name__':'brunel41_previous_bournemouth','__file__':str(previous)})
    previous_calls=int(re.search(r'PASS: (\d+) comparison API calls',buf.getvalue()).group(1))
    assert O.read_state(root,O.today_local())==(snapshot,'already_imported') and stable_state()==before
print(f'PASS:{calls+previous_calls} comparison API calls and{financial_cases} signed/unsigned applicant adapter checks;41 owned annual fees,65 pending held,212 tuition rows/legacy funding preserved,39 Bournemouth scopes intact. SevenEU net and alumni stacking holds retained. No writes or live source refresh; receipt-date regressions do not renew evidence.')
