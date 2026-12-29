"""Standalone evidence/scope/connector checks. Temporary files only; no DB/network."""
import copy,importlib,json,shutil,sys,tempfile,unittest
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from app.scraping.uk.newman import review126 as N,connector as C
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.r,cls.base,cls.funding,cls.obs=N.load_review(ROOT)
 def test_exact126_inventory_and_source_coverage(self):
  self.assertEqual(len(self.r['records']),126);self.assertEqual(sum(self.r['classification_counts'].values()),126);self.assertEqual(len(self.r['source_receipts']),234)
  self.assertEqual(len(self.obs['course_pages']),87);self.assertEqual(len(self.obs['public_modes']),115)
  self.assertEqual(len(self.base['tuitions']),252);self.assertEqual(self.base['sources'],[])
 def test_six_exact_january_international_candidates(self):
  ids={x['course_id'] for x in self.r['records'] if x['documentary_fee_proposals']};self.assertEqual(ids,N.PGT_IDS)
  for record in self.r['records']:
   for p in record['documentary_fee_proposals']:
    self.assertTrue(N.valid_january_proposal(p,self.obs));self.assertEqual(p['published_tuition'],'13500.00');self.assertEqual(p['automatic_excellence_award_policy'],'5500.00');self.assertIsNone(p['deposit_amount']);self.assertIsNone(p['application_submission_deadline'])
 def test_no_import_award_quote_or_retirement(self):
  for x in self.r['records']:
   self.assertTrue(x['reason'] and x['next_action']);self.assertFalse(x['approved_for_import']);self.assertFalse(x['eligible_for_current_comparison']);self.assertFalse(x['retirement_authorized'])
  for k in ['actionable_import_proposals','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','verified_international_fee_receipts','retirements']:self.assertEqual(self.r[k],0)
 def test_substituted_intake_mode_duration_price_or_link_rejected(self):
  record=next(x for x in self.r['records'] if x['course_id']=='C_UK013_49');p=record['documentary_fee_proposals'][0]
  for field,value in [('start-date','January 2028'),('study-mode','Part-time'),('course-length','2 years')]:
   wrong=copy.deepcopy(self.obs);wrong['public_modes'][p['mode_id']]['data'][field]=value
   self.assertFalse(N.valid_january_proposal(p,wrong))
  for field,value in [('academic_year','2027/28'),('published_tuition','11250.00'),('mode_id','9747'),('qualification','MSc'),('automatic_excellence_award_policy','5000.00'),('published_policy_net_if_eligible','8500.00')]:
   wrong=copy.deepcopy(p);wrong[field]=value;self.assertFalse(N.valid_january_proposal(wrong,self.obs))
  wrong=copy.deepcopy(p);wrong['international_apply_links'][0]['url']='https://www.newm.uk/apply';self.assertFalse(N.valid_january_proposal(wrong,self.obs))
 def test_automatic_award_is_exact_year_mode_category(self):
  pg=N.policy_terms(self.funding,'2026/27','full_time','postgraduate_taught');self.assertEqual(pg['award'],'5500.00')
  ug=N.policy_terms(self.funding,'2026/27','full_time','undergraduate_taught');self.assertEqual(ug['award'],'1500.00')
  for y,m,c,res in [('2027/28','full_time','postgraduate_taught','INTL'),('2026/27','part_time','postgraduate_taught','INTL'),('2026/27','full_time','research','INTL'),('2026/27','full_time','postgraduate_taught','HOME')]:self.assertIsNone(N.policy_terms(self.funding,y,m,c,res))
 def test_deposit_milestone_is_not_universal_CAS_amount(self):
  d=self.funding['deposit'];self.assertEqual(d['enrolment_minimum_percent'],50);self.assertIsNone(d['numeric_amount_approved']);self.assertFalse(d['enrolment_minimum_is_universal_CAS_deposit']);self.assertFalse(d['application_submission_cutoff_is_separately_confirmed'])
 def test_sanctuary_legacy_identity_and_maintenance_not_tuition(self):
  self.assertEqual(self.funding['legacy_scholarship_review']['id'],106);self.assertEqual(self.funding['legacy_scholarship_review']['status'],'scheme_identity_source_conflict');self.assertFalse(self.funding['Sanctuary']['study_travel_support_is_tuition_deduction']);self.assertEqual(self.base['scholarships'][0]['award_value'],'1000.00-3000.00')
 def test_GREAT_milestone_and_MPH_intake_conflict(self):
  g=self.funding['GREAT'];self.assertEqual(g['eligibility_milestone'],'2026-11-01');self.assertEqual(g['milestone_status'],'passed on assessment date');self.assertTrue(g['other_funding_excluded']);self.assertIn('September 2027 only',g['exact_course_intake_conflict'])
 def test_alternative_month_requires_separate_approval(self):
  byid={x['course_id']:x for x in self.r['records']}
  p=byid['C_UK013_47']['documentary_fee_proposals'][0];self.assertEqual(p['stored_intake']['month'],'May');self.assertTrue(p['alternative_month_not_assumed_equivalent']);self.assertTrue(p['requires_separate_intake_approval'])
  self.assertEqual(byid['C_UK013_07']['classification'],'qualification_or_duration_correction_candidate')
 def test_review_age_not_renewed(self):
  self.assertFalse(N.dated_status(self.r,date(2026,11,5))['evidence_recheck_required']);self.assertFalse(N.dated_status(self.r,date(2026,11,19))['evidence_recheck_required']);self.assertTrue(N.dated_status(self.r,date(2026,11,20))['evidence_recheck_required']);self.assertTrue(N.dated_status(self.r,date(2026,11,4))['evidence_recheck_required'])
 def test_manifest_tampering_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   folder=Path(tmp)/N.REL;folder.mkdir(parents=True)
   for name in N.PINS:shutil.copyfile(ROOT/N.REL/name,folder/name)
   p=folder/'observations.json';p.write_bytes(p.read_bytes()+b' ')
   with self.assertRaises(ValueError):N.load_review(tmp)
 def test_connector_repeat_CRLF_BOM_and_tamper(self):
  raw=(ROOT/'app/views.py').read_bytes();installed=C.patch(raw);self.assertEqual(C.patch(installed),installed)
  lf=raw.replace(b'\r\n',b'\n');bare=lf.replace(C.BLOCK.encode(),b'');out=C.patch(bare);self.assertEqual(out.replace(C.BLOCK.encode(),b'',1),bare)
  crlf=bare.replace(b'\n',b'\r\n');out=C.patch(crlf);self.assertEqual(out.replace(C.BLOCK.encode().replace(b'\n',b'\r\n'),b'',1),crlf)
  self.assertTrue(C.patch(b'\xef\xbb\xbf'+bare.lstrip(b'\xef\xbb\xbf')).startswith(b'\xef\xbb\xbf'))
  with self.assertRaises(ValueError):C.patch(installed.replace(b'if university_id == "UK013":',b'if university_id == "UK014":'))
 def test_numeric_export_comparison_preserves_award_ranges(self):
  changed=copy.deepcopy(self.base);changed['tuitions'][0]['tuition_fee']='12500.000';self.assertEqual(N.normalise_snapshot(changed),N.normalise_snapshot(self.base));changed['tuitions'][0]['tuition_fee']='12500.001';self.assertNotEqual(N.normalise_snapshot(changed),N.normalise_snapshot(self.base))
  self.assertEqual(N.normalise_snapshot(self.base)['scholarships'][0]['award_value'],'1000.00-3000.00')
if __name__=='__main__':unittest.main(verbosity=2)
