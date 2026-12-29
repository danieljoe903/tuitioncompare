"""Offline EU arithmetic and explicitly reviewed UCAS403 access tests."""
import copy,hashlib,importlib.util,json,sys,types,unittest
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
BASE='app/scraping/uk/cardiff_met/'


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


pkg=types.ModuleType('ug7_fixture');pkg.__path__=[];sys.modules['ug7_fixture']=pkg
prep=module('ug7_fixture.guarded7_preparation',BASE+'guarded7_preparation.py')
access=module('ug7_fixture.access',BASE+'guarded7_access_review.py')
pricing=module('ug7_fixture.pricing',BASE+'guarded7_eu_pricing.py')
TODAY=date(2026,12,7)


class Checks(unittest.TestCase):
    def test_selected_country_eu_price(self):
        for code,country in pricing.COUNTRY_CODES.items():
            for v in (code,country,country.lower()):
                q=pricing.quote('EU',v)
                self.assertEqual((q['gross'],q['discount'],q['net']),(16000,6210,9790))
                self.assertFalse(q['applicant_award_confirmed'])
                self.assertFalse(q['country_eligibility_confirmed'])
        self.assertEqual(len(pricing.COUNTRY_CODES),26)

    def test_general_intl_never_inherits_eu_or_old_2500(self):
        for country in (None,'France','Nigeria','DE'):
            self.assertEqual(pricing.quote('INTL',country)['discount'],0)
            self.assertEqual(pricing.quote('INTL',country)['net'],16000)

    def test_unlisted_countries_do_not_get_eu_reduction(self):
        for country in ('Ireland','IE','Nigeria','NG','United Kingdom','GB','ZZ'):
            self.assertEqual(pricing.quote('EU',country)['net'],16000)

    def test_unspecified_country_is_only_conditional_category_example(self):
        q=pricing.quote('EU')
        self.assertTrue(q['conditional_eu_category'])
        self.assertFalse(q['applicant_award_confirmed'])
        self.assertIn('conditional',q['notes'][0])

    def test_exact_seven_ucas_projection_dates_and_scope(self):
        plan=prep.load_plan(ROOT);review=access.load_access_review(ROOT)
        sources=[s for s in plan['sources'] if s['kind']=='ucas']
        self.assertEqual(len(sources),7)
        self.assertEqual(set(review['options']),{s['url'] for s in sources})
        self.assertEqual(review['expires_on'],'2026-12-14')
        for s in sources:
            item=review['options'][s['url']]
            self.assertEqual(item['original_capture_sha256'],s['raw_capture_sha256'])
            self.assertEqual(item['original_reviewed_at'],s['reviewed_at'])

    def run_checks(self,kind='ucas',status=403,enabled=True,day=TODAY):
        plan=prep.load_plan(ROOT)
        def blocked(url):
            s=next(s for s in plan['sources'] if s['url']==url)
            if s['kind']==kind:return {'status':'http_error','http_status':status,'attempts':[{'attempt':1,'http_status':status}]}
            return {'status':'access_failed','attempts':[{'attempt':n,'status':'access_failed'} for n in (1,2)]}
        return access.checked_sources(ROOT,plan,day,True,enabled,blocked)

    def test_403_review_requires_new_explicit_flag(self):
        self.assertEqual(sum(c['supported'] for c in self.run_checks(enabled=False)),9)
        checks=self.run_checks()
        self.assertTrue(all(c['supported'] for c in checks))
        reviewed=[c for c in checks if c['kind']=='ucas']
        self.assertTrue(all(c['status']=='reviewed_ucas_capture_after_http403' and c['original_http_status']==403 for c in reviewed))
        self.assertTrue(all(c['expires_on']=='2026-12-14' for c in reviewed))

    def test_non403_http_errors_remain_blocked(self):
        for status in (301,302,401,404,429,500,503):
            self.assertFalse(any(c['supported'] for c in self.run_checks(status=status) if c['kind']=='ucas'))

    def test_university_403_never_uses_ucas_review(self):
        for kind in ('course','funding','deposit','fees','calendar'):
            self.assertFalse(any(c['supported'] for c in self.run_checks(kind=kind) if c['kind']==kind))

    def test_expiry_or_pre_review_blocks_all_access_reviews(self):
        for day in (date(2026,12,6),date(2026,12,15)):
            self.assertFalse(any(c['supported'] for c in self.run_checks(day=day)))

    def test_changed_projection_never_uses_403_review(self):
        plan=prep.load_plan(ROOT)
        def changed(url):return {'status':'ok','raw':b'<main><h1>Changed course</h1><p>2026 option only.</p></main>','final_url':url,'attempts':[{'attempt':1,'status':200}]}
        self.assertFalse(any(c['supported'] for c in access.checked_sources(ROOT,plan,TODAY,True,True,changed)))


if __name__=='__main__':unittest.main(verbosity=2)
