"""Pure fixtures/connector checks; run through manage.py shell. No user DB writes."""
import copy,hashlib,importlib.util,json,sys,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
from django.conf import settings
from django.db import connection
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import september41 as E,owned41 as O,import41_connector as C
ROOT=Path(settings.BASE_DIR)
class OwnedChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=E.load_plan(ROOT);cls.base=O.baseline(ROOT)
        checks={k:dict(status='live_projection_matched') for k in cls.plan['sources']};cls.evidence=O.stamp(cls.plan,checks);snapshot=copy.deepcopy(cls.base)
        courses={r['course_id']:r for r in snapshot['courses']};tuitions={r['id']:r for r in snapshot['tuitions']}
        for i,row in enumerate(cls.plan['records'],1):
            wanted=O.after_state(cls.plan,row,cls.base,cls.evidence);tid=wanted['tuition']['id'];courses[row['course_id']].update(wanted['course']);tuitions[tid].update(wanted['tuition'])
            snapshot['sources'].append(dict(id=i,tuition_id=tid,checked_at='2026-11-07T00:00:00+00:00',**wanted['source']))
            snapshot['tuition_update_audits'].append(dict(id=i,tuition_id=tid,course_identifier=row['course_id'],residency='INTL',before=O.before_state(row,cls.base),after=wanted,created_at='2026-11-07T00:00:00+00:00'))
        cls.owned=snapshot
    def test_ready_owned_repeat_and_expired_history(self):
        self.assertEqual(O.inspect(self.base,self.plan,self.base,date(2026,11,7))[0],'ready')
        for day in [date(2026,11,7),date(2026,11,15)]:
            state,normal=O.inspect(self.owned,self.plan,self.base,day);self.assertEqual(state,'already_imported');self.assertEqual(normal,self.base)
        self.assertFalse(O.evidence_valid(self.plan,self.evidence,date(2026,11,15),fresh=True))
    def test_partial_foreign_source_and_audit_rejected(self):
        for kind in ['partial','source','audit']:
            s=copy.deepcopy(self.owned)
            if kind=='partial':s['sources'].pop()
            elif kind=='source':s['sources'][0]['raw_fees']['importer']='foreign'
            else:s['tuition_update_audits'][0]['before']['tuition']['tuition_fee']='1'
            with self.assertRaises(ValueError):O.inspect(s,self.plan,self.base,date(2026,11,7))
    def test_money_and_course_drift_rejected(self):
        for target in ['price','course','EU','pending','scholarship']:
            s=copy.deepcopy(self.owned);row=self.plan['records'][0]
            if target=='price':next(t for t in s['tuitions'] if t['id']==O.initial_tuition(self.base,row['course_id'])['id'])['tuition_fee']='1'
            elif target=='course':next(c for c in s['courses'] if c['course_id']==row['course_id'])['duration']='15 Months'
            elif target=='EU':next(t for t in s['tuitions'] if t['residency']=='EU')['tuition_fee']='1'
            elif target=='pending':next(c for c in s['courses'] if c['course_id'] not in E.IDS)['title']='Changed'
            else:s['scholarships'][0]['award_value']='1'
            with self.assertRaises(ValueError):O.inspect(s,self.plan,self.base,date(2026,11,7))
    def test_incomplete_or_forged_evidence_rejected(self):
        for key in ['source','date','method']:
            ev=copy.deepcopy(self.evidence)
            if key=='source':ev['sources'].pop(next(iter(ev['sources'])))
            elif key=='date':ev['expires_on']='2027-12-31'
            else:ev['sources'][next(iter(ev['sources']))]['method']='forced_fallback_404'
            self.assertFalse(O.evidence_valid(self.plan,ev,date(2026,11,7),fresh=True))
    def test_connector_LF_CRLF_BOM_repeat_and_partial(self):
        body='def compare_tuition(request):\n    for course in []:\n'+C.HOLD+'    return None\n'
        for raw in [body.encode(),b'\xef\xbb\xbf'+body.replace('\n','\r\n').encode()]:
            new=C.patch_view(raw);self.assertEqual(C.patch_view(new),new);ending='\r\n' if b'\r\n' in raw else '\n';self.assertEqual(new.replace(C.BLOCK.replace('\n',ending).encode(),b'',1),raw)
        with self.assertRaises(ValueError):C.patch_view(body.replace(C.HOLD,'        # Brunel owned September41 incomplete\n        pass\n').encode())
        for relative,spec in C.PATCHES.items():
            raw=(ROOT/relative).read_bytes();s=C.normalized(raw)
            if hashlib.sha256(s.encode()).hexdigest()==spec['after_sha']:
                for before,after in reversed(spec['replacements']):s=s.replace(after,before)
            self.assertEqual(hashlib.sha256(s.encode()).hexdigest(),spec['before_sha'])
            raw=b'\xef\xbb\xbf'+s.replace('\n','\r\n').encode();new=C.patch_command(raw,relative);self.assertEqual(C.patch_command(new,relative),new)
            with self.assertRaises(ValueError):C.patch_command(new+b'# body drift',relative)
    def test_connector_failure_restores_first_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=root/'app/views.py';p.parent.mkdir(parents=True);p.write_text('def compare_tuition(request):\n    for course in []:\n'+C.HOLD+'    return None\n',encoding='utf-8')
            for relative,spec in C.PATCHES.items():
                s=C.normalized((ROOT/relative).read_bytes())
                if hashlib.sha256(s.encode()).hexdigest()==spec['after_sha']:
                    for before,after in reversed(spec['replacements']):s=s.replace(after,before)
                dest=root/relative;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(s,encoding='utf-8')
            items=C.changes(root);before={path:path.read_bytes() for path,_,_ in items}
            script=ROOT/'scripts/universities/uk/brunel/connect_import41.py';spec=importlib.util.spec_from_file_location('brunel41_test_installer',script);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            real=module.os.replace;count=0
            def fail_second(a,b):
                nonlocal count
                count+=1
                if count==2:raise OSError('injected second file failure')
                return real(a,b)
            with patch.object(module,'ROOT',root),patch.object(sys,'argv',[str(script),'--apply']),patch.object(module.os,'replace',side_effect=fail_second):
                with self.assertRaises(OSError):module.main()
            self.assertTrue(all(path.read_bytes()==raw for path,raw in before.items()))
helper=ROOT/'scripts/universities/uk/brunel/test_september41_evidence.py';namespace={'__name__':'brunel41_dependency_evidence','__file__':str(helper)};exec(compile(helper.read_text(encoding='utf-8'),str(helper),'exec'),namespace)
suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(namespace['Checks']),unittest.defaultTestLoader.loadTestsFromTestCase(OwnedChecks)])
with connection.execute_wrapper(readonly):result=unittest.TextTestRunner(verbosity=2).run(suite)
if not result.wasSuccessful():raise ValueError('Brunel41 source/ownership tests failed.')
print(f'PASS:{result.testsRun} source/ownership/connector checks; synthetic snapshots only. No database writes or live requests.')
