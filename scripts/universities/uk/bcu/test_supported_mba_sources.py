"""Evidence, exact-option, deadline and connector checks; no DB writes/network."""
import copy,sys,types,tempfile,shutil,unittest,json
from pathlib import Path
from datetime import date,timedelta
from django.conf import settings
ROOT=Path(__file__).resolve().parents[4]
if not settings.configured:settings.configure(BASE_DIR=ROOT,USE_TZ=True,SECRET_KEY='evidence-only')
pkg=types.ModuleType('mba_evidence');pkg.__path__=[str(ROOT/'app/scraping/uk/bcu')];sys.modules['mba_evidence']=pkg
from mba_evidence import mba_supported as M,mba_connector as C
P=M.review();S=M.spec();F=ROOT/M.REL
def receipt():
    checked=P['assessment_date'];return dict(checked_on=checked,expires_on=(date.fromisoformat(checked)+timedelta(days=14)).isoformat(),proposal_sha256=M.digest(S),resolution_sha256=M.PLAN_SHA,sources={k:dict(url=P['sources'][k]['url'],final_url=P['sources'][k]['final_url'],sha256=P['sources'][k]['sha256'],method='reviewed_capture_after_http_failure',checked_on=checked) for k in P['mba_required_source_keys']})
class Checks(unittest.TestCase):
    def test_six_mappings_supported_three_unconfirmed(self):
        rows={x['course_id']:x for x in P['records']};self.assertEqual(len(rows),16)
        new=[x for x in rows.values() if x['mapping_status']=='mapping_supported_by_official_course_link_or_redirect'];self.assertEqual(len(new),6)
        self.assertEqual({x['course_id'] for x in rows.values() if x['mapping_status']=='mapping_still_unconfirmed'},{'C_UK012_13','C_UK012_28','C_UK012_40'})
        self.assertEqual(P['supported_fee_import_ids'],[M.CID])
        for x in new:
            for k in x['binding_source_keys']:self.assertEqual(P['sources'][k]['final_url'],x['course_url'])
    def test_qualification_and_delivery_not_silently_equated(self):
        rows={x['course_id']:x for x in P['records']}
        self.assertIn('subject to approval',rows['C_UK012_46']['resolution'])
        self.assertIn('Online/blended modules',rows['C_UK012_70']['resolution'])
        self.assertIn('RBC Digbeth / Bournville / City Centre',rows['C_UK012_115']['resolution'])
        self.assertFalse(any(rows['C_UK012_'+n]['import_supported'] for n in ['46','70','115']))
    def test_exact_standard_MBA_not_same_price_pre_masters(self):
        o=S['selected_option'];self.assertEqual((o['award'],o['duration'],o['amount'],o['starting']),('MBA','15 Months','20370.00','Jan 2027'))
        self.assertEqual(o['application_form']['hidden_fields'],{'mcr':'PT1602JAN-01I','seq':'0006'})
        src=next(P['sources'][k] for k in P['mba_required_source_keys'] if P['sources'][k]['url']==S['final_url']);raw=(F/src['file']).read_bytes()
        for a,b in [(b'20,370',b'20,371'),(b'15 Months',b'18 Months'),(b'Jan 2027',b'Sep 2027'),(b'PT1602JAN-01I',b'PLACEMENT-MCR')]:
            self.assertIn(a,raw)
            with self.assertRaises(ValueError):M.P.validate_course(S,raw.replace(a,b))
    def test_fee_basis_funding_and_deposit_are_bounded(self):
        src=M.source_defaults({});r=src['raw_fees'];self.assertEqual(r['duration_months'],15);self.assertEqual(r['qualification'],'MBA')
        self.assertFalse(r['course_total_verified']);self.assertFalse(r['applicant_award_verified']);self.assertFalse(r['deposit_quote_verified']);self.assertIsNone(src['published_total'])
    def test_evidence_dependencies_date_expiry_and_tamper(self):
        ev=receipt();self.assertIsNone(M.evidence_error(ev,date(2026,11,3)))
        for day in [date(2026,11,2),date(2026,11,18),date(2027,1,1)]:self.assertTrue(M.evidence_error(ev,day))
        for change in ['missing','sha','expiry','redirect']:
            x=copy.deepcopy(ev);k=next(iter(x['sources']))
            if change=='missing':x['sources'].pop(k)
            if change=='sha':x['sources'][k]['sha256']='0'*64
            if change=='expiry':x['expires_on']='2027-01-01'
            if change=='redirect':x['sources'][k]['final_url']='https://www.bcu.ac.uk/courses/other'
            self.assertTrue(M.evidence_error(x,date(2026,11,3)))
    def test_unknown_closed_category_and_wrong_request_scope(self):
        from types import SimpleNamespace
        a=dict(application_scope_verified_on='2026-11-03',application_scope_valid_until='2026-11-17',application_domicile_confirmed=True,application_route_confirmed=True,domicile_country='Nigeria')
        req=SimpleNamespace(GET={})
        self.assertIsNone(M.selection_error(req,a,date(2026,11,3)))
        self.assertTrue(M.selection_error(req,{},date(2026,11,3)))
        self.assertTrue(M.selection_error(req,a,date(2026,11,18)))
        for k,v in [('qualification','MSc'),('duration_months','18'),('intake_month','September'),('comparison_basis','programme_total'),('work_placement','true')]:self.assertTrue(M.selection_error(SimpleNamespace(GET={k:v}),a,date(2026,11,3)))
    def test_connector_preserves_other_bytes_and_CRLF(self):
        for eol in ['\n','\r\n']:
            text=('def compare_tuition(request):\n'+C.JAN4+'        return None\n').replace('\n',eol)
            new=C.insert(text,C.VIEW,C.JAN4,'compare_tuition');self.assertEqual(new.replace(C.VIEW.replace('\n',eol),'',1),text);self.assertEqual(C.insert(new,C.VIEW,C.JAN4,'compare_tuition'),new)
            with self.assertRaises(ValueError):C.insert(text.replace('UK012','OTHER'),C.VIEW,C.JAN4,'compare_tuition')
            text=('def validate_scope(specs):\n'+C.ANCHOR+'\n    return owned\n').replace('\n',eol);new=C.insert(text,C.SCOPE,C.ANCHOR,'validate_scope');self.assertEqual(new.replace(C.SCOPE.replace('\n',eol),'',1),text)
    def test_category_specific_deadline_day_and_no_default_category(self):
        from types import SimpleNamespace
        a=dict(application_scope_verified_on='2026-11-03',application_scope_valid_until='2026-11-17',application_domicile_confirmed=True,application_route_confirmed=True,domicile_country='Pakistan')
        req=SimpleNamespace(GET={})
        self.assertIsNone(M.selection_error(req,a,date(2026,11,10)))
        self.assertIn('Deadline today',M.selection_error(req,a,date(2026,11,11)))
        self.assertIn('passed',M.selection_error(req,a,date(2026,11,12)))
        a['domicile_country']='Canada';self.assertTrue(M.selection_error(req,a,date(2026,11,3)))
        a['other_country_category_confirmed']=True;self.assertIsNone(M.selection_error(req,a,date(2026,11,3)))
    def test_future_media_May_and_September_not_activated(self):
        for r in P['records']:
            if r['course_id']!=M.CID:self.assertFalse(r['import_supported'])
        self.assertFalse(P['database_changes']);self.assertFalse(P['combined_register_changed'])
if __name__=='__main__':unittest.main(verbosity=2)
