"""Read-only installed regression before/after retirement or restore. No live HTTP."""
import contextlib,hashlib,io,json
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from app.models import Course,Tuition
from app.scraping.uk.bcu import retirement_service as S,retirement_plan as P,retirement_journal as J,duplicate_references as R
root=Path(settings.BASE_DIR);calls=0;factory=RequestFactory();endpoint=resolve('/api/compare-tuition/')
connection.ensure_connection()
with connection.execute_wrapper(R.readonly):
 S.require_atomic_tables();context=S.inspect(root);j=context['journal'];before=S.protection(j);courses=J.course_rows();plan,_=P.load(root)
 assert context['fee_guards']['bcu_fee_receipts_passed']==5
 assert context['fee_guards']['birkbeck_receipt_guards']==74 and context['fee_guards']['bimm_receipt_guards']==55
 assert Course.objects.filter(university_id='UK012').count()==184
 assert Course.objects.filter(university_id='UK012',is_active=True).count()==(181 if j['state']=='retired' else 184)
 assert Tuition.objects.filter(course_id__in=P.P.IDS).count()==12
 for c in Course.objects.filter(pk__in=P.P.IDS):
  assert c.is_active==(j['state']!='retired' or c.pk in plan['canonical_ids'])
  for basis in ['annual','programme_total']:
   req=factory.get('/api/compare-tuition/',dict(destination='UK',programme=c.level,subject=c.title,comparison_basis=basis));req.session={}
   response=endpoint.func(req,*endpoint.args,**endpoint.kwargs);calls+=1;assert response.status_code==200
   rows=[x for x in json.loads(response.content)['results'] if x['course_id']==c.pk]
   if not c.is_active:assert not rows;continue
   assert len(rows)==1;row=rows[0];assert row['fee_available'] is False
   assert all(row.get(k) is None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation'])
   assert row['eligibility_questions']=={'scholarship':[],'deposit':[]}
 if j['state']=='retired':
  assert Course.objects.get(pk='C_BCU012_RES_02').subject_id is None
  assert Course.objects.get(pk='C_BCU012_RES_03').subject_id is None
 else:
  assert Course.objects.get(pk='C_BCU012_RES_02').subject_id==59
  assert Course.objects.get(pk='C_BCU012_RES_03').subject_id==26
 # Retain the original five-fee/source/award/deposit regression. Adjust only
 # its inventory loop to active courses; inactive IDs were checked above.
 path=root/'scripts/universities/uk/bcu/test_supported_mba.py';raw=path.read_bytes().replace(b'\r\n',b'\n')
 assert hashlib.sha256(raw).hexdigest()=='c54c2ffb68df01065d78a9e0e8a55013a9b1f427a00a2427b3b9e429d89c8bf4','Prior MBA regression changed; review the dependency.'
 source=raw.decode('utf-8');old="for c in Course.objects.filter(university_id='UK012'):";assert source.count(old)==1
 source=source.replace(old,"for c in Course.objects.filter(university_id='UK012',is_active=True):",1)
 ns={'__name__':'retirement_prior_regression','__file__':str(path)}
 with contextlib.redirect_stdout(io.StringIO()):exec(compile(source,str(path),'exec'),ns)
 calls+=ns['calls'];checks=ns['checks']
 assert S.protection(J.journal())==before and J.course_rows()==courses
 assert J.journal()==j
print(f'PASS: {calls} real comparison API calls and {checks} HTTP/source fixture checks; state={j["state"]}; five BCU/74 Birkbeck/55 BIMM fee receipt guards, canonical/duplicate visibility, exact subject links and all12 financial/source/history records preserved. No database writes or live source refresh. Receipt-date quote regression; live expiry stays active.')
