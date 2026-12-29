"""Offline source/scope checks. No Django setup, database access or API requests."""
import hashlib,json,re,unittest
from copy import deepcopy
from pathlib import Path
from taught65_source_parser import parse,section
from taught65_fee_scope import select_fee

BASE=Path(__file__).resolve().parents[4]
DATA=BASE/'data/universities/uk/birkbeck/taught65-fees-funding'
report=json.loads((DATA/'fee65-review.json').read_text(encoding='utf-8'))
candidates=json.loads((DATA/'candidates65.json').read_text(encoding='utf-8'))
evidence=json.loads((DATA/'course_evidence.json').read_text(encoding='utf-8'))
policies=json.loads((DATA/'policy_evidence.json').read_text(encoding='utf-8'))
by_id={x['course_id']:x for x in candidates}
def source_for(row):return evidence[row['course_url'].split('/courses/')[1].replace('/','--')]

class EvidenceChecks(unittest.TestCase):
 def test_all_65_against_captured_html(self):
  self.assertEqual(len(report['records']),65)
  for record in report['records']:
   with self.subTest(record=record['course_id']):
    row=by_id[record['course_id']];src=source_for(row)
    html=(DATA/src['html_file']).read_text(encoding='utf-8')
    raw=section(html,'fees');starts=list(re.finditer(r'<h3\b[^>]*>.*?</h3>',raw,re.I|re.S))
    blocks=[]
    for i,m in enumerate(starts):
     text=raw[m.start():starts[i+1].start() if i+1<len(starts) else len(raw)]
     blocks.append({'heading':parse(m.group()).text(),'text':parse(text).text()})
    recomputed=select_fee(row,{**src,'fee_blocks':blocks})
    self.assertEqual(recomputed,record['fee'])
    self.assertIn(row['candidate_routes'][0]['label'],[x['label'] for x in parse(html).links])
    self.assertEqual(record['fee']['academic_year'],'2027/28')
    self.assertIsNone(record['fee']['course_total'])
    self.assertIsNone(record['scholarship_deduction'])
    self.assertIsNone(record['deposit_quote'])
 def test_all_available_source_hashes(self):
  for name,src in {**evidence,**policies}.items():
   if not src.get('error'):
    with self.subTest(source=name):self.assertEqual(hashlib.sha256((DATA/src['html_file']).read_bytes()).hexdigest(),src['sha256'])
 def test_wrong_intake_cannot_reuse_fee(self):
  row=deepcopy(by_id['C_UK011_22']);row['candidate_routes'][0]['start_year']=2028
  self.assertIsNone(select_fee(row,source_for(row))['amount'])
 def test_september_month_is_required(self):
  row=deepcopy(by_id['C_UK011_12']);self.assertEqual(select_fee(row,source_for(row))['start_month'],'September')
  row['candidate_routes'][0]['start_month']='October';self.assertIsNone(select_fee(row,source_for(row))['amount'])
 def test_home_or_part_time_fees_cannot_substitute(self):
  row=by_id['C_UK011_22'];src=deepcopy(source_for(row))
  for b in src['fee_blocks']:b['text']=re.sub(r'Full-time international students:[^\n]*','',b['text'])
  self.assertIsNone(select_fee(row,src)['amount'])
 def test_educational_neuroscience_awards_are_separate(self):
  row=by_id['C_UK011_40'];self.assertEqual(select_fee(row,source_for(row))['amount'],'21780.00')
  wrong=deepcopy(row);wrong['stored_title']='MSc Educational Neuroscience'
  self.assertEqual(select_fee(wrong,source_for(wrong))['amount'],'23220.00')
 def test_online_fee_cannot_supply_campus_scope(self):
  row=by_id['C_UK011_22'];src=deepcopy(source_for(row))
  for b in src['fee_blocks']:b['heading']=b['heading'].replace('on campus','online')
  self.assertIsNone(select_fee(row,src)['amount'])
 def test_year_mismatch_and_duplicate_block_fail_closed(self):
  row=by_id['C_UK011_22'];src=deepcopy(source_for(row))
  for b in src['fee_blocks']:b['text']=b['text'].replace('2027-28','2026-27')
  self.assertIsNone(select_fee(row,src)['amount'])
  src=deepcopy(source_for(row));src['fee_blocks'].append(deepcopy(src['fee_blocks'][0]))
  self.assertIsNone(select_fee(row,src)['amount'])
 def test_foundation_year_one_is_explicit(self):
  for id in ['C_UK011_19','C_UK011_20','C_UK011_21']:
   row=by_id[id];fee=select_fee(row,source_for(row))
   self.assertTrue(fee['foundation_year']);self.assertIn('Full-time international students, Year 1:',fee['source_fee_block'])
 def test_funding_and_deposit_do_not_create_quotes(self):
  funding=json.loads((DATA/'funding-review.json').read_text(encoding='utf-8'))
  self.assertTrue(all(not s['active_deduction_rule'] for s in funding['schemes']))
  self.assertTrue(funding['deposit_policy']['credited_toward_tuition'])
  self.assertFalse(funding['deposit_policy']['additional_charge'])
  self.assertIsNone(funding['deposit_policy']['applicant_quote'])
  self.assertFalse(funding['compare_tuition_questions_added'])

if __name__=='__main__':unittest.main(verbosity=2)
