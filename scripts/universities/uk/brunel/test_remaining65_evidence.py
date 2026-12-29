"""Offline evidence and receipt-drift checks; no Django initialization or database writes."""
import copy,hashlib,json,sys,types,unittest
from datetime import date
from pathlib import Path
roots=list(Path(__file__).resolve().parents)+[Path.cwd(),*Path.cwd().parents]
root=next(p for p in roots if (p/'app/scraping/uk/brunel/remaining65.py').is_file() and (p/'data/universities/uk/brunel/review106/database-export.json').is_file())
# Keep the evidence checks independent of project startup and database configuration.
for name,path in [('app',root/'app'),('app.scraping',root/'app/scraping'),('app.scraping.uk',root/'app/scraping/uk'),('app.scraping.uk.brunel',root/'app/scraping/uk/brunel')]:
    if name not in sys.modules:
        module=types.ModuleType(name);module.__path__=[str(path)];sys.modules[name]=module
from app.scraping.uk.brunel import remaining65 as R,owned41 as O,september41 as E
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review=R.load(root);cls.base=O.baseline(root);cls.plan=O.load_plan(root);cls.rows={r['course_id']:r for r in cls.review['records']}
    def test_all65_exact_partition_original_reasons_and_no_activation(self):
        self.assertEqual(len(self.rows),65);self.assertTrue(set(self.rows).isdisjoint(E.IDS));self.assertEqual(len(self.rows)+len(E.IDS),106)
        self.assertTrue(all(r['original_reason'] and r['reason'] and not r['approved_for_import'] and not r['eligible_for_current_comparison'] for r in self.rows.values()))
    def test_nine_false_placement_flags_and_one_standard_option(self):
        for cid in R.PLACEMENT_IDS:
            row=self.rows[cid];self.assertFalse(row['stored']['work_placement']);self.assertTrue(row['candidate_option']['work_placement']);self.assertEqual(row['candidate_option']['mode'],'full-time thick-sandwich')
        row=self.rows['C_UK015_63'];self.assertEqual(row['candidate_option']['duration'],'1 year');self.assertIn('AUMOEN22FTD',row['candidate_option']['application_link'])
    def test_substituted_candidate_intake_duration_or_application_rejected(self):
        for key,value in [('start_month','January'),('duration','16 months'),('application_link','https://evision.brunel.ac.uk/wrong')]:
            bad=copy.deepcopy(self.review);row=next(r for r in bad['records'] if r['course_id']=='C_UK015_63');row['candidate_option'][key]=value
            with self.assertRaises(ValueError):R.validate(bad,self.base,E.IDS)
    def test_january_current_fee_year_cannot_supply_2026_27(self):
        for cid in ['C_UK015_73','C_UK015_74','C_UK015_99']:
            row=self.rows[cid];self.assertFalse(row['preparation_candidate']);self.assertTrue(all(f['academic_year']=='2027/28' and not f['applies_to_stored_intake'] for f in row['documentary_fee_observations']));self.assertIn('15-month',row['reason'])
    def test_medicine_and_pgce_separate_international_windows(self):
        self.assertIn('30 June 2027',self.rows['C_UK015_76']['reason']);self.assertIn('15 October 2026',self.rows['C_UK015_76']['reason']);self.assertIn('2 July 2027',self.rows['C_UK015_36']['reason'])
    def test_mapping_research_foundation_and_distance_do_not_inherit_quotes(self):
        for row in self.rows.values():
            self.assertFalse(row['scholarship_deduction_approved']);self.assertIsNone(row['applicant_deposit_quote']);self.assertFalse(row['retirement_authorized'])
            self.assertTrue(all(not f['applicant_quote_approved'] for f in row['documentary_fee_observations']))
    def test_missing_duplicate_or_owned_row_rejected(self):
        for action in ['missing','duplicate','owned']:
            bad=copy.deepcopy(self.review)
            if action=='missing':bad['records'].pop()
            elif action=='duplicate':bad['records'][-1]=bad['records'][0]
            else:bad['records'][0]['course_id']=next(iter(E.IDS))
            with self.assertRaises(ValueError):R.validate(bad,self.base,E.IDS)
    def test_wrong_observed_amount_or_year_rejected(self):
        for key,value in [('amount_gbp','1.00'),('academic_year','2026/27'),('applicant_quote_approved',True)]:
            bad=copy.deepcopy(self.review);row=next(r for r in bad['records'] if r['course_id']=='C_UK015_63');row['documentary_fee_observations'][0][key]=value
            with self.assertRaises(ValueError):R.validate(bad,self.base,E.IDS)
    def test_date_cutoff_and_receipt_dates_not_renewed(self):
        self.assertTrue(R.dated(self.review,date(2026,11,7))['evidence_recheck_required']);self.assertFalse(R.dated(self.review,date(2026,11,15))['evidence_recheck_required']);self.assertTrue(R.dated(self.review,date(2026,11,16))['evidence_recheck_required'])
        self.assertIn('passed',R.dated(self.review,date(2026,11,14))['january_application_guidance_status']);self.assertEqual(self.plan['expires_on'],'2026-11-14')
    def test_all65_http_captures_have_integrity_and_no_failed_route_adoption(self):
        self.assertEqual(len(self.review['sources']),65)
        for v in self.review['sources'].values():self.assertEqual(v['status'],200);self.assertEqual(hashlib.sha256((root/R.REL/v['file']).read_bytes()).hexdigest(),v['sha256'])
        self.assertFalse(any(r.get('alternative_source_key') in self.review['failed_exploratory_requests'] for r in self.rows.values()))
    def test_owned41_synthetic_receipts_reject_pending_money_or_funding_drift(self):
        state=copy.deepcopy(self.base);courses={c['course_id']:c for c in state['courses']};tuitions={t['id']:t for t in state['tuitions']};checks={k:{'status':'live_projection_matched'} for k in self.plan['sources']};evidence=O.stamp(self.plan,checks)
        for i,row in enumerate(self.plan['records']):
            after=O.after_state(self.plan,row,self.base,evidence);courses[row['course_id']].update(after['course']);tuitions[after['tuition']['id']].update(after['tuition']);state['sources'].append(dict(id=i+1,tuition_id=after['tuition']['id'],**after['source']));state['tuition_update_audits'].append(dict(tuition_id=after['tuition']['id'],course_identifier=row['course_id'],residency='INTL',before=O.before_state(row,self.base),after=after))
        self.assertEqual(O.inspect(state,self.plan,self.base,date(2026,11,8))[0],'already_imported')
        bad=copy.deepcopy(state);pending=next(t for t in bad['tuitions'] if t['course_id'] in self.rows);pending['tuition_fee']='1.00'
        with self.assertRaises(ValueError):O.inspect(bad,self.plan,self.base,date(2026,11,8))
        bad=copy.deepcopy(state);bad['scholarships'][0]['amount']='99999'
        with self.assertRaises(ValueError):O.inspect(bad,self.plan,self.base,date(2026,11,8))
if __name__=='__main__':unittest.main(verbosity=2)
