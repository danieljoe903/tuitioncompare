"""Read-only checks: all pending routes remain quote-free and current fees unchanged."""
import json
from unittest.mock import patch
from datetime import date
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bimm.remaining41 import plan
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm.remaining47 import country_for
from app.scraping.uk.bimm import intake_availability as A
p=plan();models=[Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy]
def snapshot():return {m.__name__:list(m.objects.order_by(m._meta.pk.name).values()) for m in models}
before=snapshot();assert len(p['records'])==len({r['course_id'] for r in p['records']})==41
assert sum(p['counts'].values())==41
assert all(not r['exact_current_open_intake_confirmed'] and not r['fee_import_approved'] and not r['fee_funding_investigation_allowed'] for r in p['records'])
assert {r['course_id'] for r in p['records']}.isdisjoint({'C_UK010_29','C_UK010_79','C_UK010_46','C_UK010_86'})
specs=comparison_manifest();assert len(specs)==55
for cid,s in specs.items():
    t=Tuition.objects.get(course_id=cid,residency='INTL');assert fee_error(t,TuitionSource.objects.filter(tuition=t).first()) is None,cid
factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');calls=0
with patch.object(A,'today_local',return_value=date(2026,10,31)):
 for record in p['records']:
    c=Course.objects.get(pk=record['course_id']);assert c.is_active
    for basis in ['annual','programme_total']:
        request=factory.get('/api/compare-tuition/',{'destination':country_for(c) or 'UK','programme':c.level,'subject':c.title,'comparison_basis':basis});request.session={}
        calls+=1;response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
        if hasattr(response,'render'):response.render()
        assert response.status_code==200,response.content[:500]
        rows=[r for r in json.loads(response.content)['results'] if r['course_id']==c.pk]
        assert len(rows)==1,(c.pk,basis,rows)
        row=rows[0];assert row['fee_available'] is False and row['fee_verified'] is False,(c.pk,row)
        for key in ['tuition_fee','scholarship','net_tuition','tuition_deposit']:assert row.get(key) is None,(c.pk,key,row)
assert snapshot()==before,'Assessment test changed the database'
print('PASS:',calls,'real comparison API calls across all 41; no legacy monetary quotes, original 55 fee guards intact, missing rows/online pair preserved, no database writes. Fixed assessment date in tests only: 31 October 2026.')
