"""Offline evidence, source failure and exact-scope regressions; no Django needed."""
import copy
from datetime import date
from html import escape
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from urllib import error

ROOT = Path(__file__).resolve().parents[4]

def load(name, relative):
    spec = importlib.util.spec_from_file_location(name,ROOT/relative)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

core = load('guarded7_test_core','app/scraping/uk/cardiff_met/guarded7_preparation.py')
prior = load('remaining168_test_core','app/scraping/uk/cardiff_met/remaining168_review.py')
TODAY = date(2026,12,7)


def failed():
    return {'status':'access_failed','attempts':[{'attempt':i,'status':'access_failed'} for i in (1,2)]}


def ucas_html(projection):
    p = projection
    facts = ''.join('<li>'+escape(p[k])+'</li>' for k in ('award','duration','mode','start_date'))
    fees = ''.join('<tr>'+''.join('<td>'+escape(c)+'</td>' for c in row)+'</tr>' for row in p['international_fee_rows'])
    years = ''.join('<a aria-current="page">'+y+'</a>' for y in p['selected_year_links'])
    return ('<main><div><h1>'+escape(p['title'])+'</h1><dl><dd><ul>'+facts+'</ul></dd><dd>'+escape(p['campus'])+'</dd></dl></div><p>Course code: '+p['ucas_code']+'</p><table>'+fees+'</table>'+years+'</main>').encode()


