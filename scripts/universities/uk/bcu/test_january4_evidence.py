"""Captured-source scope, corruption and deadline regressions; no Django/database needed."""
import copy,importlib.util,json,sys,tempfile,unittest,shutil
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('j4',ROOT/'app/scraping/uk/bcu/january4.py');M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
R,F=M.load_review(ROOT);FOLDER=ROOT/M.REL
class EvidenceChecks(unittest.TestCase):
    def blob(self,s):return (FOLDER/R['sources'][s['source_key']]['file']).read_bytes()
    def test_four_exact_international_options(self):
        self.assertEqual({s['course_id'] for s in R['records']},{'C_UK012_116','C_UK012_119','C_UK012_123','C_UK012_124'})
        for s in R['records']:
            o=M.validate_course(s,self.blob(s));self.assertEqual((o['amount'],o['academic_year']),('18970.00','2026/27'))
            self.assertTrue(s['entry_year_only']);self.assertFalse(s['whole_programme_total_guaranteed'])
            self.assertTrue(any('18' in x['duration'] for x in s['excluded_other_options']))
    def test_wrong_intake_mode_year_price_or_application_rejected(self):
        s=R['records'][0];raw=self.blob(s)
        changes=[(b'Jan 2027',b'Jan 2028'),(b'Full Time',b'Part Time'),(b'2026/27',b'2027/28'),(b'18,970',b'18,971'),(s['application_form']['hidden_fields']['mcr'].encode(),b'WRONG-MCR')]
        for a,b in changes:
            with self.subTest(change=a):
                self.assertIn(a,raw)
                with self.assertRaises(ValueError):M.validate_course(s,raw.replace(a,b))
    def test_home_panel_and_other_course_cannot_substitute(self):
        s=R['records'][0];raw=self.blob(s)
        with self.assertRaises(ValueError):M.validate_course(s,raw.replace(b'int-students',b'home-students'))
        with self.assertRaises(ValueError):M.validate_course(s,self.blob(R['records'][1]))
    def test_placement_cannot_supply_standard_option(self):
        s=R['records'][0];changed=copy.deepcopy(s);placement=next(o for o in s['excluded_other_options'] if '18' in o['duration'])
        changed.update({k:placement[k] for k in ['amount','academic_year','application_form']})
        with self.assertRaises(ValueError):M.validate_course(changed,self.blob(s))
    def test_duplicate_exact_heading_rejected(self):
        s=R['records'][0]
        with self.assertRaises(ValueError):M.validate_course(s,self.blob(s)+b'<h1>Ambiguous course</h1>')
    def test_manifest_funding_and_source_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/M.REL;shutil.copytree(FOLDER,folder)
            for name in ['review.json','funding-review.json',R['sources'][R['records'][0]['source_key']]['file']]:
                p=folder/name;original=p.read_bytes();p.write_bytes(original+b' ')
                with self.subTest(file=name),self.assertRaises(ValueError):M.load_review(tmp)
                p.write_bytes(original)
            p=folder/R['sources'][R['records'][0]['source_key']]['file'];p.unlink()
            with self.assertRaises(FileNotFoundError):M.load_review(tmp)
    def test_deadlines_no_unknown_category_fallback(self):
        p='Pakistan_and_Bangladesh';g='Ghana_India_Iran_Nepal_Nigeria_Sierra_Leone_Somalia';o='all_other_countries'
        self.assertIn('confirmation_required',M.application_status(R,None,date(2026,11,3)))
        self.assertIn('confirmation_required',M.application_status(R,'unknown',date(2026,11,3)))
        self.assertEqual(M.application_status(R,'Sri_Lanka',date(2026,11,3)),'published_application_restriction')
        self.assertEqual(M.application_status(R,p,date(2026,11,12)),'application_deadline_passed')
        self.assertIn('before_published',M.application_status(R,g,date(2026,11,12)))
        self.assertEqual(M.application_status(R,o,date(2026,11,18)),'source_evidence_recheck_required')
        for group in [p,g,o]:self.assertEqual(M.application_status(R,group,date(2026,12,5)),'application_deadline_passed')
        self.assertEqual(M.application_status(R,p,date(2026,11,11)),'deadline_today_confirm_time_and_capacity')
        self.assertTrue(M.dated_status(R,date(2026,11,2))['evidence_recheck_required'])
    def test_funding_never_creates_an_applicant_quote(self):
        self.assertEqual(F['confirmed_applicant_awards'],0);self.assertEqual(F['numeric_applicant_deposit_quotes'],0)
        self.assertTrue(F['international_pg_scholarship']['automatic_if_eligible'])
        self.assertIn('never add',F['stacking']['rule'])
        self.assertTrue(any('stage top-up' in x for x in F['international_pg_scholarship']['exclusions']))
        self.assertTrue(F['deposits']['no_universal_deposit_quote'])
        self.assertTrue(F['deposits']['gross_fee_basis_not_net_after_scholarship'])
        self.assertFalse(F['conditional_tuition_examples']['actual_applicant_quote'])
        self.assertFalse(F['deposits']['refunds']['individual_refund_quote_authorized'])
    def test_review_cannot_activate_imports(self):
        for k in ['actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','database_changes','api_changes','combined_register_changed']:self.assertFalse(R[k])
        self.assertTrue(all(s['requires_separate_guarded_import'] for s in R['records']))
if __name__=='__main__':unittest.main(verbosity=2)
