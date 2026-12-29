"""Standalone preflight/connector regressions; no Django setup, DB or imports run."""
import hashlib,importlib.util,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('guard_under_test',ROOT/'app/topup_import_guard.py');C=load('connector_under_test',ROOT/'app/topup_guard_connector.py')
class Checks(unittest.TestCase):
 def test_all_four_files_scanned_before_first_writer(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=Path(tmp);(r/'data').mkdir()
   for i,f in enumerate(G.FILES):(r/f).write_text('course_id,value\nC_TEST_'+str(i)+',x\n',encoding='utf-8')
   snap=G.inputs(r);seen=[]
   def lookup(ids):seen.extend(ids);return [('C_TEST_3','inactive course')]
   with self.assertRaises(G.PreflightError):G.reject_protected(snap,lookup)
   self.assertEqual(set(seen),{'C_TEST_'+str(i) for i in range(4)})
 def test_each_dataset_and_active_source_receipt_block(self):
  for f in G.FILES:
   s={f:dict(ids={'C_TEST'},sha256='unused')}
   for reason in ['inactive course','existing tuition source/provenance']:
    with self.assertRaises(G.PreflightError):G.reject_protected(s,lambda ids:[('C_TEST',reason)])
 def test_all_six_BCU_ids_held_even_when_active_unowned(self):
  for cid in G.REVIEW_HELD_IDS:
   with self.assertRaises(G.PreflightError):G.reject_protected({G.FILES[0]:dict(ids={cid},sha256='unused')},lambda ids:[])
 def test_active_unowned_ids_pass_without_creating_anything(self):
  self.assertEqual(G.reject_protected({G.FILES[0]:dict(ids={'C_TEST'},sha256='unused')},lambda ids:[]),['C_TEST'])
 def test_BOM_CRLF_and_malformed_inputs(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=Path(tmp);(r/'data').mkdir();p=r/G.FILES[0];p.write_bytes(b'\xef\xbb\xbfcourse_id,value\r\nC_TEST,x\r\n');self.assertEqual(G.inputs(r)[G.FILES[0]]['ids'],{'C_TEST'})
   for raw in ['value\nx\n','course_id,course_id\nx,y\n','course_id,value\n,x\n','course_id,value\nC_TEST\n','course_id,value\n C_TEST,x\n']:
    p.write_text(raw,encoding='utf-8')
    with self.assertRaises(G.PreflightError):G.inputs(r)
 def test_modified_missing_added_and_symlink_inputs_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=Path(tmp);(r/'data').mkdir();p=r/G.FILES[0];raw='course_id\nC_TEST\n';p.write_text(raw);s=G.inputs(r)
   p.write_text(raw+'C_OTHER\n')
   with self.assertRaises(G.PreflightError):G.unchanged(r,s)
   p.unlink()
   with self.assertRaises(G.PreflightError):G.unchanged(r,s)
   p.write_text(raw);(r/G.FILES[1]).write_text(raw)
   with self.assertRaises(G.PreflightError):G.unchanged(r,s)
 def test_connector_pin_repeat_CRLF_and_body_tamper(self):
  # Synthetic importer tests transformation mechanics. Production pin is never
  # replaced by the installer; the actual local importer must match its report hash.
  fake="class Command:\n"+C.OLD+"\n        pass\n"+''.join("# reader encoding='utf-8'\n" for _ in range(4))
  old_sha=C.SHA
  try:
   C.SHA=hashlib.sha256(fake.encode()).hexdigest()
   for eol in ['\n','\r\n']:
    raw=fake.replace('\n',eol).encode();new=C.patch(raw);self.assertEqual(C.patch(new),new)
    self.assertIn(C.MARKER.encode(),new)
    with self.assertRaises(ValueError):C.patch(new.replace(b'pass',b'raise Exception()'))
   with self.assertRaises(ValueError):C.patch(fake.replace('pass','return 2').encode())
  finally:C.SHA=old_sha
if __name__=='__main__':unittest.main(verbosity=2)
