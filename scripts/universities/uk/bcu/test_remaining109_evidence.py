"""Standalone source/partition/negative-evidence checks; no database or network."""
import copy,sys,types,tempfile,shutil,unittest
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[4];pkg=types.ModuleType('bcu109_evidence');pkg.__path__=[str(ROOT/'app/scraping/uk/bcu')];sys.modules['bcu109_evidence']=pkg
from bcu109_evidence import remaining109 as M
R=M.load_review(ROOT);D=ROOT/M.REL;ROWS={s['course_id']:s for s in R['records']}
class EvidenceChecks(unittest.TestCase):
    def test_all109_partition_and_observations(self):
        self.assertEqual(len(ROWS),109);self.assertEqual(sum(R['assessment_counts'].values()),109)
        for x in R['records']:
            for ev in x['current_course_observations']:self.assertEqual(M.observe((D/R['sources'][ev['source_key']]['file']).read_bytes()),ev['observation'])
    def test_explicit_restrictions_are_not_missing_links(self):
        x=ROWS['C_UK012_58'];self.assertTrue(x['candidate_explicit_international_unavailability']);self.assertTrue(any(ev['observation']['international_restriction_explicit'] for ev in x['current_course_observations']))
        x=ROWS['C_UK012_87'];self.assertTrue(x['candidate_banner_panel_conflict']);self.assertEqual(x['assessment'],'international_banner_and_panel_conflict')
    def test_level_placement_and_partner_scope_stay_separate(self):
        self.assertEqual(ROWS['C_UK012_26']['assessment'],'cross_level_or_distinct_award_mapping_unconfirmed')
        self.assertEqual(ROWS['C_UK012_103']['assessment'],'professional_practice_year_not_exactly_advertised')
        self.assertEqual(ROWS['C_UK012_74']['assessment'],'china_UK_delivery_and_duration_scope_unconfirmed')
        self.assertEqual(ROWS['C_UK012_17']['assessment'],'partner_popular_music_international_unavailable')
    def test_new_redirects_and_interest_are_not_open_applications(self):
        x=ROWS['C_UK012_51'];self.assertEqual(x['assessment'],'official_redirect_alias_register_interest_only')
        self.assertTrue(all('advertising-and-branding' in e['final_url'] for e in x['current_course_observations']))
        self.assertTrue(any('Register interest'==l['label'] for e in x['current_course_observations'] for o in e['observation']['international_options'] for l in o['application_links']))
        self.assertFalse(x['exact_stored_intake_confirmed_open'])
    def test_January_MBA_is_not_stored_MSc_one_year(self):
        x=ROWS['C_UK012_118'];self.assertTrue(x['documentary_mapping_candidate'])
        options=[o for e in x['current_course_observations'] for o in e['observation']['international_options']]
        self.assertTrue(any(o['award']=='MBA' and o['starting']=='Jan 2027' and o['duration']=='15 Months' for o in options))
        self.assertFalse(x['approved_for_import'])
    def test_music_award_duration_and_alias_pair_guards(self):
        options=[o for e in ROWS['C_UK012_93']['current_course_observations'] for o in e['observation']['international_options']]
        self.assertTrue(any(o['award']=='MMus' and o['duration']=='2 years' for o in options));self.assertFalse(any(o['award']=='MMus' and o['duration']=='1 year' for o in options))
        self.assertEqual(len(R['duplicate_pairs']),3);self.assertEqual(len({c for p in R['duplicate_pairs'] for c in p['course_ids']}),6)
        self.assertTrue(all(not ROWS[c]['retirement_authorized'] for p in R['duplicate_pairs'] for c in p['course_ids']))
    def test_wrong_award_heading_or_identifier_changes_observation(self):
        x=ROWS['C_UK012_118']['current_course_observations'][0];raw=(D/R['sources'][x['source_key']]['file']).read_bytes()
        for old,new in [(b'Jan 2027',b'Jan 2028'),(b'15 Months',b'12 Months'),(b'PT1602JAN-01I',b'WRONG-MCR')]:
            self.assertIn(old,raw);self.assertNotEqual(M.observe(raw.replace(old,new)),x['observation'])
    def test_integrity_tamper_missing_and_expiry(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/M.REL;shutil.copytree(D,folder)
            source=next(e['source_key'] for x in R['records'] for e in x['current_course_observations'])
            for name in ['review.json',R['sources'][source]['file']]:
                p=folder/name;old=p.read_bytes();p.write_bytes(old+b' ')
                with self.assertRaises(ValueError):M.load_review(tmp)
                p.write_bytes(old)
            (folder/R['sources'][source]['file']).unlink()
            with self.assertRaises(FileNotFoundError):M.load_review(tmp)
        self.assertTrue(M.dated_status(R,date(2026,11,18))['evidence_recheck_required'])
    def test_no_automatic_import_retirement_or_open_scope(self):
        self.assertFalse(R['actionable_import_proposals']);self.assertFalse(R['retirements']);self.assertFalse(R['database_changes']);self.assertFalse(R['api_changes']);self.assertFalse(R['combined_register_changed'])
        self.assertTrue(all(not any(x[k] for k in ['approved_for_import','eligible_for_current_comparison','retirement_authorized','exact_stored_intake_confirmed_open']) for x in R['records']))
if __name__=='__main__':unittest.main(verbosity=2)
