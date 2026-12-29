"""Check the one-course preview against pinned evidence and source failure cases."""
from datetime import date
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from app.scraping.uk.brunel import medicine_preparation as medicine, remaining55


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = medicine.load_plan(ROOT)
        cls.today = date(2026, 11, 9)
        cls.bodies = {}
        for key, source in cls.plan["sources"].items():
            if key == medicine.PORTAL_SOURCE:
                label = remaining55.PORTAL_LABELS[key]
                cls.bodies[key] = f'<h2 class="sv-panel-title">{label}</h2>'.encode()
            else:
                cls.bodies[key] = (ROOT / remaining55.REL / source["file"]).read_bytes()

    def checks(self, key_override=None, *, use_reviewed=True, today=None):
        def fetch(url):
            key = next(key for key, source in self.plan["sources"].items() if source["url"] == url)
            response = SimpleNamespace(url=url, status_code=200, content=self.bodies[key])
            if key_override and key == key_override[0]:
                for attr, value in key_override[1].items():
                    setattr(response, attr, value)
            return response

        return medicine.revalidate(ROOT, self.plan, today or self.today, use_reviewed, fetch)

    def test_exact_medicine_fee_and_offer_scope(self):
        result = medicine.report(self.plan, self.checks(), self.today)
        self.assertEqual(result["status"], "guarded_preparation_complete_import_pending")
        self.assertEqual(result["route"]["course_id"], "C_UK015_76")
        self.assertEqual(result["route"]["study_year"], 1)
        self.assertEqual(result["proposed"]["tuition"]["tuition_fee"], "49395.00")
        self.assertIsNone(result["proposed"]["tuition"]["tuition_deposit"])
        self.assertIsNone(result["funding_review"]["confirmed_applicant_award_gbp"])
        self.assertEqual(result["deposit_policy"]["published_mbbs_amount_gbp"], "10000.00")
        self.assertEqual(result["admissions"]["international"]["published_deadline"], "2027-06-30")
        self.assertEqual(result["admissions"]["home"]["published_deadline"], "2026-10-15")
        self.assertEqual(result["actionable_import_proposals"], 0)
        self.assertFalse(result["import_authorized"])

    def test_changed_fee_or_direct_link_blocks_preparation(self):
        original = self.bodies[medicine.COURSE_SOURCE]
        for old, new in [(b"49395", b"49999"), (b"MEDICINEMBBSFTD", b"OTHERCOURSEFTD")]:
            changed = original.replace(old, new)
            self.assertNotEqual(changed, original)
            checks = self.checks((medicine.COURSE_SOURCE, {"content": changed}))
            self.assertEqual(checks[medicine.COURSE_SOURCE]["status"], "blocked")

    def test_wrong_portal_heading_and_redirect_are_blocked(self):
        for override in [{"content": b'<h2 class="sv-panel-title">Biomedicine</h2>'},
                         {"url": "https://evision.brunel.ac.uk/other"}]:
            checks = self.checks((medicine.PORTAL_SOURCE, override))
            self.assertEqual(checks[medicine.PORTAL_SOURCE]["status"], "blocked")

    def test_reviewed_access_fallback_and_expiry(self):
        key = medicine.PORTAL_SOURCE
        self.assertEqual(self.checks((key, {"status_code": 403}))[key]["status"], "reviewed_capture_after_http_403")
        self.assertEqual(self.checks((key, {"status_code": 403}), use_reviewed=False)[key]["status"], "blocked")
        for status in [301, 404, 500, 503]:
            self.assertEqual(self.checks((key, {"status_code": status}))[key]["status"], "blocked")
        checks = self.checks(today=date(2026, 11, 17))
        self.assertTrue(all(check["status"] == "blocked" for check in checks.values()))

    def test_deposit_policy_drift_is_a_separate_blocker(self):
        key = "policies/deposits"
        changed = self.bodies[key].replace(b"10,000", b"11,000")
        self.assertNotEqual(changed, self.bodies[key])
        result = medicine.report(self.plan, self.checks((key, {"content": changed})), self.today)
        self.assertEqual(result["deposit_source_blockers"], [key])
        self.assertEqual(result["supported_fee_preparation_count"], 1)
        self.assertTrue(result["evidence_recheck_required"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
