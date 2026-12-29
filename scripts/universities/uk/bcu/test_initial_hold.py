"""Isolated source-patch tests; never changes the installed application."""
import importlib.util,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];p=ROOT/'app/scraping/uk/bcu/quote_hold.py';spec=importlib.util.spec_from_file_location('bcu_hold',p);Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
BASE='''# Preserve all earlier university code.
def compare_tuition(request):
    # Birkbeck guarded taught65 comparison v1
    # BIMM guarded bulk comparison v1
    for course in courses:
        university_id = str(course.university_id)
        def unavailable(reason):
            return {"reason": reason}
'''+Q.ANCHOR+'\n        return tuitions\n'
class HoldChecks(unittest.TestCase):
 def test_only_insertion_and_idempotence(self):
  out=Q.patch_text(BASE);self.assertEqual(out.replace(Q.BLOCK,'',1),BASE);self.assertEqual(Q.patch_text(out),out)
 def test_crlf_and_bom_preserved(self):
  old='\ufeff'+BASE.replace('\n','\r\n');out=Q.patch_text(old);self.assertEqual(out.replace(Q.BLOCK.replace('\n','\r\n'),'',1),old)
 def test_conflicting_bcu_integration_blocks(self):
  with self.assertRaisesRegex(ValueError,'Existing BCU'):Q.patch_text(BASE+'# UK012 custom integration\n')
 def test_partial_hold_blocks(self):
  with self.assertRaisesRegex(ValueError,'Partial'):Q.patch_text(BASE+'# BCU initial unverified quote hold v1\n')
 def test_wrong_or_missing_anchor_blocks(self):
  with self.assertRaises(ValueError):Q.patch_text(BASE.replace('item.residency == "INTL"','item.residency == "EU"'))
  with self.assertRaises(ValueError):Q.patch_text(BASE+Q.ANCHOR+'\n')
if __name__=='__main__':unittest.main(verbosity=2)
