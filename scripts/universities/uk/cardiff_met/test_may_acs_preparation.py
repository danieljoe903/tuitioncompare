"""Offline preparation checks; no Django setup, network, DB writes or imports."""
import copy
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from datetime import date,datetime,timezone
from html import escape
from pathlib import Path
from urllib import error
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[4]
ns=types.ModuleType('may_acs_tests');ns.__path__=[];sys.modules[ns.__name__]=ns
for name in ('guarded7_preparation','may3_review','remaining168_review','may_acs_preparation'):
    path=ROOT/'app/scraping/uk/cardiff_met'/f'{name}.py'
    spec=importlib.util.spec_from_file_location('may_acs_tests.'+name,path)
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
h=sys.modules['may_acs_tests.may_acs_preparation']
may=sys.modules['may_acs_tests.may3_review'];prior_mod=sys.modules['may_acs_tests.remaining168_review']
TODAY=date(2026,12,8);NOW=datetime(2026,12,8,8,tzinfo=timezone.utc)

class Checks(unittest.TestCase):
    def setUp(self):
        self.review=may.load_review(ROOT);self.prior=prior_mod.load_review(ROOT);self.plan=h.load_plan(ROOT,self.review)
        self.current={r['course_id']:{**r['stored_snapshot'],'course_id':r['course_id'],'is_active':True}
            for r in self.prior['records'] if r['course_id'] not in may.SEPTEMBER7}
        self.owned={f'owned_fixture_{i}' for i in range(40)}|may.SEPTEMBER7
        self.checks=[dict(url=s['url'],kind=s['kind'],supported=True,status='live_projection_matched') for s in self.plan['sources']]
    def assessment(self,day=TODAY):return may.reconcile(self.review,self.prior,self.current,self.owned,day)
    def result(self,now=NOW):return h.prepare(self.plan,self.review,self.assessment(now.date()),self.checks,now)
    def source(self,kind):return next(s for s in self.plan['sources'] if s['kind']==kind)
    def html_ucas(self):
        p=self.source('ucas')['projection']
        facts=''.join('<li>'+escape(p[k])+'</li>' for k in ('award','duration','mode','start_date'))
        selects=''
        for s in p['selected_options']:
            options=''.join('<option selected value="'+escape(o['value'])+'">'+escape(o['text'])+'</option>' for o in s['selected'])
            selects+='<select aria-label="'+escape(s['label'])+'">'+options+'</select>'
        return ('<main><div><h1>'+escape(p['title'])+'</h1><dl><dd><ul>'+facts+'</ul></dd><dd>'+escape(p['campus'])+'</dd></dl></div>'+selects+'</main>').encode()
    def test_exact_one_full_time_may_2027_msc_and_fee_period(self):
        r=self.result();self.assertEqual(r['supported_fee_preparation_count'],1)
        fee=r['records'][0]['prepared_fee'];self.assertEqual(fee,h.FEES)
        self.assertEqual(fee['fee_basis'],'full_time_course_fee');self.assertEqual(fee['duration_months'],12)
        self.assertEqual(fee['intake_year'],2027);self.assertEqual(fee['academic_year'],'2026/27')
        self.assertEqual(r['actionable_import_proposals'],0);self.assertFalse(r['imports_authorised'])
    def test_two_mba_holds_and_other_158_reasons_preserved(self):
        r=self.result();self.assertEqual(r['other_pending_count'],160)
        self.assertEqual(r['retained_cardiff_met_fee_receipts'],47);self.assertEqual(r['pending_fee_reviews'],161)
        mba=[x for x in r['other_pending_records'] if x['course_id'] in {'C_UK018_192','C_UK018_193'}]
        self.assertEqual(len(mba),2);self.assertTrue(all(not x['documentary_preparation_candidate'] for x in mba))
        old={x['course_id']:x['finding'] for x in self.prior['records']}
        for x in r['other_pending_records']:
            self.assertEqual(x.get('finding',x.get('prior_finding')),old[x['course_id']])
    def test_stored_identity_or_intake_drift_suppresses_fee(self):
        for field,value in [('start_year',2028),('duration','18 Months'),('location','Cyncoed'),('title','MSc Computer Science and Engineering')]:
            self.setUp();self.current[h.CID][field]=value
            r=self.result();self.assertEqual(r['supported_fee_preparation_count'],0);self.assertIsNone(r['records'][0]['prepared_fee'])
    def test_fee_drift_suppresses_candidate_but_deposit_drift_is_separate(self):
        next(c for c in self.checks if c['kind']=='fees').update(supported=False,status='source_changed')
        self.assertEqual(self.result()['supported_fee_preparation_count'],0)
        self.setUp();next(c for c in self.checks if c['kind']=='deposit').update(supported=False,status='source_changed')
        r=self.result();self.assertEqual(r['supported_fee_preparation_count'],1)
        self.assertIsNone(r['records'][0]['deposit_guidance']);self.assertEqual(r['status'],'guarded_preparation_blocked_or_partial')
    def test_funding_and_alumni_changes_suppress_conditional_award_examples(self):
        for kind in ('funding','alumni'):
            self.setUp();next(c for c in self.checks if c['kind']==kind).update(supported=False,status='source_changed')
            r=self.result();self.assertEqual(r['supported_fee_preparation_count'],1);self.assertIsNone(r['records'][0]['conditional_funding'])
    def test_no_applicant_award_deposit_balance_or_old_scholarship_inherited(self):
        row=self.result()['records'][0]
        for key in ('confirmed_applicant_scholarship_gbp','confirmed_applicant_net_tuition_gbp','confirmed_applicant_deposit_gbp','applicant_deposit_deadline'):
            self.assertIsNone(row[key])
        self.assertEqual(row['conditional_funding']['eu']['example_net_gbp'],'11000.00')
        self.assertEqual(row['conditional_funding']['general_international']['published_maximum_gbp'],'3500.00')
        self.assertIsNone(row['conditional_funding']['alumni']['deduction_gbp']);self.assertTrue(row['legacy_funding_and_deposit_values_are_unverified'])
        self.assertIsNone(row['deposit_guidance']['balance_gbp'])
    def test_international_login_and_future_deadline_never_confirm_opening(self):
        row=self.result()['records'][0]
        self.assertTrue(row['public_international_route_supported'])
        for key in ('exact_may_portal_option_confirmed','application_open_confirmed','capacity_confirmed','exact_start_day_approved'):
            self.assertFalse(row[key])
        self.assertEqual(self.plan['calendar']['deposit_deadline_uk'],'2027-04-02T12:00:00+01:00')
    def test_wrong_fee_year_option_id_mode_duration_or_price_is_rejected(self):
        original=copy.deepcopy(self.plan)
        for key,value in [('amount','16000.00'),('academic_year','2027/28'),('duration_months',18),('study_mode','part_time'),('intake_month','September')]:
            self.plan=copy.deepcopy(original);self.plan['prepared_fee'][key]=value
            with self.assertRaises(ValueError):self.result()
        self.plan=copy.deepcopy(original);self.source('ucas')['url']=h.UCAS.replace('studyYear=2026','studyYear=2027')
        with self.assertRaises(ValueError):self.result()
    def test_exact_ucas_projection_passes_but_changed_option_never_falls_back(self):
        src=self.source('ucas');raw=self.html_ucas()
        self.assertEqual(h.project(raw,'ucas'),src['projection'])
        good=lambda url:{'status':'ok','raw':raw,'final_url':url,'attempts':[{'attempt':1,'status':200}]}
        self.assertTrue(h.check_source(src,TODAY,True,good)['supported'])
        for changed in (raw.replace(b'1 Years',b'18 Months'),raw.replace(b'May 2027',b'May 2028'),raw.replace(h.OPTION.encode(),b'wrong-option'),raw.replace(b'MSc',b'PgDip')):
            bad=lambda url:{'status':'ok','raw':changed,'final_url':url,'attempts':[{'attempt':1,'status':200}]}
            self.assertFalse(h.check_source(src,TODAY,True,bad)['supported'])
    def test_expiry_and_pre_review_do_not_fetch_or_support_preparation(self):
        for day in (date(2026,12,7),date(2026,12,16)):
            fn=lambda url:(_ for _ in ()).throw(AssertionError('Expired evidence fetched'))
            self.assertFalse(h.check_source(self.source('ucas'),day,True,fn)['supported'])
            r=self.result(datetime.combine(day,datetime.min.time(),tzinfo=timezone.utc));self.assertEqual(r['supported_fee_preparation_count'],0)
        self.assertEqual(self.plan['expires_on'],'2026-12-15')
    def test_two_network_failures_require_explicit_unexpired_review_flag(self):
        obs={'status':'access_failed','attempts':[{'attempt':1,'status':'access_failed'},{'attempt':2,'status':'access_failed'}]}
        fn=lambda url:obs
        self.assertFalse(h.check_source(self.source('ucas'),TODAY,False,fn)['supported'])
        self.assertTrue(h.check_source(self.source('ucas'),TODAY,True,fn)['supported'])
        obs['attempts'].pop();self.assertFalse(h.check_source(self.source('ucas'),TODAY,True,fn)['supported'])
    def test_http_403_429_503_redirect_and_blank_stay_blocked(self):
        src=self.source('ucas')
        for code in (403,429,503,302):
            fn=lambda url:{'status':'http_error','http_status':code,'attempts':[{'attempt':1,'http_status':code}]}
            self.assertFalse(h.check_source(src,TODAY,True,fn)['supported'])
        for raw,final in ((b'',h.UCAS),(self.html_ucas(),'https://www.ucas.com/')):
            fn=lambda url:{'status':'ok','raw':raw,'final_url':final,'attempts':[{'attempt':1,'status':200}]}
            self.assertFalse(h.check_source(src,TODAY,True,fn)['supported'])
    def test_transport_retries_network_twice_but_not_http_error(self):
        transport=sys.modules['may_acs_tests.guarded7_preparation']
        op=types.SimpleNamespace(open=__import__('unittest.mock',fromlist=['Mock']).Mock(side_effect=error.URLError('timeout')))
        self.assertEqual(transport.fetch(h.UCAS,op)['status'],'access_failed');self.assertEqual(op.open.call_count,2)
        op.open.reset_mock();op.open.side_effect=error.HTTPError(h.UCAS,403,'Forbidden',{},None)
        self.assertEqual(transport.fetch(h.UCAS,op)['http_status'],403);self.assertEqual(op.open.call_count,1)
    def test_policy_text_or_dated_course_block_change_is_detected(self):
        raw=b'<main><h1>Policy</h1><p>Fees and funding policy with more than thirty characters</p></main>'
        old=h.project(raw,'funding');new=h.project(raw.replace(b'funding',b'changed funding'),'funding')
        self.assertNotEqual(old,new)
        with self.assertRaises(ValueError):h.project(raw,'course')
    def test_missing_duplicate_checks_and_owned_pending_overlap_rejected(self):
        self.checks[-1]=copy.deepcopy(self.checks[0])
        with self.assertRaises(ValueError):self.result()
        self.setUp();self.owned.remove('owned_fixture_0');self.owned.add(h.CID)
        with self.assertRaises(ValueError):self.result()
    def test_tampered_manifest_and_symlink_are_blocked(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/h.PLAN;path.parent.mkdir(parents=True)
            path.write_bytes((ROOT/h.PLAN).read_bytes()+b' ')
            with self.assertRaises(ValueError):h.load_plan(root,self.review)
            path.write_bytes((ROOT/h.PLAN).read_bytes())
            with patch.object(Path,'is_symlink',return_value=True):
                with self.assertRaises(ValueError):h.load_plan(root,self.review)

if __name__=='__main__':unittest.main(verbosity=2)
