"""Standalone captured-evidence checks; no Django setup or database access."""
import importlib.util,shutil,tempfile,unittest
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[4]
p=ROOT/'app/scraping/uk/birkbeck/remaining32_review.py';spec=importlib.util.spec_from_file_location('remaining32_evidence',p);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
class EvidenceChecks(unittest.TestCase):
 def test_exact_32_and_groups(self):
  r=M.load_review(ROOT);self.assertEqual(r['assessed'],32);self.assertEqual(sorted(r['group_counts'].values()),[1,4,6,21]);self.assertEqual(r['actionable_import_proposals'],0)
 def test_no_import_or_rollforward(self):
  r=M.load_review(ROOT)
  for x in r['records']:
   self.assertEqual(x['stored_intake']['year'],2026);self.assertFalse(x['approved_for_import']);self.assertFalse(x['eligible_for_current_comparison']);self.assertFalse(x['retirement_authorized']);self.assertFalse(x['numeric_deposit_quote_verified'])
 def test_six_exact_research_fee_holds(self):
  candidates=[x['candidate_intake'] for x in M.load_review(ROOT)['records'] if 'candidate_intake' in x];self.assertEqual(len(candidates),6)
  for c in candidates:
   self.assertEqual((c['month'],c['year'],c['duration_years']),('October',2027,4));self.assertIn('To be confirmed',c['fee_block']);self.assertEqual(c['international_fee_status'],'to_be_confirmed');self.assertTrue(c['application_links'])
 def test_partner_window_does_not_establish_autumn(self):
  r=M.load_review(ROOT);now=M.dated_status(r,date(2026,11,2));self.assertEqual(now['partner_application_status'],{'april2027':'within_published_application_window','october2027':'not_yet_open'})
  later=M.dated_status(r,date(2027,4,28));self.assertEqual(later['partner_application_status']['october2027'],'within_published_application_window');self.assertTrue(later['evidence_recheck_required']);self.assertFalse(next(x for x in r['records'] if x['course_id']=='C_UK011_55')['approved_for_import'])
 def test_january_category_deadlines(self):
  r=M.load_review(ROOT);s=M.dated_status(r,date(2026,11,2))['january_deadline_status'];self.assertEqual(s,{'student_visa_main':'before_published_application_deadline','student_visa_pre_cas_checks':'application_deadline_passed'})
  self.assertTrue(all(v=='application_deadline_passed' for v in M.dated_status(r,date(2026,11,10))['january_deadline_status'].values()))
 def test_future_and_expired_review(self):
  r=M.load_review(ROOT)
  for d in [date(2026,11,1),date(2026,11,17)]:self.assertTrue(M.dated_status(r,d)['evidence_recheck_required'])
  self.assertFalse(M.dated_status(r,date(2026,11,2))['evidence_recheck_required'])
 def test_source_integrity_and_missing_file(self):
  r=M.load_review(ROOT)
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);shutil.copytree(ROOT/M.REL,root/M.REL);s=next(s for s in r['sources'].values() if not s['error']);p=root/M.REL/s['file'];blob=p.read_bytes();p.write_bytes(blob+b'changed')
   with self.assertRaisesRegex(ValueError,'checksum'):M.load_review(root)
   p.write_bytes(blob);p.unlink()
   with self.assertRaises(OSError):M.load_review(root)
 def test_manifest_tampering(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);p=root/M.REL/'review.json';p.parent.mkdir(parents=True);p.write_bytes((ROOT/M.REL/'review.json').read_bytes()+b' ')
   with self.assertRaisesRegex(ValueError,'manifest changed'):M.load_review(root)
if __name__=='__main__':unittest.main(verbosity=2)
