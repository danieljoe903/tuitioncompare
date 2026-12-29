"""Offline financial and source guards. Synthetic profiles are not applicant awards."""
import copy,json,sys,unittest,tempfile,types
from pathlib import Path
from datetime import date
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
# Load only the pure scraping modules; do not execute application/Django startup.
for package in ['app','app.scraping','app.scraping.uk','app.scraping.uk.brunel']:
    if package not in sys.modules:
        namespace=types.ModuleType(package);namespace.__path__=[str(ROOT.joinpath(*package.split('.')))];sys.modules[package]=namespace
from app.scraping.uk.brunel import september41 as E,scholarship41 as F
TODAY=date(2026,11,7)
def profile(row):
    return dict(course_id=row['course_id'],start_month='September',start_year=2027,academic_year='2027/28',study_year=1,study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],work_placement=False,fee_status='overseas',currency='GBP',other_awards=[],offer_reference='SYNTHETIC-OFFER',offer_conditions_met=True,offer_valid_on_assessment=True,pathway_entry_or_progression=False,self_funded=True,pg_excellence_academic_requirement_confirmed=True,pg_bursary_academic_requirement_confirmed=True,deposit_received_gbp='5000.00',deposit_received_on='2026-11-06',deposit_receipt_reference='SYNTHETIC-RECEIPT',eu_national=True,currently_living_uk_or_eu=True,requires_visa=True,current_beaconhouse_student_in_pakistan=True,direct_year_one_entry=True,brunel_alumni_intended_award_achieved=True,fully_enrolled=False)
