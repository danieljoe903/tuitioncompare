"""Offline scope, evidence-age and financial-authority regressions."""
import copy
import importlib.util
from pathlib import Path
from datetime import date
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location("remaining168_helpers", ROOT / "app/scraping/uk/cardiff_met/remaining168_review.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


class Checks(unittest.TestCase):
    def setUp(self):
        self.review = helper.load_review(ROOT)
        self.current = {r["course_id"]: {"course_id": r["course_id"], "is_active": True, **r["stored_snapshot"]} for r in self.review["records"]}
        self.owned = {f"fixture_owned_{i}" for i in range(40)}

    def test_exact168_excludes_retirement_and_preserves_all_reasons(self):
        result = helper.reconcile(self.review, self.current, self.owned, date(2026, 12, 7))
        self.assertEqual(result["assessed"], 168)
        self.assertNotIn("C_UK018_100", self.current)
        self.assertEqual(set(result["documentary_september_fee_candidate_ids"]), helper.EXPECTED_CANDIDATES)
        self.assertTrue(all(r["prior_finding"] and r["prior_review_category"] for r in result["records"]))

    def test_missing_duplicate_owned_or_inactive_scope_rejected(self):
        removed = self.current.pop(next(iter(self.current)))
        with self.assertRaises(ValueError): helper.reconcile(self.review, self.current, self.owned, date(2026, 12, 7))
        self.current[removed["course_id"]] = removed
        with self.assertRaises(ValueError): helper.reconcile(self.review, self.current, {removed["course_id"], *list(self.owned)[:39]}, date(2026, 12, 7))
        removed["is_active"] = False
        with self.assertRaises(ValueError): helper.reconcile(self.review, self.current, self.owned, date(2026, 12, 7))

    def test_drift_suppresses_that_preparation_candidate(self):
        self.current["C_UK018_11"]["start_year"] = 2028
        result = helper.reconcile(self.review, self.current, self.owned, date(2026, 12, 7))
        self.assertNotIn("C_UK018_11", result["documentary_september_fee_candidate_ids"])
        self.assertIn("C_UK018_11", result["stored_course_drift_ids"])

    def test_may_drift_suppresses_route_lead(self):
        self.current["C_UK018_193"]["duration"] = "2 Years"
        result = helper.reconcile(self.review, self.current, self.owned, date(2026, 12, 7))
        self.assertNotIn("C_UK018_193", result["may_preparation_lead_ids"])

    def test_expiry_does_not_renew_sources_or_make_proposals(self):
        result = helper.reconcile(self.review, self.current, self.owned, date(2026, 12, 15))
        self.assertTrue(result["evidence_recheck_required"])
        self.assertEqual(result["documentary_september_fee_candidate_ids"], [])
        self.assertEqual(result["may_preparation_lead_ids"], [])
        self.assertEqual(result["actionable_import_proposals"], 0)

    def test_no_awards_deposits_or_route_substitutions_inferred(self):
        self.assertTrue(all(r["confirmed_applicant_scholarship_gbp"] is None and r["confirmed_applicant_deposit_gbp"] is None for r in self.review["records"]))
        options = [r["documentary_option"] for r in self.review["records"] if r["documentary_option"]]
        self.assertTrue(all(o["quote_authority_granted"] is False for o in options))
        self.assertFalse(self.review["policies"]["funding"]["general_non_eu_2027/28_deductions_confirmed"])

    def test_mba_may_price_and_campus_correction_are_exact(self):
        rows = {r["course_id"]: r for r in self.review["records"]}
        self.assertEqual(rows["C_UK018_193"]["documentary_option"]["documentary_fee_band_gbp"], "19500.00")
        self.assertEqual(rows["C_UK018_17"]["documentary_option"]["campus"], "Cyncoed Campus")
        self.assertTrue(rows["C_UK018_17"]["documentary_option"]["course_correction_requires_approval"])
        for cid in ("C_UK018_191", "C_UK018_196"):
            self.assertEqual(rows[cid]["review_classification"], "september2027_alternative_requires_month_approval")

    def test_tampered_financial_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / helper.MANIFEST
            path.parent.mkdir(parents=True)
            raw = (ROOT / helper.MANIFEST).read_bytes()
            path.write_bytes(raw.replace(b'"16000.00"', b'"15000.00"', 1))
            with self.assertRaises(ValueError): helper.load_review(folder)


if __name__ == "__main__":
    unittest.main(verbosity=2)
