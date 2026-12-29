"""Source-scope regressions; standalone, no database/network operations."""
import copy,sys,types,json,hashlib,tempfile,shutil,unittest
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[4]
pkg=types.ModuleType('september_evidence');pkg.__path__=[str(ROOT/'app/scraping/uk/bcu')];sys.modules['september_evidence']=pkg
from september_evidence import september71 as S
R,F=S.load_review(ROOT);D=ROOT/S.REL
class EvidenceChecks(unittest.TestCase):
    def blob(self,s):return (D/R['sources'][s['source_key']]['file']).read_bytes()
    def text(self,key):return (D/R['sources'][key]['text_file']).read_text(encoding='utf-8')
    def test_all71_exact_options_and_entry_year(self):
        self.assertEqual(len(R['records']),71);self.assertEqual(sum(s['amount'] is not None for s in R['records']),70)
        for s in R['records']:
            S.validate_record(s,self.blob(s));self.assertTrue(s['entry_year_only']);self.assertFalse(s['whole_programme_total_guaranteed']);self.assertFalse(s['eligible_for_current_comparison'])
    def test_wrong_intake_year_price_or_mode_rejected(self):
        s=next(x for x in R['records'] if x['amount']=='19220.00');raw=self.blob(s)
        for old,new in [(b'Sep 2027',b'Sep 2026'),(b'2027/28',b'2026/27'),(b'19,220',b'19,221'),(b'Full Time',b'Part Time'),(b'int-students',b'not-international')]:
            self.assertIn(old,raw)
            with self.subTest(change=old),self.assertRaises(ValueError):S.validate_record(s,raw.replace(old,new))
    def test_placement_topup_foundation_and_duplicate_heading(self):
        s=R['records'][0];changed=copy.deepcopy(s);changed['duration_months']=24
        with self.assertRaises(ValueError):S.validate_record(changed,self.blob(s))
        with self.assertRaises(ValueError):S.validate_record(s,self.blob(s)+b'<h1>Another award</h1>')
        pg=next(x for x in R['records'] if any('Placement' in o['duration'] for o in x['other_options']));changed=copy.deepcopy(pg);changed['duration_months']=18
        with self.assertRaises(ValueError):S.validate_record(changed,self.blob(pg))
        self.assertTrue(all(s['entry_year_only'] for s in R['records'] if 'Foundation' in s['stored_title']))
    def test_mental_health_TBC_cannot_borrow_adult_fee(self):
        s=next(x for x in R['records'] if x['course_id']=='C_UK012_132');self.assertIsNone(s['amount']);self.assertEqual(s['exact_option']['fee_text'],'TBC')
        with self.assertRaises(ValueError):S.validate_record(s,self.blob(s).replace(b'TBC','£19,220 in 2027/28'.encode()))
    def test_register_interest_is_not_open_application(self):
        interest=[s for s in R['records'] if s['application_status'].startswith('register_interest')]
        self.assertEqual({s['course_id'] for s in interest},{'C_UK012_128','C_UK012_69'})
        for s in interest:
            self.assertFalse(s['individual_application_window_confirmed']);self.assertFalse(s['approved_for_import'])
            with self.assertRaises(ValueError):S.validate_record(s,self.blob(s).replace(b'Register interest',b'Apply Online'))
    def test_deadlines_remain_unpublished_no_January_or_generic_rollforward(self):
        windows=R['application_review'];self.assertIn('unpublished',windows['september2027_international_dates_status'])
        self.assertIn('February 2027',self.text(windows['source_key']));self.assertTrue(all(s['international_deadline'] is None for s in R['records']))
        self.assertFalse(windows['generic_ug_ucas_context']['international_final_deadline_confirmed']);self.assertIn('not_a_verified',windows['generic_pg_context']['status'])
        self.assertEqual({s['system'] for s in windows['ucas_exact_routes']},{'UCAS Conservatoires','UCAS Undergraduate'})
        self.assertTrue(S.dated_status(R,date(2027,2,1))['international_deadline_publication_recheck_due']);self.assertTrue(S.dated_status(R,date(2026,11,18))['evidence_recheck_required'])
    def test_funding_cohort_and_maintenance_scope(self):
        for k in F['international_scholarships']['source_keys']:
            text=self.text(k);self.assertIn('September 2026',text);self.assertIn('January 2027',text)
        grad=self.text(F['graduate_scholarship']['source_key']);self.assertIn('2027/28',grad);self.assertIn('first time in the 2026/27',grad.replace('\n',' '));self.assertFalse(F['graduate_scholarship']['deduction_authorized'])
        sport=next(x for x in F['excluded_or_separate_support'] if x['scheme']=='Sport Scholarship');self.assertIn('does not provide any discount towards tuition fees',self.text(sport['source_key']).replace('\n',' '))
        self.assertTrue(all(x['deduction_authorized'] is False for x in F['excluded_or_separate_support']))
    def test_manifest_funding_source_tamper_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/S.REL;shutil.copytree(D,folder)
            for name in ['review.json','funding-review.json',R['sources'][R['records'][0]['source_key']]['file']]:
                p=folder/name;old=p.read_bytes();p.write_bytes(old+b' ')
                with self.subTest(file=name),self.assertRaises(ValueError):S.load_review(tmp)
                p.write_bytes(old)
            p=folder/R['sources'][R['records'][0]['source_key']]['file'];p.unlink()
            with self.assertRaises(FileNotFoundError):S.load_review(tmp)
    def test_no_import_quote_or_funding_activation(self):
        for k in ['actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','database_changes','api_changes','combined_register_changed']:self.assertFalse(R[k])
        self.assertFalse(F['deposits']['numeric_quote_authorized']);self.assertFalse(F['comparison_questions_added'])
if __name__=='__main__':unittest.main(verbosity=2)
