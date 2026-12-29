"""Standalone proposal, input and connector checks. No Django setup or writes."""
import copy,importlib,json,sys,tempfile,types,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
pkg=types.ModuleType('bcu_retirement_evidence_only');pkg.__path__=[str(ROOT/'app/scraping/uk/bcu')];sys.modules[pkg.__name__]=pkg
P=importlib.import_module(pkg.__name__+'.retirement_plan');D=importlib.import_module(pkg.__name__+'.duplicate_pairs');C=importlib.import_module(pkg.__name__+'.retirement_connector')
class Checks(unittest.TestCase):
 def test_exact_six_ids_five_changes_and_twelve_tuitions(self):
  p,_=P.load(ROOT);self.assertEqual(len(p['records']),3);self.assertEqual(len(set(p['preserved_tuition_ids'])),12)
  original={c['course_id']:c for c in P.original(ROOT)};target={c['course_id']:c for c in P.target(ROOT)}
  self.assertEqual(sum(original[k]!=target[k] for k in original),5)
  for cid in original:
   changes={k for k in original[cid] if original[cid][k]!=target[cid][k]}
   self.assertEqual(changes,{'is_active'} if cid in p['proposed_retire_ids'] else {'subject_id'} if cid in p['proposed_subject_clears'] else set())
 def test_pinned_identity_and_no_fee_approval(self):
  r=D.load(ROOT);self.assertFalse(r['canonical_selection_approved']);self.assertEqual(r['retirements'],0)
  self.assertEqual(len(r['sources']),6)
 def test_all_reviewed_csv_inputs(self):self.assertEqual(len(P.csv_guards(ROOT)),5)
 def test_all_importer_and_diagnostic_guards(self):self.assertEqual(len(P.import_guards(ROOT)),6)
 def test_proposal_tamper_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   dst=Path(tmp)/P.REL;dst.mkdir(parents=True)
   for name in P.PINS:(dst/name).write_bytes((ROOT/P.REL/name).read_bytes())
   path=dst/'proposal.json';path.write_bytes(path.read_bytes()+b' ')
   with self.assertRaises(ValueError):P.load(tmp)
 def test_connector_exact_patch_repeat_and_CRLF(self):
  p=ROOT/'app/management/commands/import_bcu_january4.py';raw=p.read_bytes();installed=C.patch(raw);self.assertEqual(C.patch(installed),installed)
  lf=raw.replace(b'\r\n',b'\n');bare=lf.replace(C.BLOCK.encode(),b'');patched=C.patch(bare)
  self.assertEqual(patched.replace(C.BLOCK.encode(),b'',1),bare)
  crlf=bare.replace(b'\n',b'\r\n');self.assertEqual(C.patch(crlf).replace(C.BLOCK.encode().replace(b'\n',b'\r\n'),b'',1),crlf)
  with self.assertRaises(ValueError):C.patch(installed.replace(b'normalize_retirement(normalized,current,baseline)',b'normalize_retirement({},current,baseline)'))
 def test_receipt_scope_semantics_preserve_every_other_field(self):
  before=P.original(ROOT);after=copy.deepcopy(before);after[0]['updated_at']='new local write timestamp';self.assertEqual(P.semantic(before),P.semantic(after))
  after[0]['duration']='2 Years';self.assertNotEqual(P.semantic(before),P.semantic(after))
if __name__=='__main__':unittest.main(verbosity=2)
