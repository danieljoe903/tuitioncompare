"""Mocked retirement HTTP/expiry/backend checks; no network or database writes."""
import copy,tempfile,types,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import requests
from django.conf import settings
from app.scraping.uk.bcu import retirement_service as S,duplicate_pairs as D,guarded4 as G
class Checks(unittest.TestCase):
 def setUp(self):
  self.plan=D.load(settings.BASE_DIR);self.temp=tempfile.TemporaryDirectory();self.folder=Path(self.temp.name);self.addCleanup(self.temp.cleanup)
  self.clock=patch.object(G,'today_local',return_value=date(2026,11,4));self.clock.start();self.addCleanup(self.clock.stop)
 def response(self,url,**kwargs):
  src=next(s for s in self.plan['sources'].values() if s['url']==url)
  return types.SimpleNamespace(url=src['final_url'],content=(Path(settings.BASE_DIR)/D.REL/src['file']).read_bytes(),raise_for_status=lambda:None)
 def collect(self,fallback=False):return S.collect_identity(self.folder,fallback)
 def test_exact_six_live_sources(self):
  with patch.object(S.requests,'get',side_effect=self.response):ev=self.collect()
  self.assertEqual(ev['checked_on'],'2026-11-04');self.assertEqual(len(ev['sources']),6)
  self.assertTrue(all(x['method']=='live_http_validated' for x in ev['sources'].values()))
 def test_timeout_requires_flag_and_keeps_capture_date(self):
  with patch.object(S.requests,'get',side_effect=requests.Timeout('fixture')):
   with self.assertRaises(requests.Timeout):self.collect()
   ev=self.collect(True);self.assertEqual(ev['checked_on'],'2026-11-03');self.assertEqual(ev['expires_on'],'2026-11-17')
 def test_only_403_and_429_allow_http_fallback(self):
  for status in [403,429,404,500]:
   error=requests.HTTPError('fixture');error.response=types.SimpleNamespace(status_code=status)
   with self.subTest(status=status),patch.object(S.requests,'get',side_effect=error):
    if status in [403,429]:self.assertEqual(self.collect(True)['checked_on'],'2026-11-03')
    else:
     with self.assertRaises(requests.HTTPError):self.collect(True)
 def test_redirect_cannot_use_fallback(self):
  def response(url,**kw):r=self.response(url);r.url='https://www.bcu.ac.uk/other';return r
  with patch.object(S.requests,'get',side_effect=response):
   with self.assertRaisesRegex(ValueError,'redirected'):self.collect(True)
 def test_changed_award_scope_cannot_use_fallback(self):
  def response(url,**kw):r=self.response(url);r.content=b'<h1>Different award and intake</h1>';return r
  with patch.object(S.requests,'get',side_effect=response):
   with self.assertRaises(ValueError):self.collect(True)
 def test_expired_capture_stays_expired(self):
  with patch.object(G,'today_local',return_value=date(2026,11,18)),patch.object(S.requests,'get',side_effect=requests.ConnectionError('fixture')):
   with self.assertRaisesRegex(ValueError,'expired'):self.collect(True)
 def test_receipt_scope_date_method_and_hash(self):
  with patch.object(S.requests,'get',side_effect=requests.Timeout('fixture')):ev=self.collect(True)
  self.assertIsNone(S.evidence_error(ev,self.plan,date(2026,11,4)))
  for change in ['hash','date','method','dependency']:
   wrong=copy.deepcopy(ev);key=next(iter(wrong['sources']))
   if change=='dependency':wrong['sources'].pop(key)
   else:wrong['sources'][key][{'hash':'sha256','date':'checked_on','method':'method'}[change]]={'hash':'0'*64,'date':'2026-11-04','method':'unreviewed'}[change]
   self.assertIsNotNone(S.evidence_error(wrong,self.plan,date(2026,11,4)))
 def test_mysql_rollback_table_engines(self):
  names=[m._meta.db_table for m in [S.Course,S.Tuition,S.TuitionSource,S.TuitionUpdateAudit]]
  for engines,ok in [[[(x,'InnoDB') for x in names],True],[[(x,'MyISAM') for x in names],False],[[],False]]:
   cur=unittest.mock.MagicMock();cur.__enter__.return_value.fetchall.return_value=engines
   conn=types.SimpleNamespace(features=types.SimpleNamespace(supports_transactions=True),vendor='mysql',cursor=lambda:cur)
   with patch.object(S,'connection',conn):
    if ok:S.require_atomic_tables()
    else:
     with self.assertRaisesRegex(ValueError,'InnoDB'):S.require_atomic_tables()
  with patch.object(S,'connection',types.SimpleNamespace(features=types.SimpleNamespace(supports_transactions=False))):
   with self.assertRaisesRegex(ValueError,'rollback'):S.require_atomic_tables()
# This file is normally executed through manage.py shell.
suite=unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
result=unittest.TextTestRunner(verbosity=2).run(suite)
if not result.wasSuccessful():raise AssertionError('Retirement source/backend regression failed.')
