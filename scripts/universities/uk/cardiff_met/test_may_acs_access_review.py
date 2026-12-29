"""Original preparation regressions plus the exact May UCAS403 review checks."""
import copy
import importlib.util
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('original_may_acs_tests',ROOT/'scripts/universities/uk/cardiff_met/test_may_acs_preparation.py')
original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
spec=importlib.util.spec_from_file_location('may_acs_tests.may_acs_access_review',ROOT/'app/scraping/uk/cardiff_met/may_acs_access_review.py')
a=importlib.util.module_from_spec(spec);sys.modules[spec.name]=a;spec.loader.exec_module(a)

class Checks(original.Checks):
    def blocked(self,kind='ucas',code=403,status='http_error'):
        checks=copy.deepcopy(self.checks)
        row=next(c for c in checks if c['kind']==kind)
        row.update(status=status,supported=False,http_status=code,attempts=[{'attempt':1,'http_status':code}])
        return checks
    def checked(self,checks,flag=False,day=original.TODAY,generic=False):
        with patch.object(a,'check_sources',return_value=checks):
            return a.checked_sources(ROOT,self.plan,day,use_reviewed=generic,use_ucas_review=flag)
    def test_ucas403_requires_separate_explicit_flag(self):
        checks=self.blocked()
        for generic in (False,True):
            r=self.checked(checks,False,generic=generic)
            self.assertFalse(next(c for c in r if c['kind']=='ucas')['supported'])
        r=self.checked(checks,True);ucas=next(c for c in r if c['kind']=='ucas')
        self.assertTrue(ucas['supported']);self.assertEqual(ucas['status'],'reviewed_ucas_capture_after_http403')
        self.assertEqual(ucas['http_status'],403);self.assertEqual(ucas['original_http_status'],403)
        self.assertFalse(ucas['live_projection_matched']);self.assertFalse(ucas['capacity_confirmed'])
        self.assertFalse(next(c for c in checks if c['kind']=='ucas')['supported'])
    def test_reviewed403_can_support_only_documentary_preparation(self):
        self.checks=self.checked(self.blocked(),True)
        r=self.result();self.assertEqual(r['supported_fee_preparation_count'],1)
        self.assertEqual(r['pending_fee_reviews'],161);self.assertFalse(r['imports_authorised'])
        self.assertFalse(r['records'][0]['exact_may_portal_option_confirmed'])
        self.assertIsNone(r['records'][0]['confirmed_applicant_deposit_gbp'])
    def test_non403_and_changed_projections_are_never_promoted(self):
        for code,status in ((404,'http_error'),(429,'http_error'),(503,'http_error'),(302,'http_error'),(200,'source_changed'),(200,'projection_invalid'),(200,'unexpected_redirect')):
            checks=self.checked(self.blocked(code=code,status=status),True)
            self.assertFalse(next(c for c in checks if c['kind']=='ucas')['supported'])
    def test_university_http403_is_not_a_ucas_access_review(self):
        for kind in ('course','fees','funding','alumni','calendar','deposit','international_guide','public_portal'):
            checks=self.checked(self.blocked(kind),True)
            self.assertFalse(next(c for c in checks if c['kind']==kind)['supported'])
    def test_before_review_and_expired403_remain_held(self):
        for day in (date(2026,12,7),date(2026,12,16)):
            checks=self.checked(self.blocked(),True,day)
            self.assertFalse(next(c for c in checks if c['kind']=='ucas')['supported'])
        memo=a.load_access_review(ROOT,self.plan)
        self.assertEqual(memo['expires_on'],'2026-12-15');self.assertFalse(memo['evidence_dates_renewed'])
    def test_substituted_plan_query_year_option_price_or_capture_rejected(self):
        saved=copy.deepcopy(self.plan)
        mutations=[lambda p:p['prepared_fee'].update(amount='16000.00'),
            lambda p:next(s for s in p['sources'] if s['kind']=='ucas').update(url=original.h.UCAS.replace('studyYear=2026','studyYear=2027')),
            lambda p:next(s for s in p['sources'] if s['kind']=='ucas').update(captured_sha256='0'*64),
            lambda p:next(s for s in p['sources'] if s['kind']=='ucas')['projection'].update(duration='18 Months')]
        for mutate in mutations:
            self.plan=copy.deepcopy(saved);mutate(self.plan)
            with patch.object(a,'check_sources') as fetch:
                with self.assertRaises(ValueError):a.checked_sources(ROOT,self.plan,original.TODAY,use_ucas_review=True)
                fetch.assert_not_called()
    def test_tampered_access_memo_and_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/a.PATH;path.parent.mkdir(parents=True)
            path.write_bytes((ROOT/a.PATH).read_bytes()+b' ')
            with self.assertRaises(ValueError):a.load_access_review(root,self.plan)
            path.write_bytes((ROOT/a.PATH).read_bytes())
            with patch.object(Path,'is_symlink',return_value=True):
                with self.assertRaises(ValueError):a.load_access_review(root,self.plan)
    def test_review_does_not_override_course_drift_or_policy_blockers(self):
        self.checks=self.checked(self.blocked(),True)
        self.current[original.h.CID]['duration']='18 Months'
        self.assertEqual(self.result()['supported_fee_preparation_count'],0)
        self.setUp();self.checks=self.checked(self.blocked(),True)
        next(c for c in self.checks if c['kind']=='funding').update(supported=False,status='http_error',http_status=403)
        self.assertIsNone(self.result()['records'][0]['conditional_funding'])
    def test_malformed_403_attempt_history_stays_blocked(self):
        checks=self.blocked();next(c for c in checks if c['kind']=='ucas')['attempts']=[]
        result=self.checked(checks,True)
        self.assertFalse(next(c for c in result if c['kind']=='ucas')['supported'])

if __name__=='__main__':unittest.main(verbosity=2)
