"""Standalone source/identity and exact-ID reference checks; no DB or network."""
import sys,types,tempfile,shutil,unittest,copy
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[4];pkg=types.ModuleType('bcu_duplicate_evidence');pkg.__path__=[str(ROOT/'app/scraping/uk/bcu')];sys.modules['bcu_duplicate_evidence']=pkg
from bcu_duplicate_evidence import duplicate_pairs as P
R=P.load(ROOT);D=ROOT/P.REL
class EvidenceChecks(unittest.TestCase):
    def test_exact_three_pairs_six_course_ids(self):
        self.assertEqual(len(R['pairs']),3);self.assertEqual({c for p in R['pairs'] for c in p['course_ids']},P.IDS)
        self.assertTrue(all(len(p['baseline_courses'])==2 and len(p['source_keys'])==2 for p in R['pairs']))
    def test_same_award_subject_is_not_same_stored_classification(self):
        for pair in R['pairs']:
            self.assertEqual({c['level'] for c in pair['baseline_courses']},{'PG','MRES'})
            for k in pair['source_keys']:
                s=R['sources'][k];self.assertEqual(s['observation']['facts']['Award'],'MRes');self.assertIn(pair['subject'],s['observation']['heading'])
    def test_legacy_financial_values_conflict_and_are_not_verified(self):
        for p in R['pairs']:
            self.assertEqual(len(p['baseline_tuitions']),4)
            self.assertEqual({float(t['tuition_fee']) for t in p['baseline_tuitions'] if t['residency']=='EU'},{6400,18970})
            self.assertEqual({float(t['scholarship']) for t in p['baseline_tuitions'] if t['residency']=='INTL'},{0,3000})
    def test_international_panel_unavailability_is_not_fee_evidence(self):
        for s in R['sources'].values():
            self.assertTrue(s['observation']['international_restriction_explicit']);self.assertEqual(s['observation']['international_options'],[])
    def test_exact_id_matching_prevents_prefix_false_hits(self):
        cid='C_UK012_151';self.assertEqual(P.id_hits({'course_id':cid}),{cid})
        for text in [cid+'0',cid+'_extra','prefix'+cid]:self.assertFalse(P.id_hits(text))
    def test_indirect_typed_tuition_source_and_history_ids(self):
        t={'C_UK012_151':dict(tuition=[6727],source=[987],audit=[654])}
        for v in [{'tuition_id':6727},{'tuition_source_id':'987'},{'nested':[{'tuition_update_audit_id':654}]}]:self.assertEqual(P.typed_hits(v,t),{'C_UK012_151'})
        self.assertFalse(P.typed_hits({'id':6727,'amount':987,'tuition_id':True},t))
    def test_tamper_missing_sources_and_expiry(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/P.REL;shutil.copytree(D,folder);s=next(iter(R['sources'].values()))
            for name in ['review.json',s['file'],s['text_file']]:
                f=folder/name;old=f.read_bytes();f.write_bytes(old+b' ')
                with self.assertRaises(ValueError):P.load(tmp)
                f.write_bytes(old)
            (folder/s['file']).unlink()
            with self.assertRaises(FileNotFoundError):P.load(tmp)
        self.assertFalse(P.dated(R,date(2026,11,3))['evidence_recheck_required']);self.assertTrue(P.dated(R,date(2026,11,18))['evidence_recheck_required'])
    def test_no_automatic_canonical_choice_or_retirement(self):
        self.assertFalse(R['canonical_selection_approved']);self.assertEqual(R['retirements'],0);self.assertFalse(R['database_changes'])
        for p in R['pairs']:self.assertIsNone(p['canonical_id']);self.assertIsNone(p['retire_id']);self.assertFalse(p['retirement_authorized'])
if __name__=='__main__':unittest.main(verbosity=2)
