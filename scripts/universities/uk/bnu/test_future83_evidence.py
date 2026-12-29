"""Read-only evidence tests. No Django database, live requests or source-date renewal."""
from pathlib import Path
from datetime import date, timedelta
import copy
import importlib.util
import sys
import unittest

root = next(p for p in [Path.cwd(), *Path(__file__).resolve().parents] if (p/'app/scraping/uk/bnu/matched88.py').is_file())
sys.path.insert(0, str(root))
from app.scraping.uk.bnu import matched88 as E, future83 as F


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = E.load(root)
        cls.checks = {k:dict(status='live_projection_matched') for k in cls.plan['sources']}

    def review(self, checks=None, today=E.DATE):
        preview = E.assess(self.plan, checks or self.checks, today)
        preview.update(database_scope_matches_export=True, prior_brunel_fee_receipts_passed=56)
        return F.assess(self.plan, preview, today)

    def test_exact83_partition_options_and_no_authority(self):
        r = self.review()
        self.assertEqual(r['assessed'],83)
        self.assertEqual(r['advertised_intake_record_counts'],{'April 2027':26,'January 2027':27,'September 2027':83})
        self.assertEqual(r['route_counts'],{'standard':52,'foundation':15,'topup':8,'placement':8})
        self.assertEqual(r['other_records_preserved'],122)
        self.assertEqual(r['prior_brunel_fee_receipts_passed'],56)
        for row in r['records']:
            self.assertEqual(row['stored_course']['start_year'],2026)
            for opt in row['advertised_intake_alternatives']:
                for key in ('application_open_confirmed','registration_open_confirmed','intake_change_approved','fee_proposals','scholarship_deductions','deposit_quotes'):
                    self.assertFalse(opt[key])
        self.assertFalse(r['database_changes'])
        self.assertFalse(r['combined_register_changed'])

    def test_exact_applicant_dates_and_september_not_closed(self):
        opts={o['month']:o for o in next(r for r in self.review()['records'] if r['course_id']=='C_UK016_18')['advertised_intake_alternatives']}
        a=opts['April']['application_dates_by_category']
        self.assertEqual(a['general_international_guidance']['published_dates']['Application Deadline'],'2027-02-22')
        self.assertEqual(a['based_in_pakistan_or_bangladesh']['published_dates']['Application Deadline'],'2027-02-01')
        for cat in opts['January']['application_dates_by_category'].values():self.assertEqual(cat['date_status'],'application_deadline_passed')
        for cat in opts['September']['application_dates_by_category'].values():
            self.assertIsNone(cat['published_dates'])
            self.assertEqual(cat['date_status'],'exact_intake_international_dates_unpublished_in_reviewed_guide')
        self.assertIn('no_default_category',opts['April']['unknown_applicant_category'])

    def test_placement_exclusions_and_distinct_binding(self):
        rows={r['course_id']:r for r in self.review()['records']}
        for cid in ('C_UK016_163','C_UK016_164','C_UK016_165','C_UK016_169'):
            self.assertNotIn('January',[o['month'] for o in rows[cid]['advertised_intake_alternatives']])
        for row in rows.values():
            if row['route']=='placement':
                self.assertEqual(row['classification'],'placement_option_binding_confirmation_required')
                self.assertTrue(row['outstanding_reasons'])
                for o in row['advertised_intake_alternatives']:self.assertEqual(o['route_status'],'placement_specific_option_confirmation_required')

    def test_foundation_campus_distance_and_duplicate_holds(self):
        rows={r['course_id']:r for r in self.review()['records']}
        foundations=[r for r in rows.values() if r['route']=='foundation']
        self.assertEqual(len(foundations),15)
        self.assertTrue(all(r['foundation_evidence_url'] for r in foundations))
        self.assertTrue(any('campus' in b for b in rows['C_UK016_21']['outstanding_reasons']))
        self.assertEqual(rows['C_UK016_104']['classification'],'distance_international_application_confirmation_required')
        for cid in ('C_BNU016_01','C_UK016_148'):
            self.assertTrue(any('duplicate' in b for b in rows[cid]['outstanding_reasons']))

    def test_shared_course_and_policy_failure_propagation(self):
        checks=copy.deepcopy(self.checks)
        key=next(r['course_source'] for r in self.plan['records'] if r['course_id']=='C_UK016_18')
        checks[key]['status']='blocked'
        blocked={r['course_id'] for r in self.review(checks)['records'] if r['evidence_status']!='matched'}
        self.assertEqual(blocked,{'C_UK016_18','C_UK016_193'})
        checks=copy.deepcopy(self.checks);checks['international_application_guide']['status']='blocked'
        self.assertEqual(self.review(checks)['exact_route_records_with_matched_evidence'],0)

    def test_expiry_does_not_renew_captures(self):
        result=self.review(today=E.EXPIRY+timedelta(days=1))
        self.assertEqual(result['exact_route_records_with_matched_evidence'],0)
        self.assertTrue(result['evidence_recheck_required'])
        self.assertEqual(result['evidence_expires_on'],E.EXPIRY.isoformat())

    def test_fallback_changed_policy_or_intake_does_not_pass(self):
        s=self.plan['sources']['international_application_guide']
        body=(root/E.REL/s['file']).read_bytes()
        for changed in (body.replace(b'23 October 2026',b'24 October 2026'),body.replace(b'22 February 2027',b'23 February 2027')):
            r=E.check_source(s,E.DATE,fetch=lambda url:dict(status=200,final_url=url,body=changed),use_reviewed=True)
            self.assertEqual(r['status'],'blocked')
        for code in (302,404,500,503):
            r=E.check_source(s,E.DATE,fetch=lambda url:dict(status=code,final_url=url,body=b''),use_reviewed=True)
            self.assertEqual(r['status'],'blocked')
        r=E.check_source(s,E.DATE,fetch=lambda url:dict(status=403,final_url=url,body=b''),use_reviewed=True)
        self.assertEqual(r['status'],'reviewed_capture_after_access_failure')
        self.assertEqual(r['checked_on'],'2026-11-10')

    def test_missing_record_and_bad_upstream_guard_rejected(self):
        plan=copy.deepcopy(self.plan);plan['records'].pop(0)
        with self.assertRaises(ValueError):F.expected_rows(plan)
        preview=E.assess(self.plan,self.checks,E.DATE)
        preview.update(database_scope_matches_export=True,prior_brunel_fee_receipts_passed=55)
        with self.assertRaises(ValueError):F.assess(self.plan,preview,E.DATE)


if __name__=='__main__':unittest.main()
