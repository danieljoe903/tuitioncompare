"""Offline checks. No Django setup, writes, network requests or source renewal."""
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result
h=module('may3','app/scraping/uk/cardiff_met/may3_review.py')
p=module('prior','app/scraping/uk/cardiff_met/remaining168_review.py')

class Checks(unittest.TestCase):
    def setUp(self):
        self.review=h.load_review(ROOT);self.prior=p.load_review(ROOT)
        self.current={r['course_id']:{**r['stored_snapshot'],'course_id':r['course_id'],'is_active':True}
            for r in self.prior['records'] if r['course_id'] not in h.SEPTEMBER7}
        self.owned={f'prior_fixture_{i}' for i in range(40)}|h.SEPTEMBER7
    def result(self,day=date(2026,12,8)):
        return h.reconcile(self.review,self.prior,self.current,self.owned,day)
    def test_exact_three_and_158_prior_reasons_preserved(self):
        r=self.result();self.assertEqual(r['documentary_preparation_candidate_ids'],['C_UK018_93'])
        self.assertEqual(len(r['mba_pathway_hold_ids']),2);self.assertEqual(r['other_pending_count'],158)
        prior={x['course_id']:x for x in self.prior['records']}
        for row in r['other_pending_records']:
            self.assertEqual(row['finding'],prior[row['course_id']]['finding']);self.assertFalse(row['evidence_renewed'])
        self.assertEqual(r['active_pending_records'],161);self.assertEqual(r['retained_fee_receipts'],47)
    def test_missing_owned_overlap_or_inactive_scope_rejected(self):
        self.current.pop('C_UK018_93')
        with self.assertRaises(ValueError):self.result()
        self.setUp();self.owned.remove('prior_fixture_0');self.owned.add('C_UK018_93')
        with self.assertRaises(ValueError):self.result()
        self.setUp();self.current['C_UK018_192']['is_active']=False
        with self.assertRaises(ValueError):self.result()
    def test_msc_drift_suppresses_candidate_without_changing_other_holds(self):
        self.current['C_UK018_93']['start_month']='September'
        r=self.result();self.assertEqual(r['documentary_preparation_candidate_ids'],[])
        self.assertEqual(r['stored_course_drift_ids'],['C_UK018_93']);self.assertEqual(len(r['mba_pathway_hold_ids']),2)
    def test_expiry_and_pre_review_do_not_grant_preparation_or_renew(self):
        for day in (date(2026,12,7),date(2026,12,16)):
            r=self.result(day);self.assertTrue(r['evidence_recheck_required']);self.assertEqual(r['documentary_preparation_candidate_ids'],[])
        self.assertEqual(self.review['expires_on'],'2026-12-15')
    def test_substituted_may_option_fee_year_and_duration_rejected(self):
        original=copy.deepcopy(self.review)
        for key,value in [('academic_year','2027/28'),('intake_month','September'),('documentary_gross_fee_band_gbp','16000.00'),
            ('documentary_duration_months',18),('ucas_option_id','a2350cb8-9dc9-48d3-99b8-deab16d55590')]:
            self.review=copy.deepcopy(original);next(r for r in self.review['records'] if r['course_id']=='C_UK018_93')[key]=value
            with self.assertRaises(ValueError,msg=key):self.result()
    def test_mba_shared_option_does_not_authorise_two_pathways_or_total_fee(self):
        rows=[r for r in self.review['records'] if r['qualification']=='MBA']
        self.assertEqual(rows[0]['ucas_option_id'],rows[1]['ucas_option_id'])
        for row in rows:
            self.assertEqual(row['documentary_duration_months'],16)
            self.assertFalse(row['documentary_preparation_candidate']);self.assertFalse(row['pathway_specific_may_application_binding_confirmed'])
            self.assertIn('fee_period_confirmation',row['fee_basis_status'])
        rows[0]['documentary_preparation_candidate']=True
        with self.assertRaises(ValueError):self.result()
    def test_conditional_award_examples_do_not_write_personal_net_or_stack(self):
        for r in self.review['records']:
            f=r['funding'];gross=float(r['documentary_gross_fee_band_gbp'])
            self.assertEqual(gross-float(f['eu']['deduction_gbp']),float(f['eu']['example_net_gbp']))
            self.assertEqual(gross-float(f['general_international']['published_maximum_gbp']),float(f['general_international']['maximum_example_net_gbp']))
            self.assertIsNone(f['confirmed_applicant_deduction_gbp']);self.assertIsNone(f['confirmed_applicant_net_gbp'])
            self.assertIsNone(f['alumni']['deduction_gbp']);self.assertFalse(f['alumni']['may2027_application_confirmed'])
            self.assertTrue(f['full_fee_discount']['eu_scholarship_recipients_excluded'])
        self.review['records'][0]['funding']['confirmed_applicant_deduction_gbp']='6500.00'
        with self.assertRaises(ValueError):self.result()
    def test_deposit_null_and_bst_deadline_not_inferred_from_percentage(self):
        self.assertEqual(self.review['calendar']['deposit_deadline_uk'],'2027-04-02T12:00:00+01:00')
        for r in self.review['records']:
            self.assertIsNone(r['deposit']['amount_gbp']);self.assertIsNone(r['deposit']['personal_deadline'])
        self.review['records'][0]['deposit']['amount_gbp']='9750.00'
        with self.assertRaises(ValueError):self.result()
    def test_route_publication_and_deadline_do_not_confirm_capacity(self):
        for r in self.result()['records']:
            self.assertFalse(r['application_open_confirmed']);self.assertFalse(r['capacity_confirmed'])
            self.assertFalse(r['quote_authority_granted']);self.assertEqual(r['actionable_import_proposals'],0)
        self.assertTrue(self.review['login_does_not_confirm_course_intake_availability'])
        self.assertTrue(self.review['calculator']['requires_user_supplied_total_fee'])
    def test_tampered_or_symlink_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/h.MANIFEST;path.parent.mkdir(parents=True)
            path.write_bytes((ROOT/h.MANIFEST).read_bytes()+b' ')
            with self.assertRaises(ValueError):h.load_review(root)
            from unittest.mock import patch
            path.write_bytes((ROOT/h.MANIFEST).read_bytes())
            with patch.object(Path,'is_symlink',return_value=True):
                with self.assertRaises(ValueError):h.load_review(root)
    def test_may_projection_cannot_use_a_generic_september_selection(self):
        row=next(r for r in self.review['records'] if r['course_id']=='C_UK018_93')
        source=next(s for s in self.review['source_captures'] if s['url']==row['ucas_option_url'])
        for selector in source['projection']['selectors']:
            if selector['label']=='Starting date':
                for option in selector['choices']:
                    option['selected']=option['text']=='21 September 2026'
        with self.assertRaises(ValueError):self.result()

if __name__=='__main__':unittest.main(verbosity=2)
