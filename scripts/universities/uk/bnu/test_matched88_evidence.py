"""Check the dated intake evidence, applicant categories and source-failure guards."""
import copy
import importlib.util
from datetime import timedelta
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
PATH = ROOT / "app/scraping/uk/bnu/matched88.py"
SPEC = importlib.util.spec_from_file_location("bnu_matched88_checks", PATH)
E = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(E)


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = E.load(ROOT)
        cls.good = {key: {"status": "live_projection_matched"} for key in cls.plan["sources"]}

    def source(self, key):
        source = self.plan["sources"][key]
        raw = (ROOT / E.REL / source["file"]).read_bytes()
        return source, raw

    def test_exact_inventory_and_read_only_result(self):
        report = E.assess(self.plan, self.good, E.DATE)
        self.assertEqual(report["assessed"], 88)
        self.assertEqual(len({row["course_id"] for row in report["records"]}), 88)
        self.assertEqual(sum(report["classification_counts"].values()), 88)
        self.assertEqual(sorted(report["classification_counts"].values()), [5, 83])
        for key in ("actionable_import_proposals", "fee_proposals", "scholarship_deductions_inferred",
                    "applicant_deposit_quotes_inferred", "proposed_intake_changes", "database_changes", "api_changes"):
            self.assertEqual(report[key], 0)
        self.assertTrue(all(row["does_not_require_visa"] == "exact_applicant_and_application_route_confirmation_required"
                            for row in report["records"]))

    def test_country_categories_keep_their_own_dates(self):
        report = E.assess(self.plan, self.good, E.DATE)
        self.assertEqual(report["january2027_application_deadlines_by_category"], {
            "general_international_guidance": "2026-10-23",
            "based_in_pakistan_or_bangladesh": "2026-10-02",
        })
        guide = self.plan["sources"]["international_application_guide"]["projection"]
        april = {key: value["April 2027"]["Application Deadline"]
                 for key, value in guide["intake_dates"].items()}
        self.assertEqual(april, {"general_international_guidance": "2027-02-22",
                                "based_in_pakistan_or_bangladesh": "2027-02-01"})
        self.assertTrue(report["applicant_category_confirmation_required"])

    def test_standard_and_placement_january_are_separate(self):
        report = E.assess(self.plan, self.good, E.DATE)
        rows = {row["course_id"]: row for row in report["records"]}
        january = {"month": "January", "year": 2027}
        self.assertIn(january, rows["C_UK016_95"]["advertised_options"])
        for cid in ("C_UK016_163", "C_UK016_164", "C_UK016_165", "C_UK016_169"):
            self.assertNotIn(january, rows[cid]["advertised_options"])

    def test_source_projection_all_matches(self):
        for key, source in self.plan["sources"].items():
            with self.subTest(source=key):
                source, raw = self.source(key)
                parsed = E.projection(raw, source["url"], source["kind"])
                self.assertEqual(E.digest(parsed), source["projection_sha256"])

    def test_changed_year_mode_and_policy_cannot_fallback(self):
        row = next(r for r in self.plan["records"] if r["course_id"] == "C_UK016_97")
        source, body = self.source(row["course_source"])
        for old, new in ((b"September 2027", b"September 2028"),
                         (b"Full Time", b"Part Time"),
                         (b"Computer Science (Conversion)", b"Different Award")):
            changed = body.replace(old, new)
            self.assertNotEqual(changed, body)
            result = E.check_source(source, E.DATE, use_reviewed=True,
                fetch=lambda url: dict(status=200, final_url=url, body=changed))
            self.assertEqual(result["status"], "blocked")
        source, body = self.source("international_application_guide")
        changed = body.replace(b"23 October 2026", b"23 October 2027")
        self.assertNotEqual(changed, body)
        self.assertEqual(E.check_source(source, E.DATE, use_reviewed=True,
            fetch=lambda url: dict(status=200, final_url=url, body=changed))["status"], "blocked")

    def test_fallback_access_only_and_preserves_date(self):
        source, _ = self.source("international_application_guide")
        for code in (None, 403, 429):
            response = lambda url: dict(status=code, final_url=url, body=b"")
            self.assertEqual(E.check_source(source, E.DATE, fetch=response)["status"], "blocked")
            result = E.check_source(source, E.DATE, use_reviewed=True, fetch=response)
            self.assertEqual(result["status"], "reviewed_capture_after_access_failure")
            self.assertEqual(result["checked_on"], source["checked_on"])
            self.assertEqual(E.check_source(source, E.EXPIRY + timedelta(days=1), use_reviewed=True,
                                            fetch=response)["status"], "blocked")
        for code in (301, 302, 404, 500, 503):
            self.assertEqual(E.check_source(source, E.DATE, use_reviewed=True,
                fetch=lambda url: dict(status=code, final_url=url, body=b""))["status"], "blocked")

    def test_shared_source_failure_and_policy_failure(self):
        row = next(r for r in self.plan["records"] if r["course_id"] == "C_UK016_97")
        changed = copy.deepcopy(self.good)
        changed[row["course_source"]] = {"status": "blocked"}
        result = E.assess(self.plan, changed, E.DATE)
        affected = {r["course_id"] for r in result["records"] if r["evidence_status"] == "source_recheck_required"}
        self.assertEqual(affected, {"C_UK016_18", "C_UK016_193", "C_UK016_97"})
        changed = copy.deepcopy(self.good)
        changed["international_application_guide"] = {"status": "blocked"}
        result = E.assess(self.plan, changed, E.DATE)
        self.assertEqual(result["exact_route_records_with_matched_evidence"], 0)
        result = E.assess(self.plan, self.good, E.EXPIRY + timedelta(days=1))
        self.assertEqual(result["exact_route_records_with_matched_evidence"], 0)

    def test_capture_tamper_is_detected(self):
        import shutil
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            shutil.copytree(ROOT / E.REL, target / E.REL)
            source = next(iter(self.plan["sources"].values()))
            file = target / E.REL / source["file"]
            file.write_bytes(file.read_bytes() + b"changed")
            with self.assertRaisesRegex(ValueError, "source changed"):
                E.load(target)


if __name__ == "__main__":
    unittest.main()
