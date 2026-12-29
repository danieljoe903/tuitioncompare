"""Offline ten-receipt, patch and conditional-funding checks; no database startup."""
import copy,hashlib,json,sys,tempfile,types,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
roots=list(Path(__file__).resolve().parents)+[Path.cwd(),*Path.cwd().parents]
root=next(p for p in roots if (p/'app/scraping/uk/brunel/owned10.py').is_file() and (p/'data/universities/uk/brunel/guarded10/plan.json').is_file())
for name,p in [('app',root/'app'),('app.scraping',root/'app/scraping'),('app.scraping.uk',root/'app/scraping/uk'),('app.scraping.uk.brunel',root/'app/scraping/uk/brunel')]:
 if name not in sys.modules:m=types.ModuleType(name);m.__path__=[str(p)];sys.modules[name]=m
from app.scraping.uk.brunel import owned10 as N,owned41 as O,guarded10_preparation as G,import10_connector as C,scholarship10 as F,import41_connector as C41

def profile(row):
 return dict(course_id=row['course_id'],start_month='September',start_year=2027,academic_year='2027/28',study_year=1,study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],work_placement=row['work_placement'],fee_status='overseas',currency='GBP',other_awards=[],offer_reference='SYNTHETIC',offer_conditions_met=True,offer_valid_on_assessment=True,pathway_entry_or_progression=False,self_funded=True,pg_excellence_academic_requirement_confirmed=True,pg_bursary_academic_requirement_confirmed=True,deposit_received_gbp='5000.00',deposit_received_on='2026-11-06',deposit_receipt_reference='SYNTHETIC',eu_national=True,currently_living_uk_or_eu=True,requires_visa=True,current_beaconhouse_student_in_pakistan=True,direct_year_one_entry=True,brunel_alumni_intended_award_achieved=True,fully_enrolled=False)
def confirmation(row,scheme,amount):
 return dict(course_id=row['course_id'],scheme=scheme,academic_year='2027/28',start_month='September',start_year=2027,study_year=1,currency='GBP',study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],work_placement=row['work_placement'],amount_gbp=amount,verified=True,university_evidence_reference='SYNTHETIC',verified_on='2026-11-08',valid_until='2026-11-14')
