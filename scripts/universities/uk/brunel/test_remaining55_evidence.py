"""Offline all55 evidence/scope tests; no Django initialization or database writes."""
import copy,json,sys,types,unittest
from datetime import date
from pathlib import Path
roots=list(Path(__file__).resolve().parents)+[Path.cwd(),*Path.cwd().parents]
root=next(p for p in roots if (p/'app/scraping/uk/brunel/remaining55.py').is_file() and (p/'data/universities/uk/brunel/review106/database-export.json').is_file())
for name,p in [('app',root/'app'),('app.scraping',root/'app/scraping'),('app.scraping.uk',root/'app/scraping/uk'),('app.scraping.uk.brunel',root/'app/scraping/uk/brunel')]:
 if name not in sys.modules:m=types.ModuleType(name);m.__path__=[str(p)];sys.modules[name]=m
from app.scraping.uk.brunel import remaining55 as R,owned10 as N,owned41 as O
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.review=R.load(root);cls.base=O.baseline(root);cls.rows={r['course_id']:r for r in cls.review['records']}
 def test_exact55_partition_and_original_reasons(self):
  self.assertEqual(len(self.rows),55);self.assertTrue(set(self.rows).isdisjoint(N.IDS|R.G.E.IDS));self.assertTrue(all(r['original_reason'] and r['prior_remaining65_reason'] and r['reason'] for r in self.rows.values()))
 def test_no_import_retirement_or_scholarship_deposit_quote(self):
  self.assertFalse(any(self.review[k] for k in R.ZERO))
  for r in self.rows.values():self.assertFalse(r['approved_for_import']);self.assertFalse(r['eligible_for_current_comparison']);self.assertIsNone(r['applicant_deposit_quote']);self.assertFalse(r['retirement_authorized'])
 def test_medicine_international_and_home_deadlines_do_not_mix(self):
  r=self.rows['C_UK015_76'];lead=r['review_lead'];self.assertEqual(lead['international_apply_by'],'2027-06-30');self.assertEqual(lead['home_apply_by'],'2026-10-15');self.assertEqual(lead['gross_annual_tuition_gbp'],'49395.00');self.assertFalse(lead['import_approved'])
  bad=copy.deepcopy(self.review);next(r for r in bad['records'] if r['course_id']=='C_UK015_76')['review_lead']['international_apply_by']='2026-10-15'
  with self.assertRaises(ValueError):R.validate(bad,self.base)
 def test_generic_portals_do_not_establish_dated_intake_or_fees(self):
  self.assertEqual(len(self.review['portal_projections']),4)
  for p in self.review['portal_projections'].values():self.assertFalse(p['dated_intake_confirmed_by_portal']);self.assertFalse(p['fee_or_award_confirmed_by_portal']);self.assertFalse(p['application_submitted'])
 def test_substituted_portal_course_label_is_rejected(self):
  bad=copy.deepcopy(self.review);bad['portal_projections']['extra/medicine-direct']['course_label']=bad['portal_projections']['extra/data-january-portal']['course_label']
  with self.assertRaises(ValueError):R.validate(bad,self.base)
 def test_january_2027_28_fee_and_old_index_prices_remain_held(self):
  for cid in R.JANUARY:
   row=self.rows[cid];self.assertTrue(all(f['academic_year']=='2027/28' and not f['applies_to_stored_intake'] for f in row['documentary_fee_observations']));self.assertIsNone(row['review_lead'])
  self.assertTrue(all(p['status']=='older_search_index_lead_only_not_current_import_evidence' for p in self.review['indexed_january_fee_leads']))
 def test_four_alternative_months_require_approval_not_rollforward(self):
  for cid in R.ALTERNATIVES:
   r=self.rows[cid];self.assertEqual(r['stored']['start_month'],'January');a=r['alternative_september_option'];self.assertEqual(a['start_month'],'September');self.assertTrue(a['requires_explicit_month_change_approval']);self.assertFalse(a['import_approved'])
  bad=copy.deepcopy(self.review);next(r for r in bad['records'] if r['course_id']=='C_UK015_46')['alternative_september_option']['requires_explicit_month_change_approval']=False
  with self.assertRaises(ValueError):R.validate(bad,self.base)
 def test_alternative_price_duration_or_application_substitution_rejected(self):
  for key,value in [('gross_annual_tuition_gbp','1.00'),('duration','15 months'),('application_url','https://evision.brunel.ac.uk/wrong')]:
   bad=copy.deepcopy(self.review);next(r for r in bad['records'] if r['course_id']=='C_UK015_72')['alternative_september_option'][key]=value
   with self.assertRaises(ValueError):R.validate(bad,self.base)
 def test_pgce_age_range_blended_delivery_and_subject_bursary_are_not_inherited(self):
  r=self.rows['C_UK015_36'];self.assertIn('blended',r['classification']);self.assertIn('Primary2027',r['reason']);self.assertFalse(r['scholarship_deduction_approved'])
 def test_research_fee_observations_do_not_establish_supervision_or_next_intake(self):
  rows=[r for r in self.rows.values() if r['classification']=='research_next_intake_supervision_subject_and_fee_binding_pending'];self.assertEqual(len(rows),10)
  for r in rows:self.assertFalse(r['approved_for_import']);self.assertIn('supervisor',r['reason']);self.assertTrue(all(not f['applies_to_stored_intake'] for f in r['documentary_fee_observations']))
 def test_mphil_general_option_does_not_fix_level_or_duration(self):
  for cid in ['C_BRU015_RES_03','C_BRU015_RES_04']:
   r=self.rows[cid];self.assertEqual(r['stored']['level'],'MRES');self.assertEqual(r['stored']['duration'],'2 Years');self.assertIn('MPhil',r['reason']);self.assertFalse(r['approved_for_import'])
 def test_partner_redirect_503_and_no_catalogue_match_are_not_closures(self):
  self.assertEqual(self.review['source_recheck_record_count'],2)
  for cid in ['C_UK015_79','C_UK015_80']:self.assertTrue(self.rows[cid]['source_recheck_required']);self.assertFalse(self.rows[cid]['eligible_for_current_comparison'])
  self.assertTrue(all(v['status']!=200 for v in self.review['source_issues'].values()))
 def test_review_expiry_january_recommendation_and_owned51_dates(self):
  self.assertTrue(R.dated(self.review,date(2026,11,8))['evidence_recheck_required']);self.assertFalse(R.dated(self.review,date(2026,11,16))['evidence_recheck_required']);self.assertTrue(R.dated(self.review,date(2026,11,17))['evidence_recheck_required'])
  self.assertIn('passed',R.dated(self.review,date(2026,11,14))['january_application_guidance_status']);self.assertEqual(N.load_plan(root)['expires_on'],'2026-11-14');self.assertFalse(R.dated(self.review,date(2026,11,16))['owned51_evidence_dates_extended'])
 def test_partition_drift_or_quote_authority_is_rejected(self):
  for mode in ['duplicate','missing','quote']:
   bad=copy.deepcopy(self.review)
   if mode=='duplicate':bad['records'][-1]=bad['records'][0]
   elif mode=='missing':bad['records'].pop()
   else:bad['records'][0]['eligible_for_current_comparison']=True
   with self.assertRaises(ValueError):R.validate(bad,self.base)
 def test_portal_projection_has_no_hidden_form_tokens(self):
  for k,v in self.review['sources'].items():
   if v['kind']=='portal_projection':
    raw=(root/R.REL/v['file']).read_bytes();self.assertNotIn(b'formVerificationToken',raw);self.assertNotIn(b'FORM_VERIFICATION_TOKEN',raw);self.assertNotIn(b'RUNTIME.DUMMY',raw)
if __name__=='__main__':unittest.main(verbosity=2)
