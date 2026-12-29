"""Standalone pinned-evidence checks; no Django/database/network operations."""
import importlib.util,json,shutil,tempfile,unittest
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[4];p=ROOT/'app/scraping/uk/bcu/intakes184.py';spec=importlib.util.spec_from_file_location('bcu_intakes184',p);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
class EvidenceChecks(unittest.TestCase):
 def test_all_184_and_baseline(self):
  r,s=M.load_review(ROOT);self.assertEqual(len(s['courses']),184);self.assertEqual(len(s['tuitions']),358);self.assertEqual(s['sources'],[]);self.assertEqual(sum(r['classification_counts'].values()),184)
 def test_candidates_are_not_imports(self):
  r,s=M.load_review(ROOT);self.assertEqual(sum(x['fee_review_candidate'] for x in r['records']),75);self.assertEqual(r['actionable_import_proposals'],0)
  for x in r['records']:self.assertFalse(x['approved_for_import']);self.assertFalse(x['eligible_for_current_comparison']);self.assertEqual(x['stored_intake']['year'],2026)
 def test_four_january_candidates(self):
  r,s=M.load_review(ROOT);ids={x['course_id'] for x in r['records'] if x['fee_review_candidate'] and x['stored_intake']['month']=='January'};self.assertEqual(ids,{'C_UK012_116','C_UK012_119','C_UK012_123','C_UK012_124'})
 def test_award_mismatch_stays_held(self):
  r,s=M.load_review(ROOT);records={x['course_id']:x for x in r['records']}
  for cid in ['C_UK012_117','C_UK012_118']:self.assertEqual(records[cid]['classification'],'qualification_mismatch');self.assertFalse(records[cid]['fee_review_candidate'])
 def test_possible_duplicates_not_retired(self):
  r,s=M.load_review(ROOT);self.assertEqual(len(r['possible_duplicate_pairs']),3)
  for x in r['possible_duplicate_pairs']:self.assertFalse(x['retirement_authorized'])
  self.assertTrue(all(c['is_active'] for c in s['courses']))
 def test_music_on_time_deadline_not_inferred_from_form(self):
  r,s=M.load_review(ROOT);held=[x for x in r['records'] if x['classification']=='conservatoire_late_application_confirmation_required'];self.assertEqual(len(held),2)
  for x in held:self.assertFalse(x['fee_review_candidate'])
 def test_missing_tuition_and_legacy_awards_preserved(self):
  r,s=M.load_review(ROOT);self.assertEqual(len(r['baseline_inventory']['missing_international_tuition_course_ids']),3);self.assertEqual(r['baseline_inventory']['legacy_nonzero_international_scholarship_rows'],165);self.assertEqual(r['baseline_inventory']['legacy_nonzero_deposit_rows'],181);self.assertEqual(r['funding_review']['confirmed_applicant_awards'],0)
 def test_deadline_categories_and_review_expiry(self):
  r,s=M.load_review(ROOT);status=M.dated_status(r,date(2026,11,19));self.assertEqual(status['january2027_deadline_status']['Ghana_India_Iran_Nepal_Nigeria_Sierra_Leone_Somalia'],'published_application_date_passed');self.assertEqual(status['january2027_deadline_status']['all_other_countries'],'before_published_application_date');self.assertTrue(status['evidence_recheck_required'])
  self.assertEqual(M.dated_status(r,date(2026,11,18))['january2027_deadline_status']['Ghana_India_Iran_Nepal_Nigeria_Sierra_Leone_Somalia'],'deadline_today_confirm_time_and_capacity');self.assertFalse(M.dated_status(r,date(2026,11,2))['evidence_recheck_required']);self.assertTrue(M.dated_status(r,date(2026,11,1))['evidence_recheck_required'])
 def test_source_tamper_blocks(self):
  r,s=M.load_review(ROOT)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(ROOT/M.REL,root/M.REL);source=next(s for s in r['sources'].values() if not s['error']);p=root/M.REL/source['html_file'];p.write_bytes(p.read_bytes()+b'changed')
   with self.assertRaisesRegex(ValueError,'checksum'):M.load_review(root)
 def test_numeric_formats_do_not_hide_amount_changes(self):
  import copy
  r,s=M.load_review(ROOT);other=copy.deepcopy(s);other['tuitions'][0]['tuition_fee']=str(float(other['tuitions'][0]['tuition_fee']))
  self.assertEqual(M.normalise_snapshot(s),M.normalise_snapshot(other));other['tuitions'][0]['tuition_fee']=str(float(other['tuitions'][0]['tuition_fee'])+0.01)
  self.assertNotEqual(M.normalise_snapshot(s),M.normalise_snapshot(other))
 def test_snapshot_and_manifest_tamper(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);folder=root/M.REL;folder.mkdir(parents=True);original=(ROOT/M.REL/'review.json').read_bytes();(folder/'review.json').write_bytes(original+b' ')
   with self.assertRaisesRegex(ValueError,'manifest'):M.load_review(root)
   (folder/'review.json').write_bytes(original);(folder/'database-export.json').write_bytes(b'{}')
   with self.assertRaisesRegex(ValueError,'export checksum'):M.load_review(root)
if __name__=='__main__':unittest.main(verbosity=2)
