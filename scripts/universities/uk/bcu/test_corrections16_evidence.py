"""Exact16 source and proposal checks; standalone, no database or network."""
import copy,sys,types,tempfile,shutil,unittest
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[4]
pkg=types.ModuleType('bcu16_evidence');pkg.__path__=[str(ROOT/'app/scraping/uk/bcu')];sys.modules['bcu16_evidence']=pkg
from bcu16_evidence import corrections16_preparation as M
P=M.load_plan(ROOT);D=ROOT/M.REL;ROWS={x['course_id']:x for x in P['records']}
def raw(x):return (D/P['sources'][x['course_source_key']]['file']).read_bytes()
class EvidenceChecks(unittest.TestCase):
    def test_exact16_before_after_and_no_activation(self):
        self.assertEqual(len(ROWS),16);self.assertEqual(P['published_option_fee_observations'],15);self.assertEqual(P['unpublished_option_fee_observations'],1)
        for x in ROWS.values():
            self.assertEqual({**x['before_course'],**x['proposed_course_changes']},x['after_course'])
            self.assertEqual(M.validate_course(x,raw(x)),x['selected_option'])
            self.assertTrue(set(x['proposed_course_changes'])<=M.ALLOWED)
            self.assertFalse(any(x[k] for k in ['approved_for_import','eligible_for_current_comparison','scholarship_deduction_approved','numeric_deposit_approved']))
            self.assertEqual(x['after_course']['location'],x['before_course']['location'])
        self.assertEqual(P['actionable_import_proposals'],0)
    def test_seven_identity_bases_and_nine_mapping_holds(self):
        strong={k for k,x in ROWS.items() if x['identity_preparation_status']=='stronger_documentary_identity_basis'}
        self.assertEqual(strong,{'C_UK012_'+k for k in ['118','155','97','51','140','22','23']})
        for k,x in ROWS.items():
            if k not in strong:self.assertIn('explicit-reviewed-mapping-confirmation',x['required_acceptance_for_future_apply'])
        for k in ['22','23','140','51']:
            x=ROWS['C_UK012_'+k];self.assertTrue(x['required_redirects'])
            for key,target in x['required_redirects'].items():self.assertEqual(P['sources'][key]['final_url'],target)
        games=next(s for s in P['sources'].values() if '/placement-with-bulkhead-studio' in s['url'])
        text=(D/games['text_file']).read_text(encoding='utf-8').lower()
        self.assertIn('renamed',text);self.assertIn('september 2025',text)
    def test_january_MBA_exact_standard_option(self):
        x=ROWS['C_UK012_118'];o=x['selected_option']
        self.assertEqual((o['award'],o['starting'],o['duration'],o['amount']),('MBA','Jan 2027','15 Months','20370.00'))
        self.assertEqual(o['application_form']['hidden_fields'],{'mcr':'PT1602JAN-01I','seq':'0006'})
        self.assertIn('accept-qualification-change',x['required_acceptance_for_future_apply'])
        self.assertEqual(x['application_mechanism'],'direct_application_form_advertised')
    def test_May_masters_stage_not_full_MSc_or_annualized(self):
        x=ROWS['C_UK012_155'];o=x['selected_option']
        self.assertEqual((o['starting'],o['duration'],o['amount']),('May 2027','6 Months','6325.00'))
        self.assertEqual(o['application_form']['hidden_fields'],{'mcr':'PT1609MAY-01I','seq':'0006'})
        self.assertIsNone(x['fee_observation']['annualized_amount']);self.assertFalse(x['fee_observation']['whole_programme_total_verified'])
        self.assertIn('explicitly_excluded',x['funding']['international_scheme_status'])
        self.assertFalse(M.dated_status(P,date(2026,11,3))['May2027_individual_application_window_confirmed'])
    def test_future_media_TBC_interest_and_site_qualification_holds(self):
        x=ROWS['C_UK012_51'];self.assertIsNone(x['selected_option']['amount']);self.assertEqual(x['application_mechanism'],'register_interest_only')
        self.assertTrue(any('BArch' in s for s in ROWS['C_UK012_46']['holds']))
        self.assertTrue(any('module' in s for s in ROWS['C_UK012_70']['holds']))
    def test_changed_price_intake_duration_or_application_rejected(self):
        x=ROWS['C_UK012_118'];blob=raw(x)
        for a,b in [(b'20,370',b'20,371'),(b'Jan 2027',b'Jan 2028'),(b'15 Months',b'18 Months'),(b'PT1602JAN-01I',b'OTHER-MCR')]:
            self.assertIn(a,blob)
            with self.assertRaises(ValueError):M.validate_course(x,blob.replace(a,b))
    def test_plan_source_tamper_and_missing_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/M.REL;shutil.copytree(D,folder)
            x=ROWS['C_UK012_155'];key=x['course_source_key']
            for name in ['plan.json',P['sources'][key]['file'],P['sources'][key]['text_file']]:
                f=folder/name;old=f.read_bytes();f.write_bytes(old+b' ')
                with self.assertRaises(ValueError):M.load_plan(tmp)
                f.write_bytes(old)
            (folder/P['sources'][key]['file']).unlink()
            with self.assertRaises(FileNotFoundError):M.load_plan(tmp)
    def test_expiry_and_separate_intake_windows(self):
        self.assertTrue(M.dated_status(P,date(2026,11,2))['evidence_recheck_required'])
        self.assertFalse(M.dated_status(P,date(2026,11,3))['evidence_recheck_required'])
        self.assertTrue(M.dated_status(P,date(2026,11,18))['evidence_recheck_required'])
        self.assertFalse(M.dated_status(P,date(2026,11,3))['September2027_individual_application_window_confirmed'])
    def test_funding_never_creates_applicant_quotes(self):
        for x in ROWS.values():
            self.assertFalse(x['funding']['applicant_award_confirmed']);self.assertFalse(x['funding']['deposit_quote_confirmed'])
            self.assertFalse(x['fee_observation']['applicant_quote_approved'])
        self.assertTrue(P['scholarship_page_questions']);self.assertFalse(P['database_changes']);self.assertFalse(P['api_changes'])
if __name__=='__main__':unittest.main(verbosity=2)