def confirmation(row,scheme,amount,checked='2026-11-07',expiry='2026-11-14'):
    return dict(course_id=row['course_id'],scheme=scheme,academic_year='2027/28',start_month='September',start_year=2027,study_year=1,currency='GBP',study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],amount_gbp=amount,verified=True,university_evidence_reference='SYNTHETIC-UNIVERSITY-AWARD',verified_on=checked,valid_until=expiry)
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.plan=E.load_plan(ROOT);cls.pg=next(r for r in cls.plan['records'] if r['before_course']['level']=='PG')
    def test_exact41_and_original65_partition(self):
        self.assertEqual(self.plan['level_counts'],{'UG':23,'PG':18});self.assertEqual(len(E.IDS),41)
        old=json.loads((ROOT/'data/universities/uk/brunel/review106/review.json').read_text(encoding='utf-8'))
        self.assertEqual(E.IDS,{r['course_id'] for r in old['records'] if r['documentary_next_intake_candidate']});self.assertEqual(106-len(E.IDS),65)
        self.assertTrue(all(not r['import_authorized'] and not r['scholarship_quote_approved'] for r in self.plan['records']))
    def test_all41_gross_sources_and_conditional_nets(self):
        for row in self.plan['records']:
            key=row['source_key'];source=self.plan['sources'][key];raw=(ROOT/E.REL/source['file']).read_bytes()
            self.assertEqual(E.projection(raw,'course')['structured'],E.clean(row['pinned_facts']))
            schemes=['pg_excellence','pg_bursary','graduate_standalone'] if row['before_course']['level']=='PG' else ['beaconhouse_ug','eu_ug']
            for scheme in schemes:
                result=F.assess(self.plan,row['course_id'],scheme,profile(row),TODAY)
                self.assertFalse(result['is_applicant_quote']);self.assertFalse(result['scholarship_deduction_applied'])
                if scheme=='eu_ug' and row['gross_annual_tuition_gbp']=='22445.00':self.assertEqual(result['status'],'published_net_arithmetic_conflict_hold')
                else:
                    self.assertEqual(result['status'],'conditional_net_projection')
                    sample=next(s for s in row['conditional_net_previews'] if s['scheme']==scheme)
                    self.assertEqual(result['conditional_net_tuition_gbp'],sample['conditional_net_annual_tuition_gbp'])
    def test_missing_facts_never_create_zero_award_or_deduction(self):
        r=F.assess(self.plan,self.pg['course_id'],'pg_excellence',{},TODAY)
        self.assertIsNone(r['scholarship_amount_gbp']);self.assertEqual(r['net_tuition_gbp'],self.pg['gross_annual_tuition_gbp']);self.assertIsNone(r['deposit_amount'])
    def test_wrong_intake_mode_year_period_fee_category_rejected(self):
        for key,val in [('course_id','C_UK015_73'),('start_month','January'),('start_year',2028),('academic_year','2026/27'),('study_year',2),('study_year',True),('delivery','online'),('study_mode','part_time'),('duration','15 Months'),('fee_status','home'),('work_placement',True),('currency','EUR')]:
            p=profile(self.pg);p[key]=val;self.assertEqual(F.assess(self.plan,self.pg['course_id'],'pg_excellence',p,TODAY)['status'],'applicant_scope_unconfirmed')
    def test_degree_funding_offer_and_deposit_receipt_required(self):
        for key,val in [('self_funded',False),('pg_excellence_academic_requirement_confirmed',None),('offer_conditions_met',None),('offer_valid_on_assessment',False),('offer_reference',''),('pathway_entry_or_progression',True),('deposit_received_gbp','4999.99'),('deposit_receipt_reference',''),('deposit_received_on','2026-11-08')]:
            p=profile(self.pg);p[key]=val;r=F.assess(self.plan,self.pg['course_id'],'pg_excellence',p,TODAY);self.assertFalse(r['scholarship_deduction_applied']);self.assertNotIn('conditional_scholarship_amount_gbp',r)
    def test_no_stacking_legacy_or_unknown_scheme(self):
        p=profile(self.pg);p['other_awards']=['graduate_standalone'];self.assertEqual(F.assess(self.plan,self.pg['course_id'],'pg_excellence',p,TODAY)['status'],'stacking_not_authorised')
        for scheme in ['legacy109','GREAT','family',['pg_bursary','pg_excellence']]:
            with self.assertRaises(ValueError):F.assess(self.plan,self.pg['course_id'],scheme,p,TODAY)
    def test_eu_nationality_residence_visa_and_source_conflict(self):
        rows=[r for r in self.plan['records'] if r['before_course']['level']=='UG'];self.assertEqual(sum(r['gross_annual_tuition_gbp']=='22445.00' for r in rows),7)
        low=next(r for r in rows if r['gross_annual_tuition_gbp']=='17920.00')
        for key in ['eu_national','currently_living_uk_or_eu','requires_visa']:
            p=profile(low);p[key]=False;self.assertEqual(F.assess(self.plan,low['course_id'],'eu_ug',p,TODAY)['status'],'eligibility_unconfirmed')
        self.assertEqual(F.assess(self.plan,low['course_id'],'eu_ug',profile(low),TODAY)['conditional_net_tuition_gbp'],'12920.00')
    def test_beaconhouse_is_specific_not_general_UG(self):
        row=next(r for r in self.plan['records'] if r['before_course']['level']=='UG')
        for key in ['current_beaconhouse_student_in_pakistan','direct_year_one_entry']:
            p=profile(row);p[key]=False;self.assertEqual(F.assess(self.plan,row['course_id'],'beaconhouse_ug',p,TODAY)['status'],'eligibility_unconfirmed')
        self.assertEqual(F.assess(self.plan,row['course_id'],'pg_excellence',profile(row),TODAY)['status'],'scheme_not_for_course_level')
    def test_confirmed_award_binds_amount_scope_and_date(self):
        row=next(r for r in self.plan['records'] if r['before_course']['level']=='UG' and r['gross_annual_tuition_gbp']=='17920.00');p=profile(row);c=confirmation(row,'beaconhouse_ug','3584.00')
        result=F.assess(self.plan,row['course_id'],'beaconhouse_ug',p,TODAY,c);self.assertTrue(result['scholarship_deduction_applied']);self.assertEqual(result['net_tuition_gbp'],'14336.00');self.assertFalse(result['is_applicant_quote'])
        for key,value in [('amount_gbp','6000.00'),('course_id',self.pg['course_id']),('academic_year','2026/27'),('university_evidence_reference',''),('verified',False),('verified_on','2026-11-08'),('valid_until','2026-11-06')]:
            bad={**c,key:value};self.assertFalse(F.assess(self.plan,row['course_id'],'beaconhouse_ug',p,TODAY,bad)['scholarship_deduction_applied'])
    def test_pg_enrolment_and_deadline_day_not_guessed(self):
        row=self.pg;p=profile(row);c=confirmation(row,'pg_excellence','6000.00');p['fully_enrolled']=True
        self.assertFalse(F.assess(self.plan,row['course_id'],'pg_excellence',p,TODAY,c)['scholarship_deduction_applied'])
        # Synthetic future review dates ONLY to exercise final-enrolment/day boundaries.
        future=copy.deepcopy(self.plan);future.update(assessment_date='2027-08-30',expires_on='2027-09-07');check=date(2027,9,2)
        p['deposit_received_on']='2027-08-31';c=confirmation(row,'pg_excellence','6000.00','2027-09-01','2027-09-07')
        self.assertTrue(F.assess(future,row['course_id'],'pg_excellence',p,check,c)['scholarship_deduction_applied'])
        p['deposit_received_on']='2027-09-01';self.assertEqual(F.assess(future,row['course_id'],'pg_excellence',p,check,c)['status'],'deadline_day_time_confirmation_required')
        p['deadline_day_timeliness_confirmation_reference']='SYNTHETIC-TIMELY-CONFIRMATION';self.assertTrue(F.assess(future,row['course_id'],'pg_excellence',p,check,c)['scholarship_deduction_applied'])
        p['deposit_received_on']='2027-09-02';self.assertEqual(F.assess(future,row['course_id'],'pg_excellence',p,check,c)['status'],'scheme_advisory_date_missed')
    def test_expired_future_plan_or_bad_money(self):
        for day in [date(2026,11,6),date(2026,11,15)]:self.assertEqual(F.assess(self.plan,self.pg['course_id'],'pg_excellence',profile(self.pg),day)['status'],'evidence_recheck_required')
        for value in ['NaN','Infinity','5000.001',True,'-1']:
            with self.assertRaises(ValueError):F.money(value)
    def test_changed_price_intake_mode_policy_or_redirect_cannot_fallback(self):
        row=self.pg;key=row['source_key'];src=self.plan['sources'][key];body=(ROOT/E.REL/src['file']).read_bytes()
        good=SimpleNamespace(status_code=200,url=src['url'],content=body)
        self.assertEqual(E.check_response(self.plan,key,good,ROOT,TODAY,True)['status'],'live_projection_matched')
        for before,after in [(b'25535',b'25536'),(b'2027/28',b'2026/27'),(b'September',b'January'),(b'full-time',b'part-time')]:
            bad=SimpleNamespace(status_code=200,url=src['url'],content=body.replace(before,after));self.assertEqual(E.check_response(self.plan,key,bad,ROOT,TODAY,True)['status'],'blocked')
        bad=SimpleNamespace(status_code=200,url=src['url']+'/redirect',content=body);self.assertEqual(E.check_response(self.plan,key,bad,ROOT,TODAY,True)['status'],'blocked')
        key='policies/pg-bursary-2027';src=self.plan['sources'][key];body=(ROOT/E.REL/src['file']).read_bytes();bad=SimpleNamespace(status_code=200,url=src['url'],content=body.replace(b'4,000',b'4,001'));self.assertEqual(E.check_response(self.plan,key,bad,ROOT,TODAY,True)['status'],'blocked')
    def test_narrow_fallback_and_expiry(self):
        key=self.pg['source_key'];url=self.plan['sources'][key]['url']
        for status in [301,302,404,500]:self.assertEqual(E.check_response(self.plan,key,SimpleNamespace(status_code=status,url=url),ROOT,TODAY,True)['status'],'blocked')
        for status in [403,429]:
            response=SimpleNamespace(status_code=status,url=url);self.assertEqual(E.check_response(self.plan,key,response,ROOT,TODAY,False)['status'],'blocked');self.assertIn('reviewed_capture',E.check_response(self.plan,key,response,ROOT,TODAY,True)['status'])
        self.assertEqual(E.check_response(self.plan,key,None,ROOT,TODAY,True,error=ValueError('parser'))['status'],'blocked')
        self.assertIn('reviewed_capture',E.check_response(self.plan,key,None,ROOT,TODAY,True,error=TimeoutError())['status'])
        self.assertEqual(E.check_response(self.plan,key,None,ROOT,date(2026,11,15),True,error=TimeoutError())['status'],'blocked')
    def test_plan_tamper_and_report_scope(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/E.REL;p.mkdir(parents=True);(p/'plan.json').write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'plan changed'):E.load_plan(folder)
        checks={k:dict(status='live_projection_matched') for k in self.plan['sources']};r=E.report(self.plan,checks,TODAY);self.assertEqual(r['supported_fee_preparation_count'],41);self.assertEqual(r['eu_ug_arithmetic_conflict_count'],7);self.assertFalse(r['database_changes'])
        checks[self.pg['source_key']]['status']='blocked';r=E.report(self.plan,checks,TODAY);self.assertEqual(r['supported_fee_preparation_count'],40)
        checks[self.pg['source_key']]['status']='live_projection_matched';checks['policies/pg-bursary-2027']['status']='blocked';r=E.report(self.plan,checks,TODAY)
        self.assertEqual(r['supported_fee_preparation_count'],41);self.assertEqual(r['status'],'preparation_requires_source_recheck');self.assertIn('policies/pg-bursary-2027',r['funding_source_blockers'])
        sample=next(x for x in r['records'] if x['course_id']==self.pg['course_id']);self.assertIsNone(next(s for s in sample['conditional_net_previews'] if s['scheme']=='pg_bursary')['conditional_net_annual_tuition_gbp'])
if __name__=='__main__':unittest.main()
