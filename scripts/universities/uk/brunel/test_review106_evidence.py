"""Offline captured-source checks. No Django setup, live request or database writes."""
import importlib.util,json,shutil,tempfile,unittest
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('brunel_review_evidence',ROOT/'app/scraping/uk/brunel/review106.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.review,cls.baseline=R.load_review(ROOT);cls.rows={x['course_id']:x for x in cls.review['records']}
    def test_exact106_and_212_partition(self):
        self.assertEqual(len(self.rows),106);self.assertEqual(len(self.baseline['tuitions']),212)
        self.assertEqual(sum(self.review['classification_counts'].values()),106)
        self.assertEqual(sum(x['documentary_next_intake_candidate'] is not None for x in self.rows.values()),41)
    def test_all_course_facts_against_captured_html(self):
        self.assertEqual(sum(x['current_course'] is not None for x in self.rows.values()),85)
        self.assertEqual(len(self.review['catalogue']),346)
    def test_january_never_uses_2027_fee(self):
        for n in [46,47,72,73,74,99,100]:
            row=self.rows['C_UK015_'+str(n)];self.assertIsNone(row['documentary_next_intake_candidate'])
            self.assertFalse(row['eligible_for_current_comparison'])
            self.assertTrue(all(not f['applies_to_stored_intake'] for f in row['documentary_fee_observations']))
        self.assertIn('conflicting',self.rows['C_UK015_73']['reason'])
    def test_title_placement_flag_conflicts_stay_held(self):
        for n in [42,43,44,84,85,86,96,97,98]:
            row=self.rows['C_UK015_'+str(n)];self.assertFalse(row['stored']['work_placement']);self.assertIsNone(row['documentary_next_intake_candidate'])
    def test_qualification_online_foundation_not_substituted(self):
        for n in [26,37,51,52,70,71,77,78,79,80,81,82,83]:self.assertIsNone(self.rows['C_UK015_'+str(n)]['documentary_next_intake_candidate'])
        self.assertEqual(self.rows['C_BRU015_RES_04']['classification'],'terminal_mphil_award_duration_and_intake_unconfirmed')
    def test_funding_conditional_no_legacy_inheritance(self):
        f=self.review['funding_review'];self.assertEqual(f['pg_2027_28']['bursary_gbp'],'4000.00');self.assertEqual(f['pg_2027_28']['excellence_gbp'],'6000.00')
        self.assertFalse(f['pg_2027_28']['can_combine_bursary_and_excellence']);self.assertIn('Home-fee',f['legacy109']['conflict'])
        self.assertIsNone(f['deposit']['applicant_deposit_amount']);self.assertFalse(f['deposit']['unknown_is_zero'])
        for row in self.rows.values():self.assertFalse(row['applicant_award_confirmed']);self.assertIsNone(row['applicant_deposit_quote'])
    def test_dates_expiry_no_review_renewal(self):
        for day,fresh in [(date(2026,11,6),False),(date(2026,11,7),True),(date(2026,11,14),True),(date(2026,11,15),False)]:self.assertEqual(R.dated_status(self.review,day)['evidence_recheck_required'],not fresh)
        self.assertIn('passed',R.dated_status(self.review,date(2026,11,14))['january_application_guidance_status'])
        self.assertEqual(self.review['assessment_date'],'2026-11-07')
    def test_tampered_and_missing_review_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)/R.REL;d.mkdir(parents=True)
            p=d/'database-export.json';p.write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'Reviewed file changed'):R.load_review(folder)
            p.unlink()
            with self.assertRaises(FileNotFoundError):R.load_review(folder)
    def test_substituted_duplicate_entry_or_changed_facts_rejected(self):
        with self.assertRaises(ValueError):R.parse_course(b'<html></html>')
        value={'title':'Example','courseStudyMode':[]};raw=('"entry":'+json.dumps(value)).encode()
        with self.assertRaises(ValueError):R.parse_course(raw+b' '+raw)
        self.assertEqual(R.parse_course(raw)['title'],'Example')
    def test_numeric_normalisation_preserves_scholarship_text(self):
        import copy
        x=copy.deepcopy(self.baseline);x['tuitions'][0]['tuition_fee']=str(float(x['tuitions'][0]['tuition_fee']))
        self.assertEqual(R.normalise_snapshot(x),R.normalise_snapshot(self.baseline))
        x['scholarships'][0]['award_value']='5000-6000'
        self.assertEqual(R.normalise_snapshot(x)['scholarships'][0]['award_value'],'5000-6000')
if __name__=='__main__':unittest.main()
