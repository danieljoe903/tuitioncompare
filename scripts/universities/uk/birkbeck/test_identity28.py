"""Read-only identity evidence, database reference and real comparison API regression."""
import json,re,tempfile,shutil
from datetime import date
from pathlib import Path
from unittest.mock import patch
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,University,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.management.commands.review_birkbeck_identity28 import load_review,reconcile,REL,exact_json_references
from app.scraping.uk.birkbeck import core as B
models=[Course,University,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy]
def snapshot():return {m.__name__:list(m.objects.order_by(m._meta.pk.name).values()) for m in models}
def no_writes(execute,sql,params,many,context):
    assert re.match(r'^\s*(SELECT|PRAGMA|EXPLAIN)\b',sql,re.I),('Unexpected non-read SQL',sql[:120])
    return execute(sql,params,many,context)
before=snapshot();calls=0;factory=RequestFactory();endpoint=resolve('/api/compare-tuition/')
with connection.execute_wrapper(no_writes):
    r=load_review();result=reconcile();assert result['assessed']==28 and result['verified_fee_guards_passed']==70,result['fee_guard_errors'];assert len(r['documentary_correction_candidates'])==4 and len(r['duplicate_candidates'])==2
    call_command('review_birkbeck_identity28',verbosity=0)
    assert result['reference_inventory']['retirement_authorized'] is False
    for pair in r['duplicate_candidates']:
        for cid in [pair['course_id'],pair['canonical_candidate']]:
            c=Course.objects.get(pk=cid);assert c.is_active is True
            assert cid in result['reference_inventory']['counts']
    assert exact_json_references({'course_id':'C_UK011_73','nested':['C_UK011_04'],'prefix':'C_UK011_730'}, {'C_UK011_73','C_UK011_04'})=={'C_UK011_73','C_UK011_04'}
    for record in r['records']:
        c=Course.objects.get(pk=record['course_id'])
        for basis in ['annual','programme_total']:
            request=factory.get('/api/compare-tuition/',{'destination':'UK','programme':c.level,'subject':c.title,'comparison_basis':basis});request.session={};response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1
            assert response.status_code==200,response.content[:500];rows=[x for x in json.loads(response.content)['results'] if x['course_id']==c.pk];assert len(rows)==1,(c.pk,rows)
            row=rows[0];assert row['fee_available'] is False,(c.pk,row)
            for key in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']:assert row.get(key) is None,(c.pk,key,row)
            assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
    from app.scraping.uk.bimm.core import comparison_manifest,fee_error
    from app.scraping.uk.bimm import intake_availability
    with patch.object(intake_availability,'today_local',return_value=date(2026,10,31)):
        assert len(comparison_manifest())==55
        for cid in comparison_manifest():
            t=Tuition.objects.get(course_id=cid,residency='INTL');assert fee_error(t,TuitionSource.objects.get(tuition=t)) is None,cid
    # Partner October applications cannot be inferred from the earlier April opening.
    with patch.object(B,'today_local',return_value=date(2026,11,1)):
        partner=reconcile()['partner_application_status'];assert partner=={'april2027':'within_published_application_window','october2027':'not_yet_open'}
    with patch.object(B,'today_local',return_value=date(2026,11,16)):assert reconcile()['evidence_recheck_required'] is True
assert snapshot()==before,'Read-only identity review changed database records.'
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp);folder=root/REL;shutil.copytree(Path(settings.BASE_DIR)/REL,folder);assert load_review(root)['assessed']==28
    source=next(x for x in r['sources'].values() if not x['error']);p=folder/source['html_file'];original=p.read_bytes();p.write_bytes(original+b' changed')
    try:load_review(root);raise AssertionError('Changed capture accepted')
    except ValueError as exc:assert 'checksum' in str(exc)
    p.write_bytes(original);p.unlink()
    try:load_review(root);raise AssertionError('Missing capture accepted')
    except FileNotFoundError:pass
    p.write_bytes(original);p=folder/'review.json';p.write_bytes(p.read_bytes()+b' ')
    try:load_review(root);raise AssertionError('Changed manifest accepted')
    except ValueError as exc:assert 'manifest changed' in str(exc)
print(f'PASS: {calls} real comparison API calls across all 28; 70 Birkbeck and 55 BIMM fee guards, two duplicate-pair reference inventories, partner intake dates, evidence integrity/expiry, missing tuition row preserved, no retirement and no database writes. Captured-source review; tests do not recheck live pages.')
