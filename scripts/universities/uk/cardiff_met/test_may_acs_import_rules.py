"""Offline import contract/patch regressions; no Django setup or database writes."""
import ast
import copy
import importlib.util
from pathlib import Path
import sys
import types
import unittest
ROOT=Path(__file__).resolve().parents[4]
pkg=types.ModuleType('may_import_tests');pkg.__path__=[];sys.modules[pkg.__name__]=pkg
for name in ('may_acs_import_rules','may_acs_patch'):
    spec=importlib.util.spec_from_file_location(pkg.__name__+'.'+name,ROOT/'app/scraping/uk/cardiff_met'/f'{name}.py')
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
h=sys.modules[pkg.__name__+'.may_acs_import_rules'];p=sys.modules[pkg.__name__+'.may_acs_patch']
class Query(dict):
    def getlist(self,key):
        v=dict.get(self,key,[]);return v if isinstance(v,list) else [v]
    def get(self,key,default=None):
        v=super().get(key,default);return v[-1] if isinstance(v,list) and v else v

class Checks(unittest.TestCase):
    def test_exact_may_course_fee_and_unverified_reset_for_both_scopes(self):
        for residency in ('INTL','EU'):
            before={'id':1,'course_id':h.CID,'residency':residency,'tuition_fee':'17500','scholarship':'1500','tuition_deposit':'3000','currency':'GBP','scholarship_source_id':None}
            saved=copy.deepcopy(before);after=h.after_fee(before)
            self.assertEqual(after['tuition_fee'],'17600.00');self.assertEqual(after['scholarship'],'0.00')
            self.assertIsNone(after['tuition_deposit']);self.assertEqual(before,saved)
    def test_exact_scope_and_eu_never_automatically_awards(self):
        for residency in ('INTL','EU'):
            self.assertIsNone(h.scope_error(Query(residency=residency,comparison_basis='programme_total',academic_year='2026/27',intake_year='2027',intake_month='May',duration_months='12')))
        self.assertIsNone(h.scope_error(Query(applicant_country='France')))
    def test_year_duration_price_period_and_duplicate_query_drift_block(self):
        for q in ({'intake_year':'2026'},{'intake_month':'September'},{'academic_year':'2027/28'},
            {'duration_months':'18'},{'comparison_basis':'annual'},{'study_mode':'part_time'},
            {'study_year':'2'},{'residency':['INTL','EU']},{'campus':'Cyncoed'},
            {'intake_start':'2027-05-17'},{'applicant_country':['France','Nigeria']}):
            self.assertIsNotNone(h.scope_error(Query(q)),q)
    def test_arbitrary_award_or_deposit_filters_are_rejected(self):
        for k in ('scholarship','scholarship_amount','discount','eu_scholarship_confirmed','applicant_award_confirmed','tuition_fee','net_tuition','deposit_amount','tuition_deposit'):
            self.assertIsNotNone(h.scope_error(Query({k:'1'})),k)
    def test_view_patch_is_scoped_idempotent_and_reversible(self):
        source='def compare_tuition():\n    for course in courses:\n'+p.ANCHOR+'        pass\n'
        for ending in ('\n','\r\n'):
            raw=source.replace('\n',ending).encode();new=p.patch_views(raw)
            self.assertEqual(p.patch_views(new),new)
            self.assertEqual(p.text(new).replace(p.BLOCK,'',1),p.text(raw))
            self.assertIn('course.pk == "C_UK018_93"',p.text(new))
    def test_unknown_or_outside_loop_view_anchor_never_changes(self):
        for s in ('def compare_tuition():\n    pass\n',p.ANCHOR+'pass\n'):
            with self.assertRaises(ValueError):p.patch_views(s.encode())
    def test_audit_extension_retains_complete_prior47_chain(self):
        raw=('def _build_prior40_audit(root, now):\n    return {}\n\n'+p.PRIOR_BLOCK).encode()
        new=p.patch_audit(raw)
        self.assertEqual(p.patch_audit(new),new)
        self.assertEqual(p.text(new)[:-len(p.AUDIT_BLOCK)],p.text(raw))
        self.assertEqual(p.text(new).count(p.PRIOR_BLOCK),1)
    def test_changed_existing_audit_wrapper_is_not_overwritten(self):
        raw=p.PRIOR_BLOCK.replace('guarded7_eu_import','unknown_import').encode()
        with self.assertRaises(ValueError):p.patch_audit(raw)
    def test_repeated_identical_scope_values_remain_valid(self):
        self.assertIsNone(h.scope_error(Query(residency=['INTL','intl'],intake_year=['2027','2027'])))

if __name__=='__main__':unittest.main(verbosity=2)
