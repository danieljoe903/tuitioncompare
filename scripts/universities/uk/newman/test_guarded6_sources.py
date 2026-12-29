"""Offline exact-source and offer-scope regression; run through manage.py shell."""
import copy,json,tempfile,types,unittest
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
import requests
from django.conf import settings
from django.db import connection
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.newman import guarded6 as G,review126 as N,six_service as S,six_sources as P,guarded_connector as C
class Checks(unittest.TestCase):
 def setUp(self):
    self.plan=G.plan();self.r=G.manifest()['C_UK013_49'];self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.folder=Path(self.temp.name);clock=patch.object(N,'today_local',return_value=date(2026,11,5));clock.start();self.addCleanup(clock.stop)
 def answers(self):return dict(scope_verified_on='2026-11-05',scope_valid_until='2026-11-19',offer_source_url='https://my.newman.ac.uk/offer',offer_reference='synthetic-offer',exact_offer_scope_confirmed=True,application_route_open_confirmed=True,remaining_capacity_confirmed=True,offer_conditions_deadline_confirmed=True,delivery_and_site_confirmed=True,international_fee_status_confirmed=True,full_time_offer_confirmed=True,academic_year_confirmed=True,full_course_fee_period_confirmed=True,confirmed_delivery='on_campus',confirmed_location='Birmingham Campus',applying_from_country='Nigeria',requires_student_visa=True,other_funding_present=False)
 def req(self,**kw):q=dict(comparison_basis='programme_total');q.update(kw);return types.SimpleNamespace(GET=q)
 def test_exact_six_dates_and_no_public_site_inference(self):
    starts={r['course_id']:r['intake_start'] for r in self.plan['records']};self.assertEqual(starts['C_UK013_41'],'2027-01-13');self.assertEqual(starts['C_UK013_34'],'2027-01-14');self.assertEqual(starts['C_UK013_49'],'2027-01-15')
    self.assertEqual(len(self.plan['sources']),23)
    for r in self.plan['records']:self.assertEqual(r['fee_basis'],'full_time_course_fee');self.assertTrue(r['stored_location_is_not_new_verified_delivery_evidence'])
 def test_current_exact_offer_is_required(self):
    self.assertIsNotNone(G.selection_error(self.req(),self.r,{}));self.assertIsNone(G.selection_error(self.req(),self.r,self.answers()))
    for field in ['remaining_capacity_confirmed','delivery_and_site_confirmed','international_fee_status_confirmed','full_course_fee_period_confirmed']:
     a=self.answers();a[field]=False;self.assertIsNotNone(G.selection_error(self.req(),self.r,a))
 def test_wrong_scope_or_annualisation_rejected(self):
    for k,v in [('comparison_basis','annual'),('qualification','MSc'),('duration_months','15'),('intake_year','2028'),('intake_start','2027-01-14'),('delivery','online'),('work_placement','true')]:self.assertIsNotNone(G.selection_error(self.req(**{k:v}),self.r,self.answers()))
 def test_cutoff_before_on_and_after_day(self):
    a=self.answers();a.update(scope_verified_on='2026-11-20',scope_valid_until='2026-12-04')
    self.assertIsNone(G.selection_error(self.req(),self.r,a,today=date(2026,11,29)))
    for day in [date(2026,11,30),date(2026,12,1)]:self.assertIsNotNone(G.selection_error(self.req(),self.r,a,today=day))
 def test_country_and_unknown_scope_do_not_fall_back(self):
    for country in ['Cameroon','Sudan','Myanmar','Afghanistan','']:
     a=self.answers();a['applying_from_country']=country;self.assertIsNotNone(G.selection_error(self.req(),self.r,a))
    a=self.answers();a['requires_student_visa']=None;self.assertIsNotNone(G.selection_error(self.req(),self.r,a))
 def test_automatic_award_deducted_without_legacy_row(self):
    a=self.answers();self.assertIsNone(G.selection_error(self.req(),self.r,a));self.assertEqual(G.award(a),5500);self.assertEqual(13500-G.award(a),8000)
    for v in [True,None]:a['other_funding_present']=v;self.assertEqual(G.award(a),0)
 def test_offer_deposit_not_a_percentage_guess(self):
    a=self.answers();self.assertIsNone(G.deposit(a,8000)['amount']);a.update(deposit_balance_confirmed=True,credited_payments_confirmed=True,deposit_deadline_confirmed=True,deposit_conflicts_resolved=True,deposit_verified_on='2026-11-05',deposit_valid_until='2026-11-19',deposit_source_url='https://my.newman.ac.uk/offer',deposit_offer_reference='synthetic-only',confirmed_remaining_deposit_balance='4500',confirmed_deposit_deadline='2026-11-30',deposit_fee_basis='net')
    self.assertEqual(G.deposit(a,8000)['amount'],4500)
    for value in ['0','-1','8001','NaN','4500.001']:
     wrong=dict(a,confirmed_remaining_deposit_balance=value);self.assertIsNone(G.deposit(wrong,8000)['amount'])
 def test_live_source_and_changed_facts_cannot_fallback(self):
    key,src=next(iter(self.plan['sources'].items()));resp=types.SimpleNamespace(url=src['final_url'],content=b'fixture',raise_for_status=lambda:None)
    with patch.object(S.requests,'get',return_value=resp),patch.object(S.Parser,'parse',return_value=src['facts']):self.assertEqual(S.source_check(key,src,self.folder,False)[1]['method'],'live_http_validated')
    with patch.object(S.requests,'get',return_value=resp),patch.object(S.Parser,'parse',return_value={'changed_price':1}):
     with self.assertRaises(ValueError):S.source_check(key,src,self.folder,True)
 def test_redirect_404_500_never_use_fallback(self):
    key,src=next(iter(self.plan['sources'].items()));resp=types.SimpleNamespace(url='https://newman.ac.uk/other',content=b'',raise_for_status=lambda:None)
    with patch.object(S.requests,'get',return_value=resp):
     with self.assertRaises(ValueError):S.source_check(key,src,self.folder,True)
    for status in [404,500]:
     e=requests.HTTPError('fixture');e.response=types.SimpleNamespace(status_code=status)
     with patch.object(S.requests,'get',side_effect=e):
      with self.assertRaises(requests.HTTPError):S.source_check(key,src,self.folder,True)
 def test_timeout_403_429_retain_original_date(self):
    key,src=next(iter(self.plan['sources'].items()))
    for e in [requests.Timeout('fixture'),requests.HTTPError('403'),requests.HTTPError('429')]:
     if isinstance(e,requests.HTTPError):e.response=types.SimpleNamespace(status_code=int(str(e)))
     with patch.object(S.requests,'get',side_effect=e):
      value=S.source_check(key,src,self.folder,True)[1];self.assertEqual(value['checked_on'],'2026-11-05')
      with self.assertRaises(requests.RequestException):S.source_check(key,src,self.folder,False)
    with patch.object(N,'today_local',return_value=date(2026,11,20)),patch.object(S.requests,'get',side_effect=requests.Timeout('fixture')):
     with self.assertRaises(ValueError):S.source_check(key,src,self.folder,True)
 def test_evidence_expiry_and_wrong_binding(self):
    with patch.object(S.requests,'get',side_effect=requests.Timeout('fixture')):ev=S.collect_evidence(self.folder,True)
    self.assertEqual(ev['expires_on'],'2026-11-19');self.assertIsNone(G.evidence_error(ev,date(2026,11,5)));self.assertIsNotNone(G.evidence_error(ev,date(2026,11,20)))
    wrong=copy.deepcopy(ev);wrong['sources'].pop(next(iter(wrong['sources'])));self.assertIsNotNone(G.evidence_error(wrong))
 def test_parser_checks_course_price_and_portal_binding(self):
    minimal=b'<main><h1>MSc Example</h1><input name="course_mode" value="1"></main><script>window.conditionalBlockFields={"tuitionFeeInternational":"\xc2\xa313,500"};</script>'
    value=P.parse('course',minimal);self.assertEqual(value['international_fee'],'£13,500');self.assertNotEqual(value,P.parse('course',minimal.replace(b'13,500',b'13,501')))
    raw=b'<table title="Selected Programme Details">'+b''.join(('<input name="'+key+'" value="'+val+'">').encode() for key,val in [('IPP_TITL.IPP.SRS.1','MBA'),('IPP_CODE.IPP.SRS.1','CODE'),('IPO_SEQN.IPO.SRS.1-1','0042'),('IPO_BEGD.IPO.SRS.1-1','15/Jan/2027'),('MOA_SNAM.MOA.SRS.1-1','FULL-TIME'),('IPO_AYRC.IPO.SRS.1-1','26/27')])+b'</table>'
    self.assertEqual(P.parse('portal',raw)['academic_year'],'26/27');self.assertNotEqual(P.parse('portal',raw),P.parse('portal',raw.replace(b'26/27',b'27/28')))
 def test_source_hooks_repeat_preserve_bytes_and_CRLF(self):
    root=Path(settings.BASE_DIR);raw=(root/'app/views.py').read_bytes();installed=C.patch_view(raw);self.assertEqual(C.patch_view(installed),installed)
    bare=installed.replace(C.BLOCK.encode(),C.OLD.encode());self.assertEqual(C.patch_view(bare).replace(C.BLOCK.encode(),C.OLD.encode()),bare)
    crlf=bare.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n');self.assertEqual(C.patch_view(C.patch_view(crlf)),C.patch_view(crlf))
    r=(root/'app/management/commands/review_newman126.py').read_bytes();patched=C.patch_review(r);self.assertEqual(C.patch_review(patched),patched)
    with self.assertRaises(ValueError):C.patch_review(patched+b'\n# drift\n')
 def test_subcent_money_is_not_rounded(self):
    self.assertEqual(G.money('13500.0'),'13500.00')
    with self.assertRaises(ValueError):G.money('13500.001')
connection.ensure_connection()
with connection.execute_wrapper(readonly):result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
if not result.wasSuccessful():raise AssertionError('Newman guarded-six source/scope regression failed.')