def receipt_state(base,plan,prior):
 s=copy.deepcopy(base);courses={c['course_id']:c for c in s['courses']};tuitions={t['id']:t for t in s['tuitions']}
 for module,p in [(O,prior),(N,plan)]:
  ev=module.stamp(p,{k:{'status':'live_projection_matched'} for k in p['sources']})
  for row in p['records']:
   after=module.after_state(p,row,base,ev);courses[row['course_id']].update(after['course']);tuitions[after['tuition']['id']].update(after['tuition']);s['sources'].append(dict(id=len(s['sources'])+1,tuition_id=after['tuition']['id'],**after['source']));s['tuition_update_audits'].append(dict(tuition_id=after['tuition']['id'],course_identifier=row['course_id'],residency='INTL',before=module.before_state(row,base),after=after))
 return s
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.plan=G.load_plan(root);cls.prior=O.load_plan(root);cls.base=O.baseline(root);cls.state=receipt_state(cls.base,cls.plan,cls.prior);cls.today=date(2026,11,8)
 def test_fiftyone_receipts_and_exact_initial_normalization(self):
  self.assertEqual(N.inspect(root,self.state,self.today),'already_imported');old=N.normalize_to41(root,self.state,self.today);self.assertEqual(len(old['sources']),41);self.assertEqual(O.inspect(old,self.prior,self.base,self.today)[0],'already_imported')
  self.assertEqual(len(self.state['tuitions']),212)
 def test_partial_duplicate_foreign_or_altered_new_receipt_blocks(self):
  for mode in ['partial','duplicate','foreign','amount']:
   s=copy.deepcopy(self.state)
   if mode=='partial':s['sources'].pop()
   if mode=='duplicate':s['sources'].append(s['sources'][-1])
   if mode=='foreign':s['sources'][-1]['raw_fees']['importer']='foreign'
   if mode=='amount':s['sources'][-1]['raw_fees']['gross_annual_tuition_gbp']='1.00'
   with self.assertRaises(ValueError):N.inspect(root,s,self.today)
 def test_existing_fortyone_and_other_fiftyfive_money_remain_protected(self):
  for cid in [self.prior['records'][0]['course_id'],next(c['course_id'] for c in self.base['courses'] if c['course_id'] not in N.IDS and c['course_id'] not in G.E.IDS)]:
   s=copy.deepcopy(self.state);next(t for t in s['tuitions'] if t['course_id']==cid and t['residency']=='INTL')['tuition_fee']='1.00'
   with self.assertRaises(ValueError):N.inspect(root,s,self.today)
 def test_placement_flags_audits_and_eu_rows_cannot_drift(self):
  for mode in ['flag','audit','EU']:
   s=copy.deepcopy(self.state);cid='C_UK015_42'
   if mode=='flag':next(c for c in s['courses'] if c['course_id']==cid)['work_placement']=False
   if mode=='audit':s['tuition_update_audits'][-1]['after']['course']['duration']='15 Months'
   if mode=='EU':next(t for t in s['tuitions'] if t['course_id']==cid and t['residency']=='EU')['scholarship']='1.00'
   with self.assertRaises(ValueError):N.inspect(root,s,self.today)
 def test_historical_status_does_not_renew_quotes(self):
  self.assertEqual(N.inspect(root,self.state,date(2026,11,15)),'already_imported');ev=self.state['sources'][-1]['raw_fees']['evidence'];self.assertFalse(N.evidence_valid(self.plan,ev,date(2026,11,15),fresh=True));self.assertFalse(N.evidence_valid(self.plan,ev,date(2026,11,7)))
 def test_scholarship_scope_and_phase_are_exact(self):
  for row in self.plan['records']:
   scheme='pg_excellence' if row['before_course']['level']=='PG' else 'beaconhouse_ug';p=profile(row);amount=next(s['deduction_gbp'] for s in row['conditional_net_previews'] if s['scheme']==scheme);result=F.assess(self.plan,row['course_id'],scheme,p,self.today,confirmation(row,scheme,amount))
   self.assertEqual(result['scholarship_deduction_applied'],row['before_course']['level']=='UG');self.assertIsNone(result['deposit_amount'])
   p['work_placement']=not p['work_placement'];self.assertEqual(F.assess(self.plan,row['course_id'],scheme,p,self.today)['status'],'applicant_scope_unconfirmed')
   p=profile(row);p['study_year']=2;self.assertEqual(F.assess(self.plan,row['course_id'],scheme,p,self.today)['status'],'applicant_scope_unconfirmed')
 def test_eu_conflicts_stacking_and_unverified_answers_do_not_deduct(self):
  for cid in ['C_UK015_84','C_UK015_85']:
   row=next(r for r in self.plan['records'] if r['course_id']==cid);self.assertEqual(F.assess(self.plan,cid,'eu_ug',profile(row),self.today)['status'],'published_net_arithmetic_conflict_hold')
  row=self.plan['records'][0];p=profile(row);p['other_awards']=['other'];self.assertFalse(F.assess(self.plan,row['course_id'],'beaconhouse_ug',p,self.today)['scholarship_deduction_applied'])
 def test_view_preserves_prior_hook_and_round_trips_crlf_bom(self):
  raw=('def compare_tuition(request):\n    for course in []:\n'+C41.BLOCK+__import__('app.scraping.uk.brunel.connector',fromlist=['BLOCK']).BLOCK+'        pass\n').encode()
  for before in [raw,b'\xef\xbb\xbf'+raw.replace(b'\n',b'\r\n')]:
   after=C.patch_view(before);self.assertEqual(C.patch_view(after),after);self.assertEqual(C41.patch_view(after),after);self.assertEqual(after.replace(C.BLOCK.replace('\n','\r\n' if b'\r\n' in before else '\n').encode(),b'',1),before)
 def test_exact_file_pins_repeat_crlf_and_body_tamper(self):
  for rel,spec in C.PATCHES.items():
   current=(root/rel).read_bytes();s=C.normalized(current)
   if hashlib.sha256(s.encode()).hexdigest()==spec['after_sha']:
    for before,after in reversed(spec['replacements']):s=s.replace(after,before,1)
   raw=s.encode();self.assertEqual(hashlib.sha256(raw).hexdigest(),spec['before_sha']);after=C.patch_file(raw,rel);self.assertEqual(C.patch_file(after,rel),after)
   crlf=b'\xef\xbb\xbf'+raw.replace(b'\n',b'\r\n');self.assertIn(b'\r\n',C.patch_file(crlf,rel))
   with self.assertRaises(ValueError):C.patch_file(raw+b'\n# altered\n',rel)
 def test_hook_install_rolls_back_on_replace_failure(self):
  with tempfile.TemporaryDirectory() as tmp:
   target=Path(tmp);p=target/'app/views.py';p.parent.mkdir();p.write_text('def compare_tuition(request):\n    for course in []:\n'+C41.BLOCK+'        pass\n');original={}
   for rel,spec in C.PATCHES.items():
    s=C.normalized((root/rel).read_bytes())
    if hashlib.sha256(s.encode()).hexdigest()==spec['after_sha']:
     for a,b in reversed(spec['replacements']):s=s.replace(b,a,1)
    q=target/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(s)
   original={str(p):p.read_bytes() for p,_,_ in C.changes(target)}
   count=[0]
   def replace(a,b):
    count[0]+=1
    if count[0]==2:raise OSError('fixture failure')
    Path(a).replace(b)
   with self.assertRaises(OSError):C.install(target,target/'backups',True,replace)
   self.assertTrue(all(Path(p).read_bytes()==v for p,v in original.items()))
if __name__=='__main__':unittest.main(verbosity=2)
