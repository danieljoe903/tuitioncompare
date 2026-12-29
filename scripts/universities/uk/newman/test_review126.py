"""Read-only installed API inventory plus prior BCU/Birkbeck/BIMM regression."""
import io,contextlib,hashlib,json
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.management.commands.review_newman126 import reconcile
from app.scraping.uk.bcu import duplicate_references as Ref
before=stable_state();calls=0;factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');root=Path(settings.BASE_DIR)
connection.ensure_connection()
with connection.execute_wrapper(Ref.readonly):
 r=reconcile();assert r['assessed']==126 and r['database_scope_matches_export'];assert r['retained_newman_fee_receipts']==0
 assert r['prior_fee_guards']['bcu_fee_receipts_passed']==5 and r['prior_fee_guards']['birkbeck_receipt_guards']==74 and r['prior_fee_guards']['bimm_receipt_guards']==55
 for c in Course.objects.filter(university_id='UK013'):
  for basis in ['annual','programme_total']:
   request=factory.get('/api/compare-tuition/',dict(destination='UK',programme=c.level,subject=c.title,comparison_basis=basis,intake_year='2027',intake_month='January'))
   request.session={'scholarship_eligibility':{'UK013':{c.pk:{'answers':{'applicant_award_confirmed':True,'confirmed_award_amount':'5500','confirmed_deposit_balance':'3000'}}}}}
   response=endpoint.func(request,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
   rows=[x for x in json.loads(response.content)['results'] if x['course_id']==c.pk];assert len(rows)==1;row=rows[0]
   assert row['fee_available'] is False and all(row.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']);assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
 assert calls==252
 path=root/'scripts/universities/uk/bcu/test_retirement.py';raw=path.read_bytes().replace(b'\r\n',b'\n')
 assert hashlib.sha256(raw).hexdigest()=='99769744dd2de13157b5da5f3d1d01e8ce756faa4ba380bcfab87ffa776c12b2','Previous regression script changed; review it.'
 ns={'__name__':'newman_prior_regression','__file__':str(path)}
 with contextlib.redirect_stdout(io.StringIO()):exec(compile(raw.decode('utf-8'),str(path),'exec'),ns)
 assert ns['calls']==399 and ns['checks']==12;calls+=ns['calls']
 assert stable_state()==before
print(f'PASS: {calls} real comparison API calls; all126 Newman records quote-free,252 tuition rows and legacy funding retained, five BCU/74 Birkbeck/55 BIMM receipts and BCU retirements intact. No database writes. Captured factual review assessed5November2026; tests do not refresh live sources or renew receipts.')
