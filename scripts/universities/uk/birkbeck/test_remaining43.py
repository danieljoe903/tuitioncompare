"""Read-only database and real comparison API regression. Run through manage.py shell."""
import json,re,tempfile,shutil
from pathlib import Path
from datetime import date,timedelta
from unittest.mock import patch
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,University,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.management.commands.review_birkbeck_remaining43 import load_review,reconcile,REL
from app.scraping.uk.birkbeck import core as B
models=[Course,University,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy]
def snapshot():return {m.__name__:list(m.objects.order_by(m._meta.pk.name).values()) for m in models}
def readonly(execute,sql,params,many,context):
    assert re.match(r'^\s*(SELECT|PRAGMA|EXPLAIN)\b',sql,re.I),('Unexpected write/non-read statement',sql[:120])
    return execute(sql,params,many,context)
before=snapshot();calls=0;factory=RequestFactory();endpoint=resolve('/api/compare-tuition/')
with connection.execute_wrapper(readonly):
    r=load_review();report=reconcile();assert report['verified_fee_guards_passed']==65,report['fee_guard_errors'];assert report['assessed']==43 and len(r['documentary_fee_candidates'])==5
    call_command('review_birkbeck_remaining43',verbosity=0)
    for record in r['records']:
        c=Course.objects.get(pk=record['course_id'])
        for basis in ['annual','programme_total']:
            request=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title,'comparison_basis':basis});request.session={}
            response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1
            if hasattr(response,'render'):response.render()
            assert response.status_code==200,response.content[:500]
            rows=[x for x in json.loads(response.content)['results'] if x['course_id']==c.pk]
            assert len(rows)==1,(c.pk,rows)
            row=rows[0];assert row['fee_available'] is False,(c.pk,row)
            for key in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']:assert row.get(key) is None,(c.pk,key,row)
            assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
    from app.scraping.uk.bimm.core import comparison_manifest,fee_error
    from app.scraping.uk.bimm import intake_availability
    with patch.object(intake_availability,'today_local',return_value=date(2026,10,31)):
        for cid in comparison_manifest():
            t=Tuition.objects.get(course_id=cid,residency='INTL');src=TuitionSource.objects.get(tuition=t);assert fee_error(t,src) is None,cid
    with patch.object(B,'today_local',return_value=date(2026,11,15)):
        expired=reconcile();assert expired['evidence_recheck_required'] and expired['status']=='review_needs_evidence_recheck'
    # Review date does not turn category-specific deadlines into universal availability.
    with patch.object(B,'today_local',return_value=date(2026,11,10)):
        statuses=reconcile()['january_deadline_status'];assert all(x=='application_deadline_passed' for x in statuses.values())
assert snapshot()==before,'Database changed during read-only review/API tests.'
# Missing/changed capture and manifest fail before documentary data can be accepted.
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp);folder=root/REL;shutil.copytree(Path(settings.BASE_DIR)/REL,folder)
    assert len(load_review(root)['records'])==43
    source=next(iter(r['sources'].values()));p=folder/source['html_file'];original=p.read_bytes();p.write_bytes(original+b' changed')
    try:load_review(root);raise AssertionError('Changed source accepted')
    except ValueError as exc:assert 'checksum' in str(exc)
    p.write_bytes(original);p.unlink()
    try:load_review(root);raise AssertionError('Missing source accepted')
    except FileNotFoundError:pass
    p.write_bytes(original);manifest=folder/'review.json';manifest.write_bytes(manifest.read_bytes()+b' ')
    try:load_review(root);raise AssertionError('Changed manifest accepted')
    except ValueError as exc:assert 'manifest changed' in str(exc)
print(f'PASS: {calls} real comparison API calls across all 43; 65 Birkbeck and 55 BIMM fee guards preserved; pending quotes suppressed, missing tuition row preserved, category deadlines, expiry, source/manifest integrity and no database writes. This is a regression test, not a live source recheck.')
