"""Offline pinned evidence/source-response checks. No Django startup or database writes."""
import copy
import json
import sys
import types
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

roots = list(Path(__file__).resolve().parents) + [Path.cwd(), *Path.cwd().parents]
root = next(p for p in roots if (p / 'app/scraping/uk/brunel/guarded10_preparation.py').is_file() and (p / 'data/universities/uk/brunel/review106/database-export.json').is_file())
for name, p in [('app', root/'app'), ('app.scraping', root/'app/scraping'), ('app.scraping.uk', root/'app/scraping/uk'), ('app.scraping.uk.brunel', root/'app/scraping/uk/brunel')]:
    if name not in sys.modules:
        m = types.ModuleType(name); m.__path__ = [str(p)]; sys.modules[name] = m
from app.scraping.uk.brunel import guarded10_preparation as G, remaining65 as R, owned41 as O, september41 as E

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = G.load_plan(root); cls.base = O.baseline(root); cls.review = R.load(root); cls.owned = O.load_plan(root)
        cls.rows = {r['course_id']: r for r in cls.plan['records']}; cls.today = date(2026,11,8)
    def response(self, key, code=200, content=None, url=None):
        src = self.plan['sources'][key]
        return SimpleNamespace(status_code=code, url=url or src['url'], content=content if content is not None else (root/G.REL/src['file']).read_bytes())
    def validate(self, plan):
        return G.validate(plan, self.base, self.review, self.owned)
    def test_exact_ten_before_after_and_fiftyfive_reasons(self):
        self.assertEqual(set(self.rows), R.CANDIDATE_IDS); self.assertEqual(self.plan['level_counts'], {'UG':6,'PG':4})
        self.assertEqual(len(self.plan['other55_preserved']),55)
        for r in self.rows.values():
            self.assertEqual(r['before_course']['title'],r['proposed_course']['title']); self.assertEqual(r['before_course']['duration'],r['proposed_course']['duration']); self.assertTrue(set(r['changed_course_fields']) <= G.ALLOWED_CHANGES)
    def test_nine_explicit_placement_flags_and_standard_automotive(self):
        self.assertEqual(sum(r['work_placement'] for r in self.rows.values()),9)
        for cid in R.PLACEMENT_IDS:
            r=self.rows[cid]; self.assertFalse(r['before_course']['work_placement']); self.assertTrue(r['proposed_course']['work_placement']); self.assertTrue(r['requires_separate_placement_flag_approval'])
        self.assertIn('AUMOEN22FTD',self.rows['C_UK015_63']['exact_application_link']['url'])
    def test_standard_or_short_internship_cannot_supply_placement(self):
        for cid in ['C_UK015_42','C_UK015_96','C_UK015_97','C_UK015_98']:
            bad=copy.deepcopy(self.plan); r=next(v for v in bad['records'] if v['course_id']==cid)
            r['exact_application_link']['url']=r['exact_application_link']['url'].replace('SKD','FTD').replace('EPFPD','FTD');
            with self.assertRaises(ValueError):self.validate(bad)
        bad=copy.deepcopy(self.plan);r=next(v for v in bad['records'] if v['course_id']=='C_UK015_63');r['exact_application_link']['url']=r['exact_application_link']['url'].replace('AUMOEN22FTD','AUMOEN22FPD')
        with self.assertRaises(ValueError):self.validate(bad)
    def test_wrong_intake_year_mode_delivery_or_price_rejected(self):
        for field,value in [('academic_year','2026/27'),('study_year',2),('study_mode','part_time'),('delivery','online'),('gross_annual_tuition_gbp','1.00')]:
            bad=copy.deepcopy(self.plan);bad['records'][0][field]=value
            with self.assertRaises(ValueError):self.validate(bad)
        bad=copy.deepcopy(self.plan);bad['records'][0]['proposed_course']['start_month']='January'
        with self.assertRaises(ValueError):self.validate(bad)
    def test_no_whole_programme_placement_or_future_year_inference(self):
        for r in self.rows.values():
            self.assertEqual(r['study_year'],1)
            for field in ['whole_programme_total_quote','future_year_fee_quote','placement_year_fee_quote']:self.assertIsNone(r[field])
        bad=copy.deepcopy(self.plan);bad['records'][0]['whole_programme_total_quote']='71680.00'
        with self.assertRaises(ValueError):self.validate(bad)
    def test_conditional_scholarships_are_separate_and_not_applicant_awards(self):
        for r in self.rows.values():
            self.assertFalse(r['scholarship_quote_approved']);self.assertFalse(r['import_authorized'])
            for s in r['conditional_net_previews']:self.assertFalse(s['applicant_award_confirmed']);self.assertTrue(s['not_additive']);self.assertFalse(s['placement_year_calculation_approved'])
        pg=self.rows['C_UK015_63']['conditional_net_previews'];self.assertEqual([s['conditional_net_annual_tuition_gbp'] for s in pg],['19535.00','21535.00','21704.75'])
    def test_two_new_eu_conflicts_and_seven_owned_conflicts_unchanged(self):
        held=[r['course_id'] for r in self.rows.values() if any(s['status']=='published_net_arithmetic_conflict_hold' for s in r['conditional_net_previews'])];self.assertEqual(set(held),{'C_UK015_84','C_UK015_85'})
        self.assertEqual(sum(s['status']=='published_net_arithmetic_conflict_hold' for r in self.owned['records'] for s in r['conditional_net_previews']),7)
        bad=copy.deepcopy(self.plan);r=next(v for v in bad['records'] if v['course_id']=='C_UK015_84');r['conditional_net_previews'][0]['conditional_net_annual_tuition_gbp']='17445.00'
        with self.assertRaises(ValueError):self.validate(bad)
    def test_unknown_offer_deposit_stays_null(self):
        self.assertIsNone(self.plan['deposit_policy']['applicant_balance'])
        for r in self.rows.values():self.assertIsNone(r['deposit_quote']);self.assertFalse(r['legacy_deposit_inheritance'])
        bad=copy.deepcopy(self.plan);bad['records'][0]['deposit_quote']='5000.00'
        with self.assertRaises(ValueError):self.validate(bad)
    def test_all_twenty_three_captured_source_projections_match(self):
        for key in self.plan['sources']:
            self.assertEqual(G.check_response(self.plan,key,self.response(key),root,self.today,True)['status'],'live_projection_matched',key)
    def test_changed_source_price_or_application_cannot_fallback(self):
        key='captures/automotive-and-motorsport-engineering-msc';raw=self.response(key).content
        for before,after in [(b'25535',b'25536'),(b'AUMOEN22FTD',b'AUMOEN22FPD')]:
            self.assertIn(before,raw);changed=raw.replace(before,after)
            self.assertEqual(G.check_response(self.plan,key,self.response(key,content=changed),root,self.today,True)['status'],'blocked')
    def test_redirect_404_500_503_and_blank_body_cannot_fallback(self):
        key='policies/deposits'
        for code in [301,302,404,500,503]:self.assertEqual(G.check_response(self.plan,key,self.response(key,code),root,self.today,True)['status'],'blocked')
        self.assertEqual(G.check_response(self.plan,key,self.response(key,url='https://www.brunel.ac.uk/different'),root,self.today,True)['status'],'blocked')
        self.assertEqual(G.check_response(self.plan,key,self.response(key,content=b''),root,self.today,True)['status'],'blocked')
    def test_access_failure_fallback_explicit_and_date_preserving(self):
        key='policies/deposits'
        for code in [403,429]:
            self.assertEqual(G.check_response(self.plan,key,self.response(key,code),root,self.today,False)['status'],'blocked')
            result=G.check_response(self.plan,key,self.response(key,code),root,self.today,True);self.assertTrue(result['status'].startswith('reviewed_capture'));self.assertFalse(result['evidence_date_renewed'])
        self.assertEqual(G.check_response(self.plan,key,None,root,self.today,True,error=ValueError('unexpected'))['status'],'blocked')
        self.assertEqual(G.check_response(self.plan,key,None,root,self.today,True,error=TimeoutError())['status'],'reviewed_capture_after_network_failure')
    def test_expiry_blocks_before_on_after_dates_and_does_not_renew_owned41(self):
        self.assertFalse(G.fresh(self.plan,date(2026,11,7)));self.assertTrue(G.fresh(self.plan,date(2026,11,14)));self.assertFalse(G.fresh(self.plan,date(2026,11,15)));self.assertEqual(self.owned['expires_on'],'2026-11-14')
        self.assertTrue(all(s['status']=='blocked' for s in G.revalidate(self.plan,root,date(2026,11,15),True,lambda u:self.fail('Expired evidence must not fetch.')).values()))
    def test_source_failure_suppresses_related_preview_without_activating_imports(self):
        checks={k:dict(status='live_projection_matched') for k in self.plan['sources']};checks['policies/pg-excellence-2027']['status']='blocked';report=G.report(self.plan,checks,self.today)
        self.assertEqual(report['supported_fee_preparation_count'],10);self.assertEqual(report['status'],'preparation_requires_source_recheck')
        for r in report['records']:
            for s in r['conditional_net_previews']:
                if s['scheme']=='pg_excellence':self.assertIsNone(s['conditional_net_annual_tuition_gbp'])
        self.assertFalse(report['actionable_import_proposals']);self.assertFalse(report['database_changes'])
    def test_duplicate_id_query_and_other_course_drift_rejected(self):
        bad=copy.deepcopy(self.plan);bad['records'][0]['exact_application_link']['url']+='&code1=OTHER'
        with self.assertRaises(ValueError):self.validate(bad)
        bad=copy.deepcopy(self.plan);bad['records'][0]['proposed_course']['title']='Different award'
        with self.assertRaises(ValueError):self.validate(bad)
    def test_saved_questions_and_trimmed_url_are_explicit(self):
        questions=json.loads((root/G.REL/'scholarship_questions.json').read_text(encoding='utf-8'));self.assertEqual(set(questions['course_ids']),G.IDS);self.assertIn('work_placement',questions['course_binding'])
        link=self.rows['C_UK015_84']['exact_application_link'];self.assertNotEqual(link['raw_url'],link['url']);self.assertEqual(link['raw_url'].strip(),link['url'])

if __name__=='__main__':unittest.main(verbosity=2)
