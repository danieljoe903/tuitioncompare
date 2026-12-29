"""Isolated register merge/rollback checks. No Django or database access."""
import copy,importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[4]
p=ROOT/'app/scraping/uk/birkbeck/handoff.py';spec=importlib.util.spec_from_file_location('birkbeck_handoff_register',p);H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
def fixtures():
 previous={'owner':'university_scraping_progress_v1','custom_metadata':{'preserve':['exact',1]},'universities':{uid:{'report':{'note':'Previous '+uid,'custom':[1,{'v':uid}]}} for uid in H.PRIOR}}
 previous['universities']['IE001']={'untouched':True}
 text='# Existing combined register\n\n| Country | Total | Reviewed | Pending | Notes |\n|---|---:|---:|---:|---|\n| UK | 150 | 10 | 140 | Existing review notes |\n\nThe 140 UK universities are a pending queue.\n\n'
 for uid in H.PRIOR:text+='<!-- university-audit:'+uid+':final:start -->\n## '+uid+' previous narrative\nKeep all terms and counts.\n<!-- university-audit:'+uid+':final:end -->\n\n'
 text+='Manual unrelated notes stay exactly here.\n'
 summary={k:v for k,v in [('total_course_records',108),('active_courses',106),('inactive_courses',2),('verified_international_fees',74),('eligible_for_current_comparison',72),('verified_needs_individual_confirmation_or_recheck',2),('outstanding_active_fee_reviews',32),('retired_duplicate_courses',2)]}
 report=dict(generated_at='2026-11-02T16:00:00+01:00',audit_path='fixture-audit.json',audit_timestamp=1,summary=summary,validation={'total_real_comparison_api_calls':292},pending_groups={'identity':21,'research':6,'January':4,'suspended':1},outstanding_cases=[],retired_duplicates=[],retirement={'original_recovery_receipt':'fixture-original-receipt.json'},next_university_id=None,next_university_name='')
 return previous,text,report
class RegisterChecks(unittest.TestCase):
 def test_preserves_all_other_json(self):
  old,md,r=fixtures();out=H.merge_json(old,r)
  self.assertEqual(out['custom_metadata'],old['custom_metadata'])
  for uid,e in old['universities'].items():self.assertEqual(out['universities'][uid],e)
  self.assertNotIn('UK011',old['universities'])
 def test_preserves_prior_narrative_and_repeat(self):
  old,md,r=fixtures();out=H.merge_register(md,old,r)
  self.assertIn('| UK | 150 | 11 | 139 |',out);self.assertIn('The 139 UK universities are a pending queue.',out)
  for uid in H.PRIOR:
   a='<!-- university-audit:'+uid+':final:start -->';b='<!-- university-audit:'+uid+':final:end -->';self.assertEqual(md[md.index(a):md.index(b)+len(b)],out[out.index(a):out.index(b)+len(b)])
  self.assertIn('Manual unrelated notes stay exactly here.\n',out)
  again=H.merge_register(out,H.merge_json(old,r),r);self.assertEqual(out,again);self.assertEqual(again.count(H.START),1)
 def test_crlf_preserved(self):
  old,md,r=fixtures();md=md.replace('\n','\r\n');out=H.merge_register(md,old,r);self.assertNotIn('\n',out.replace('\r\n',''))
 def test_marker_and_count_corruption_blocked(self):
  old,md,r=fixtures()
  for bad in [md+H.START,md.replace('| 10 | 140 |','| 9 | 141 |'),md+'\n| UK | 150 | 10 | 140 | extra |\n']:
   with self.assertRaises(ValueError):H.merge_register(bad,old,r)
 def test_missing_previous_entry_blocks(self):
  old,md,r=fixtures();old['universities'].pop('UK010')
  with self.assertRaises(ValueError):H.merge_register(md,old,r)
  with self.assertRaises(ValueError):H.merge_json(old,r)
 def run_write(self,base,inject=False,drift=False,preexisting=False):
  md=base/'register.md';jp=base/'register.json';folder=base/'birkbeck-handoff-test';folder.mkdir();md.write_bytes(b'old markdown');jp.write_bytes(b'{"old":1}')
  if drift:md.write_bytes(b'concurrent edit')
  if preexisting:md.with_name(md.name+'.birkbeck.tmp').write_bytes(b'leave this existing file')
  replace=H.os.replace;failed=[]
  def fail(src,dst):
   if inject and Path(dst)==jp and not failed:failed.append(True);raise OSError('Injected second-file replacement failure')
   return replace(src,dst)
  with patch.object(H.os,'replace',side_effect=fail):H.write_registers(md,jp,b'old markdown',b'{"old":1}',b'new markdown',b'{"new":2}',folder)
  return md,jp,folder
 def test_success_and_backups(self):
  with tempfile.TemporaryDirectory() as d:
   md,jp,f=self.run_write(Path(d));self.assertEqual(md.read_bytes(),b'new markdown');self.assertEqual(jp.read_bytes(),b'{"new":2}');self.assertEqual((f/'previous-progress-register.md').read_bytes(),b'old markdown');self.assertEqual(json.loads((f/'register-update.json').read_text())['state'],'applied')
 def test_second_file_failure_rolls_back(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d)
   with self.assertRaisesRegex(OSError,'Injected'):self.run_write(base,inject=True)
   self.assertEqual((base/'register.md').read_bytes(),b'old markdown');self.assertEqual((base/'register.json').read_bytes(),b'{"old":1}');self.assertEqual(json.loads((base/'birkbeck-handoff-test/register-update.json').read_text())['state'],'rolled_back');H.require_no_pending_update(base)
 def test_concurrent_change_not_overwritten(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d)
   with self.assertRaisesRegex(ValueError,'changed during audit'):self.run_write(base,drift=True)
   self.assertEqual((base/'register.md').read_bytes(),b'concurrent edit');self.assertEqual((base/'register.json').read_bytes(),b'{"old":1}')
 def test_preexisting_temporary_file_not_deleted(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d)
   with self.assertRaisesRegex(ValueError,'temporary'):self.run_write(base,preexisting=True)
   self.assertEqual((base/'register.md.birkbeck.tmp').read_bytes(),b'leave this existing file');self.assertEqual((base/'register.md').read_bytes(),b'old markdown')
 def test_pending_journal_blocks(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);f=base/'birkbeck-handoff-interrupted';f.mkdir();(f/'register-update.json').write_text('{"state":"prepared"}',encoding='utf-8')
   with self.assertRaisesRegex(ValueError,'needs review'):H.require_no_pending_update(base)
if __name__=='__main__':unittest.main(verbosity=2)
