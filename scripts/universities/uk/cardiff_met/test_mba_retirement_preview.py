"""Offline regression checks; no Django setup, database or network required."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location("mba_preview_helpers", ROOT / "app/scraping/uk/cardiff_met/mba_retirement_preview.py")
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
BASELINE = json.loads((ROOT / helpers.BASELINE_PATH).read_text(encoding="utf-8-sig"))


class Checks(unittest.TestCase):
    def setUp(self):
        self.pair = copy.deepcopy(BASELINE["pair"])
        self.extended = {"text_and_typed_json_hits": [], "generic_reference_hits": [], "omissions": []}
        self.sessions = {"active_session_reference_check_passed": True}
        self.datasets = {"matches": copy.deepcopy(BASELINE["csv_reference_matches"])}
        self.project = {"omitted_paths": [], "exact_course_id_hits": [], "possible_importers_or_dataset_readers": []}
        self.importers = [{"matched": True}]

    def blockers(self):
        return helpers.blockers_for(self.pair, self.extended, self.sessions, self.datasets, self.project, self.importers, BASELINE)

    def test_exact_reviewed_pair_is_eligible_for_preview(self):
        self.assertEqual(self.blockers(), [])

    def test_money_scholarship_deposit_currency_and_row_removal_block(self):
        for field, value in (("tuition_fee", "9999"), ("scholarship", "9999"), ("tuition_deposit", "9999"), ("currency", "EUR")):
            with self.subTest(field=field):
                self.pair = copy.deepcopy(BASELINE["pair"])
                self.pair["tuition_rows"][0][field] = value
                self.assertIn("tuition_rows_changed_since_review", self.blockers())
        self.pair["tuition_rows"].pop()
        self.assertIn("tuition_rows_changed_since_review", self.blockers())

    def test_course_identity_intake_subject_duration_and_active_drift_block(self):
        for field, value in (("title", "Alternative MBA"), ("start_year", 2028), ("subject_id", 999), ("duration", "2 Years"), ("is_active", False)):
            with self.subTest(field=field):
                self.pair = copy.deepcopy(BASELINE["pair"])
                self.pair["course_rows"][0][field] = value
                self.assertIn("course_rows_changed_since_review", self.blockers())

    def test_new_financial_provenance_and_foreign_keys_block(self):
        self.pair["tuition_source_rows"] = [{"id": 1}]
        self.pair["database_reference_review"]["links"].append({"model": "saved.Selection", "rows": 1})
        self.assertIn("new_tuition_source_or_audit_requires_review", self.blockers())
        self.assertIn("foreign_key_references_changed", self.blockers())

    def test_session_decode_gaps_generic_refs_and_unmapped_tables_block(self):
        self.sessions["active_session_reference_check_passed"] = False
        self.extended["generic_reference_hits"] = [{"rows": 1}]
        self.pair["database_reference_review"]["unmapped_tables"] = ["unreviewed_table"]
        self.assertIn("active_session_references_or_decode_gaps", self.blockers())
        self.assertIn("additional_database_references_require_review", self.blockers())
        self.assertIn("unmapped_database_tables", self.blockers())

    def test_missing_extra_or_moved_csv_reference_blocks(self):
        self.datasets["matches"].pop()
        self.assertIn("csv_references_changed_since_review", self.blockers())
        self.datasets["matches"] = copy.deepcopy(BASELINE["csv_reference_matches"])
        self.datasets["matches"].append({"path": "data/tuition_mres.csv", "course_ids": [helpers.RETIRE]})
        self.assertIn("csv_references_changed_since_review", self.blockers())

    def test_project_reference_new_reader_and_scan_omission_block(self):
        self.project["exact_course_id_hits"] = [{"path": "new_saved_selection.json"}]
        self.project["possible_importers_or_dataset_readers"] = [{"path": "new_importer.py"}]
        self.project["omitted_paths"] = [{"path": "unreadable.py"}]
        self.assertIn("additional_project_references_require_review", self.blockers())
        self.assertIn("new_importer_or_dataset_reader_requires_review", self.blockers())
        self.assertIn("project_reference_scan_incomplete", self.blockers())

    def test_changed_importer_or_reference_helper_blocks(self):
        self.importers[0]["matched"] = False
        self.assertIn("reviewed_importer_or_reference_helper_changed", self.blockers())

    def test_bom_crlf_and_comments_do_not_change_python_ast(self):
        self.assertEqual(helpers.ast_hash("x = 1\n"), helpers.ast_hash("# comment\r\nx=1\r\n"))
        self.assertNotEqual(helpers.ast_hash("x = 1\n"), helpers.ast_hash("x = 2\n"))

    def test_snapshot_detects_file_change_and_symlinks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data").mkdir()
            path = root / "data/courses.csv"
            path.write_text("course_id,title\n" + helpers.RETIRE + ",MBA\n")
            first = helpers.csv_snapshot(root, lambda raw: raw.decode("utf-8-sig"))
            path.write_text(path.read_text().replace("MBA", "Changed"))
            self.assertNotEqual(first, helpers.csv_snapshot(root, lambda raw: raw.decode("utf-8-sig")))
            try:
                (root / "data/link.csv").symlink_to(path)
            except (OSError, NotImplementedError):
                return
            with self.assertRaises(ValueError):
                helpers.csv_snapshot(root, lambda raw: raw.decode("utf-8-sig"))

    def test_malformed_quotes_report_file_line_and_block_partial_matches(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data").mkdir()
            (root / "data/courses.csv").write_text(
                'course_id,title\n' + helpers.RETIRE + ',MBA\nOTHER,"bad "quote"\n'
            )
            result = helpers.csv_snapshot(root, lambda raw: raw.decode("utf-8-sig"))
            self.assertFalse(result["reference_scan_complete"])
            error, = result["parse_errors"]
            self.assertEqual(error["path"], "data/courses.csv")
            self.assertEqual(error["physical_line"], 3)
            self.assertEqual(error["attempted_csv_record"], 3)
            self.datasets = result
            self.assertIn("csv_parse_errors_require_review", self.blockers())

    def test_multiline_errors_collect_every_failed_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data").mkdir()
            (root / "static/data").mkdir(parents=True)
            for name in ("data/courses.csv", "static/data/courses.csv"):
                (root / name).write_text('course_id,title\nOTHER,"first\nsecond"oops\n')
            result = helpers.csv_snapshot(root, lambda raw: raw.decode("utf-8-sig"))
            self.assertEqual(len(result["parse_errors"]), 2)
            self.assertTrue(all(x["physical_line"] == 3 and x["attempted_csv_record"] == 2
                                for x in result["parse_errors"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
