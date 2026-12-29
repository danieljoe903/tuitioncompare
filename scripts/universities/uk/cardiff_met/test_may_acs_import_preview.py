"""Offline before/after preview checks. No Django, requests or database writes."""
import copy
import importlib.util
import sys
import unittest
from pathlib import Path
from datetime import datetime,timezone
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('may_preview_base',ROOT/'scripts/universities/uk/cardiff_met/test_may_acs_preparation.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
for name in ('may_acs_access_review','may_acs_import_preview'):
    spec=importlib.util.spec_from_file_location('may_acs_tests.'+name,ROOT/'app/scraping/uk/cardiff_met'/f'{name}.py')
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
a=sys.modules['may_acs_tests.may_acs_access_review'];h=sys.modules['may_acs_tests.may_acs_import_preview']

class Checks(unittest.TestCase):
    def setUp(self):
        self.b=base.Checks();self.b.setUp()
        for cid,c in self.b.current.items():
            c['university_id']='UK018';c['course_url']='www.cardiffmet.ac.uk';c['intake_months']=c['start_month']
        self.state={'courses':list(self.b.current.values()),'tuitions':[
            {'id':9001,'course_id':base.h.CID,'residency':'INTL','tuition_fee':'17500.0','scholarship':'1500.0','tuition_deposit':'3000','currency':'GBP','scholarship_source_id':None},
            {'id':9002,'course_id':base.h.CID,'residency':'EU','tuition_fee':'17500.0','scholarship':'1500.0','tuition_deposit':'0','currency':'GBP','scholarship_source_id':None}],
            'sources':[],'audits':[]}
    def result(self,now=base.NOW):
        return h.import_preview(self.b.plan,self.b.review,self.b.assessment(now.date()),self.state,self.b.checks,now)
    def test_exact_one_course_two_existing_tuition_rows_and_no_writes(self):
        before=copy.deepcopy(self.state);r=self.result()
        self.assertEqual(r['proposed_import_candidate_count'],1);self.assertEqual(r['proposed_tuition_rows'],2)
        self.assertEqual(r['proposed_new_course_records'],0);self.assertEqual(r['proposed_new_tuition_rows'],0)
        proposal=r['proposals'][0];self.assertEqual(proposal['course_id'],'C_UK018_93')
        self.assertEqual(proposal['course_changes']['start_year'],{'before':2026,'proposed':2027})
        self.assertEqual(proposal['proposed_course_details']['duration'],'1 Year')
        self.assertEqual(proposal['proposed_course_details']['location'],'Llandaff Campus')
        for item in proposal['tuition_row_proposals']:
            self.assertEqual(item['proposed']['tuition_fee'],'17600.00');self.assertEqual(item['proposed']['scholarship'],'0.00')
            self.assertIsNone(item['proposed']['tuition_deposit']);self.assertFalse(item['applicant_award_confirmed'])
        self.assertEqual(self.state,before)
    def test_conditional_eu_and_vc_examples_not_awards_or_active_rules(self):
        r=self.result();p=r['proposals'][0];examples={s['scope']:s for s in p['pricing_scenarios']}
        eu=examples['eligible_eu_conditional_example_only']
        self.assertEqual(eu['potential_deduction_gbp'],'6600.00');self.assertEqual(eu['example_net_tuition_gbp'],'11000.00')
        self.assertFalse(eu['applied_to_tuition_rows'])
        self.assertEqual(examples['vice_chancellor_maximum_example_only']['example_net_if_maximum_confirmed_gbp'],'14100.00')
        self.assertEqual(r['active_conditional_price_rules_created'],0);self.assertEqual(r['confirmed_applicant_awards_created'],0)
        self.assertIsNone(p['conditional_funding']['alumni']['deduction_gbp'])
        self.assertIsNone(p['conditional_funding']['full_fee_discount']['deduction_applied_gbp'])
    def test_deposit_message_and_application_unconfirmed_with_no_compare_questions(self):
        r=self.result();p=r['proposals'][0];display=p['comparison_display_preview']
        self.assertIsNone(display['personal_deposit_amount_gbp']);self.assertIn('offer letter',display['deposit_message'])
        self.assertEqual(display['application_status'],'unconfirmed');self.assertFalse(display['published_to_comparison'])
        self.assertEqual(display['eligibility_questions'],{'scholarship':[],'deposit':[]})
        self.assertIsNone(p['deposit_guidance']['personal_deadline']);self.assertIsNone(p['deposit_guidance']['balance_gbp'])
    def test_all_current_47_and_pending_161_retained_hypothetical_counts_labelled(self):
        r=self.result();self.assertEqual(r['retained_cardiff_met_fee_receipts'],47);self.assertEqual(r['pending_fee_reviews'],161)
        self.assertEqual(r['other_pending_count'],160);self.assertEqual(len(r['other_pending_records']),160)
        mba=[x for x in r['other_pending_records'] if x['course_id'] in {'C_UK018_192','C_UK018_193'}]
        self.assertEqual(len(mba),2);self.assertTrue(all(not x['documentary_preparation_candidate'] for x in mba))
        counts=r['hypothetical_counts_after_separate_approved_import']
        self.assertEqual(counts['verified_fee_scopes'],48);self.assertEqual(counts['pending_active_fee_reviews'],160)
        self.assertTrue(counts['hypothetical_only']);self.assertFalse(counts['applied'])
        self.assertFalse(r['database_changes']);self.assertFalse(r['imports_authorised']);self.assertEqual(r['actionable_import_proposals'],0)
    def test_source_drift_or_policy_hold_suppresses_every_import_proposal(self):
        for kind in ('course','ucas','fees','calendar','funding','alumni','deposit','international_guide','public_portal'):
            self.setUp();next(c for c in self.b.checks if c['kind']==kind).update(supported=False,status='source_changed')
            r=self.result();self.assertEqual(r['proposals'],[]);self.assertEqual(r['proposed_tuition_rows'],0)
    def test_expiry_and_course_drift_suppress_preview(self):
        r=self.result(datetime(2026,12,16,8,tzinfo=timezone.utc));self.assertEqual(r['proposed_import_candidate_count'],0)
        self.assertTrue(r['evidence_recheck_required']);self.assertEqual(r['expires_on'],'2026-12-15')
        self.b.current[base.h.CID]['start_year']=2028
        self.assertEqual(self.result()['proposed_import_candidate_count'],0)
    def test_duplicate_or_missing_intl_row_and_wrong_currency_block(self):
        self.state['tuitions'].append({**self.state['tuitions'][0],'id':9003})
        with self.assertRaises(ValueError):self.result()
        self.setUp();self.state['tuitions']=[self.state['tuitions'][1]]
        with self.assertRaises(ValueError):self.result()
        self.setUp();self.state['tuitions'][0]['currency']='EUR'
        with self.assertRaises(ValueError):self.result()
    def test_existing_source_audit_or_scholarship_provenance_never_overwritten(self):
        for table in ('sources','audits'):
            self.setUp();self.state[table]=[{'id':88,'tuition_id':9001}]
            with self.assertRaises(ValueError):self.result()
        self.setUp();self.state['tuitions'][1]['scholarship_source_id']=1
        with self.assertRaises(ValueError):self.result()
    def test_missing_eu_is_not_created_and_other_residencies_preserved(self):
        self.state['tuitions']=[self.state['tuitions'][0]]
        home={'id':9009,'course_id':base.h.CID,'residency':'HOME','currency':'GBP','tuition_fee':'11000','scholarship':'0','tuition_deposit':'0'}
        self.state['tuitions'].append(home)
        r=self.result();self.assertEqual(r['proposed_tuition_rows'],1);self.assertEqual(r['proposed_new_tuition_rows'],0)
        self.assertEqual(r['proposals'][0]['other_residency_rows_preserved'],[home])
    def test_price_year_or_duration_substitution_cannot_make_proposals(self):
        for key,value in [('amount','16000.00'),('academic_year','2027/28'),('duration_months',18)]:
            self.setUp();self.b.plan['prepared_fee'][key]=value
            with self.assertRaises(ValueError):self.result()
    def test_403_retained_and_supported_only_through_explicit_access_review(self):
        failed=copy.deepcopy(self.b.checks);u=next(c for c in failed if c['kind']=='ucas')
        u.update(status='http_error',http_status=403,supported=False,attempts=[{'attempt':1,'http_status':403}])
        self.b.checks=failed;self.assertEqual(self.result()['proposed_import_candidate_count'],0)
        with patch.object(a,'check_sources',return_value=failed):
            self.b.checks=a.checked_sources(ROOT,self.b.plan,base.TODAY,use_ucas_review=True)
        r=self.result();self.assertEqual(r['proposed_import_candidate_count'],1)
        c=next(c for c in r['source_checks'] if c['kind']=='ucas')
        self.assertEqual(c['http_status'],403);self.assertFalse(c['live_projection_matched'])
        self.assertEqual(r['proposals'][0]['provenance_preview']['evidence_expires_on'],'2026-12-15')
    def test_nonfinite_legacy_financial_values_rejected(self):
        for value in ('NaN','Infinity','1e999'):
            self.state['tuitions'][0]['tuition_fee']=value
            with self.assertRaises(ValueError):self.result()

if __name__=='__main__':unittest.main(verbosity=2)