class Checks(unittest.TestCase):
    def setUp(self):
        self.plan = core.load_plan(ROOT)
        self.review = prior.load_review(ROOT)
        self.current = {r['course_id']:{'course_id':r['course_id'],'is_active':True,**r['stored_snapshot']} for r in self.review['records']}
        self.owned = {f'owned_{i}' for i in range(40)}
        self.checks = [{'url':s['url'],'kind':s['kind'],'supported':True,'status':'live_projection_matched'} for s in self.plan['sources']]

    def prepared(self, **changes):
        args = dict(plan=self.plan,review=self.review,
            reconciled=prior.reconcile(self.review,self.current,self.owned,TODAY),checks=self.checks,today=TODAY)
        args.update(changes)
        return core.prepare(**args)

    def test_exact_seven_annual_options_and_161_prior_reasons(self):
        result = self.prepared()
        self.assertEqual(result['supported_fee_preparation_count'],7)
        self.assertEqual(result['other_pending_count'],161)
        self.assertEqual(sum(result['source_status_counts'].values()),16)
        self.assertTrue(all(r['prior_finding'] and r['prior_review_category'] for r in result['other_pending_records']))
        for row in result['records']:
            self.assertEqual(row['prepared_fee']['amount'],'16000.00')
            self.assertEqual(row['prepared_fee']['fee_basis'],'annual_tuition')
            self.assertIsNone(row['prepared_fee']['whole_programme_total'])
            self.assertFalse(row['prepared_fee']['future_year_fee_guaranteed'])

    def test_cyncoed_correction_and_exact_ba_product_not_bsc(self):
        rows = {r['course_id']:r for r in self.prepared()['records']}
        self.assertEqual(rows['C_UK018_17']['before']['location'],'Llandaff Campus')
        self.assertEqual(rows['C_UK018_17']['after']['location'],'Cyncoed Campus')
        self.assertIn('campus_correction_to_cyncoed',rows['C_UK018_17']['required_future_import_approvals'])
        self.assertEqual(rows['C_UK018_26']['exact_ucas_option']['award'],'Bachelor of Arts (with Honours)')
        self.assertEqual(rows['C_UK018_26']['after']['ucas_cao_code'],'W240')

    def test_substituted_id_option_amount_year_duration_or_campus_rejected(self):
        for mutate in (
            lambda p:p['records'][0].update(course_id='C_UK018_100'),
            lambda p:p['records'][0]['prepared_fee'].update(amount='15000.00'),
            lambda p:p['records'][0]['prepared_fee'].update(academic_year='2026/27'),
            lambda p:p['records'][0]['after'].update(duration='4 Years'),
            lambda p:p['records'][0]['after'].update(location='Other Campus'),
            lambda p:p['records'][0]['exact_ucas_option'].update(ucas_code='XXXX')):
            plan = copy.deepcopy(self.plan);mutate(plan)
            with self.assertRaises(ValueError):self.prepared(plan=plan)

    def test_source_checks_must_be_exact_no_missing_duplicate_or_query_substitution(self):
        for checks in (self.checks[:-1],self.checks+[self.checks[0]],
            [{**self.checks[0],'url':self.checks[0]['url']+'?other=1'},*self.checks[1:]]):
            with self.assertRaises(ValueError):self.prepared(checks=checks)

    def test_pending_and_owned_partitions_cannot_overlap_or_lose_rows(self):
        self.current.pop('C_UK018_11')
        with self.assertRaises(ValueError):self.prepared()
        self.setUp();self.owned.remove('owned_0');self.owned.add('C_UK018_11')
        with self.assertRaises(ValueError):self.prepared()

    def test_course_drift_suppresses_related_fee_preparation(self):
        self.current['C_UK018_11']['duration']='4 Years'
        result=self.prepared()
        self.assertEqual(result['supported_fee_preparation_count'],6)
        row=next(r for r in result['records'] if r['course_id']=='C_UK018_11')
        self.assertIsNone(row['prepared_fee'])
        self.assertIsNone(row['conditional_funding'])

    def test_network_fallback_explicit_after_two_attempts_only(self):
        source=self.plan['sources'][0]
        self.assertFalse(core.check_source(source,TODAY,False,lambda u:failed())['supported'])
        result=core.check_source(source,TODAY,True,lambda u:failed())
        self.assertEqual(result['status'],'reviewed_capture_after_access_failure')
        self.assertEqual(result['reviewed_at'],source['reviewed_at'])
        self.assertFalse(core.check_source(source,TODAY,True,lambda u:{'status':'access_failed','attempts':[]})['supported'])

    def test_http_errors_redirects_and_blank_cannot_fallback(self):
        source=self.plan['sources'][0]
        cases=[{'status':'http_error','http_status':s} for s in (301,302,404,429,500,503)]
        cases += [{'status':'invalid_response'}, {'status':'ok','raw':b'','final_url':source['url']},
            {'status':'ok','raw':b'<main>other</main>','final_url':'https://other.invalid/'}]
        for value in cases:
            self.assertFalse(core.check_source(source,TODAY,True,lambda u,v=value:v)['supported'])

    def test_expiry_and_before_review_do_not_fetch_or_renew(self):
        for day in (date(2026,12,6),date(2026,12,15)):
            def no_fetch(url):raise AssertionError('Invalid date must not fetch')
            self.assertFalse(core.check_source(self.plan['sources'][0],day,True,no_fetch)['supported'])
            self.assertEqual(self.prepared(today=day)['supported_fee_preparation_count'],0)
        self.assertEqual(self.prepared(today=date(2026,12,14))['supported_fee_preparation_count'],7)

    def test_each_ucas_projection_rejects_price_year_mode_award_and_code_drift(self):
        sources=[s for s in self.plan['sources'] if s['kind']=='ucas']
        self.assertEqual(len(sources),7)
        for s in sources:
            raw=ucas_html(s['projection'])
            self.assertEqual(core.project(raw,'ucas'),s['projection'])
            ok=lambda u,r=raw:{'status':'ok','raw':r,'final_url':u}
            self.assertTrue(core.check_source(s,TODAY,False,ok)['supported'])
            for old,new in ((b'16000',b'15000'),(b'2027',b'2026'),(b'Full-Time',b'Part-Time'),
                (b'Bachelor of Arts',b'Bachelor of Science'),(s['projection']['ucas_code'].encode(),b'XXXX')):
                changed=raw.replace(old,new)
                checked=core.check_source(s,TODAY,True,lambda u,r=changed:{'status':'ok','raw':r,'final_url':u})
                self.assertFalse(checked['supported'])
                self.assertEqual(checked['status'],'source_changed')

    def test_course_projection_binds_2027_fields_and_dated_links(self):
        source=next(s for s in self.plan['sources'] if s['kind']=='course')
        p=source['projection']
        fields=''.join('<li class="block-12__item"><b class="block-12__item-title">'+escape(k)+'</b><p class="block-12__item-description">'+escape(v)+'</p></li>' for k,v in p['fields_2027'].items())
        links=''.join('<a href="'+escape(u)+'">Apply</a>' for u in p['dated_links'])
        raw=('<main><h1>'+escape(p['title'])+'</h1><ul data-year="2027">'+fields+links+'</ul></main>').encode()
        self.assertEqual(core.project(raw,'course'),p)
        for old,new in ((b'2027',b'2026'),(b'3 years',b'5 years')):
            changed=raw.replace(old,new)
            if changed==raw:continue
            self.assertFalse(core.check_source(source,TODAY,True,lambda u:{'status':'ok','raw':changed,'final_url':u})['supported'])

    def test_funding_and_deposit_drift_are_separate_holds(self):
        for kind in ('funding','deposit'):
            checks=copy.deepcopy(self.checks)
            for check in checks:
                if check['kind']==kind:check.update(supported=False,status='source_changed')
            result=self.prepared(checks=checks)
            self.assertEqual(result['supported_fee_preparation_count'],7)
            key='conditional_funding' if kind=='funding' else 'deposit_guidance'
            self.assertTrue(all(r[key] is None for r in result['records']))
            self.assertNotEqual(result['status'],'guarded_preparation_complete_import_pending')

    def test_eu_conditional_arithmetic_no_inherited_awards_or_deposits(self):
        result=self.prepared()
        for r in result['records']:
            funding=r['conditional_funding']
            self.assertEqual(funding['conditional_eu']['annual_reduction_gbp'],'6210.00')
            self.assertEqual(funding['conditional_eu']['example_net_gbp'],'9790.00')
            self.assertEqual(len(funding['conditional_eu']['country_scope']),26)
            self.assertFalse(funding['general_international_2500']['september2027_deduction_supported'])
            self.assertFalse(funding['undergraduate_alumni_discount_supported'])
            self.assertFalse(funding['full_fee_discount_2027_28_supported'])
            self.assertIsNone(r['confirmed_applicant_scholarship_gbp'])
            self.assertIsNone(r['confirmed_applicant_net_tuition_gbp'])
            self.assertIsNone(r['confirmed_applicant_deposit_gbp'])
            self.assertFalse(r['deposit_guidance']['september2027_universal_percentage_confirmed'])
        self.assertFalse(result['imports_authorised'])
        self.assertEqual(result['actionable_import_proposals'],0)

    def test_policy_projection_detects_new_or_changed_terms(self):
        raw=b'<main><h1>Funding</h1><p>Applicable 2026/27 only. Award GBP2500.</p></main>'
        projection=core.project(raw,'funding')
        source={**self.plan['sources'][0],'kind':'funding','projection':projection}
        self.assertTrue(core.check_source(source,TODAY,False,lambda u:{'status':'ok','raw':raw,'final_url':u})['supported'])
        changed=raw.replace(b'2026/27',b'2027/28')
        self.assertFalse(core.check_source(source,TODAY,True,lambda u:{'status':'ok','raw':changed,'final_url':u})['supported'])

    def test_retry_network_twice_but_never_http_fallback(self):
        class Opener:
            def __init__(self,exception):self.exception=exception;self.calls=0
            def open(self,*a,**kw):self.calls+=1;raise self.exception
        network=Opener(error.URLError('synthetic timeout'))
        self.assertEqual(core.fetch('https://example.invalid/',network)['status'],'access_failed')
        self.assertEqual(network.calls,2)
        http=Opener(error.HTTPError('https://example.invalid/',503,'synthetic',{},None))
        self.assertEqual(core.fetch('https://example.invalid/',http)['status'],'http_error')
        self.assertEqual(http.calls,1)

    def test_tampered_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/core.PLAN;path.parent.mkdir(parents=True)
            path.write_bytes((ROOT/core.PLAN).read_bytes().replace(b'16000.00',b'15000.00',1))
            with self.assertRaises(ValueError):core.load_plan(d)


if __name__=='__main__':unittest.main(verbosity=2)
