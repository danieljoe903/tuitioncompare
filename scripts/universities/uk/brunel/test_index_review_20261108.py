"""Offline, temporary-file tests. No database access, imports or live requests."""
import copy,hashlib,importlib.util,json,shutil,sys,tempfile,types,unittest
from pathlib import Path
from datetime import date
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[4]
for name in ['app','app.scraping','app.scraping.uk','app.scraping.uk.brunel']:
    if name not in sys.modules:
        m=types.ModuleType(name);m.__path__=[str(ROOT.joinpath(*name.split('.')))];sys.modules[name]=m
from app.scraping.uk.brunel import index_review_20261108 as U,september41 as Original
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rawplan,cls.newhome,cls.review=U.load_payload(ROOT)
        cls.current=json.loads((ROOT/U.CONFIG['relative']/'plan.json').read_bytes())
        cls.newplan=json.loads(cls.rawplan)
        cls.src=cls.newplan['sources']['policies/scholarships']
    def seed(self,root):
        for relative in [U.PAYLOAD,U.CONFIG['relative']]:shutil.copytree(ROOT/relative,root/relative,dirs_exist_ok=True)
        p=root/'app/scraping/uk/brunel/september41.py';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/'app/scraping/uk/brunel/september41.py').read_bytes())
        # Test repeat also when the caller already has the refreshed files.
    def test_reviewed_change_is_one_unrelated_card(self):
        self.assertEqual(self.review['source_key'],'policies/scholarships');self.assertFalse(self.review['course_fee_or_supported_scheme_changes']);self.assertFalse(self.review['evidence_dates_extended'])
        self.assertIn('£10,000 Open UK',self.review['before_card']);self.assertIn('£10,000 Closed UK',self.review['after_card'])
        path=ROOT/U.CONFIG['relative']/U.CONFIG['home_relative_path'];old=Original.projection(path.read_bytes(),'policy');new=Original.projection(self.newhome,'policy')
        if U.sha((ROOT/U.CONFIG['relative']/'plan.json').read_bytes())==U.CONFIG['old_plan_sha256']:self.assertEqual(old.replace(self.review['before_card'],self.review['after_card']),new)
        else:self.assertEqual(old,new)
    def test_41_records_schemes_other53_and_dates_identical(self):
        before=copy.deepcopy(self.current);after=copy.deepcopy(self.newplan)
        if 'scholarship_index_review_20261108' in before:before.pop('scholarship_index_review_20261108')
        after.pop('scholarship_index_review_20261108');after['sources']['policies/scholarships']=before['sources']['policies/scholarships']
        self.assertEqual(before,after);self.assertEqual(len(before['records']),41)
        self.assertEqual(before['assessment_date'],'2026-11-07');self.assertEqual(before['expires_on'],'2026-11-14')
    def test_preview_apply_repeat_and_exact_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.seed(root);items=U.changes(root);before={p:p.read_bytes() for p,_,_ in items};log=root/'log'
            preview=U.install(root,log);self.assertEqual(preview['changed_files'],0);self.assertTrue(all(p.read_bytes()==raw for p,raw in before.items()))
            result=U.install(root,log,apply=True);self.assertEqual(result['state'],'applied' if items else 'already_updated');self.assertEqual(result['changed_files'],len(items))
            for p,raw in before.items():self.assertEqual((log/'backups'/p.relative_to(root)).read_bytes(),raw)
            self.assertEqual(U.install(root,root/'again',apply=True)['state'],'already_updated')
    def test_partial_and_unreviewed_body_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.seed(root);p=root/'app/scraping/uk/brunel/september41.py';p.write_bytes(p.read_bytes()+b'\n# source drift\n')
            with self.assertRaises(ValueError):U.changes(root)
    def test_failed_replace_rolls_back(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.seed(root);items=U.changes(root)
            if not items:return
            before={p:p.read_bytes() for p,_,_ in items};count=0
            def fail(a,b):
                nonlocal count
                count+=1
                if count==2:raise OSError('injected failure')
                return U.os.replace(a,b)
            with self.assertRaises(OSError):U.install(root,root/'log',apply=True,replace=fail)
            self.assertTrue(all(p.read_bytes()==raw for p,raw in before.items()))
    def test_CRLF_BOM_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.seed(root);p=root/'app/scraping/uk/brunel/september41.py';raw=U.normal(p.read_bytes());p.write_bytes(b'\xef\xbb\xbf'+raw.replace('\n','\r\n').encode())
            U.install(root,root/'log',apply=True);updated=p.read_bytes();self.assertTrue(updated.startswith(b'\xef\xbb\xbf'));self.assertIn(b'\r\n',updated)
    def test_fresh_module_matches_reviewed_index_but_blocks_new_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.seed(root);U.install(root,root/'log',apply=True)
            spec=importlib.util.spec_from_file_location('refreshed_brunel41',root/'app/scraping/uk/brunel/september41.py');E=importlib.util.module_from_spec(spec);spec.loader.exec_module(E)
            plan=E.load_plan(root);self.assertEqual(E.PLAN_SHA,U.CONFIG['new_plan_sha256']);self.assertEqual(E.IDS,Original.IDS)
            def check(body,status=200,url=None):return E.check_response(plan,'policies/scholarships',SimpleNamespace(status_code=status,url=url or self.src['url'],content=body),root,date(2026,11,8),True)
            self.assertEqual(check(self.newhome)['status'],'live_projection_matched')
            self.assertEqual(check(self.newhome.replace(b'Closed',b'Open'))['status'],'blocked')
            self.assertEqual(check(self.newhome,404)['status'],'blocked');self.assertEqual(check(self.newhome,200,self.src['url']+'/moved')['status'],'blocked')
            self.assertFalse(E.fresh(plan,date(2026,11,15)))
if __name__=='__main__':unittest.main()
