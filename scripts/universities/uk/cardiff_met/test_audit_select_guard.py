"""Reproduce the old multiline failure; prove SELECT-only policy is retained."""
import ast,importlib.util,sys,types,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
path=ROOT/'app/scraping/uk/cardiff_met/audit_select_guard.py'
spec=importlib.util.spec_from_file_location('cardiff_audit_guard_test',path)
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)

# The guard supplied by the saved CCCU September preview package, unchanged.
def original_guard(execute,sql,params,many,context):
    if not sql.lstrip().upper().startswith('SELECT '):
        raise ValueError('The September preview only permits database SELECT statements.')
    return execute(sql,params,many,context)

module=types.ModuleType('app.scraping.uk.cccu.commands.preview_cccu_september52')
module.read_only=original_guard
sys.modules[module.__name__]=module


class Checks(unittest.TestCase):
    def test_reproduces_reported_guard_failure(self):
        with self.assertRaises(ValueError):original_guard(lambda *args:None,'\n SELECT\n table_name FROM information_schema.tables',None,False,{})

    def test_multiline_metadata_select_now_passes(self):
        sql='\n SELECT\n table_name, table_type, table_comment\n FROM information_schema.tables\n WHERE table_schema = DATABASE()'
        seen=[]
        helper.read_only(lambda *args:seen.append(args),sql,None,False,{})
        self.assertEqual(seen[0][0],'SELECT table_name, table_type, table_comment\n FROM information_schema.tables\n WHERE table_schema = DATABASE()')

    def test_whitespace_case_and_parameter_forwarding(self):
        params=['unchanged\nvalue'];context={'connection':'fixture'}
        for sql in ('SELECT 1','select 1','\tSeLeCt\t1',' \r\n SELECT\r\n 1'):
            seen=[]
            helper.read_only(lambda *args:seen.append(args),sql,params,False,context)
            self.assertTrue(seen[0][0].startswith('SELECT '))
            self.assertIs(seen[0][1],params);self.assertIs(seen[0][3],context)

    def test_query_body_and_literal_newlines_unchanged(self):
        sql="SELECT\n 'literal\nvalue' AS message\n FROM app_course WHERE course_id = %s"
        seen=[]
        helper.read_only(lambda *args:seen.append(args),sql,['fixture'],False,{})
        self.assertEqual(seen[0][0],"SELECT 'literal\nvalue' AS message\n FROM app_course WHERE course_id = %s")

    def test_nonselect_statements_still_blocked_before_execute(self):
        for sql in ('UPDATE app_course SET is_active=0','DELETE FROM app_tuition','INSERT INTO x VALUES(1)',
            'SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED','START TRANSACTION','COMMIT','ROLLBACK',
            'DROP TABLE x','ALTER TABLE x ADD y INT','PRAGMA table_info(x)','SHOW FULL TABLES',
            '/* comment */ UPDATE x SET y=1','SELECTED 1','WITH x AS (SELECT 1) DELETE FROM x'):
            seen=[]
            with self.assertRaises(ValueError):helper.read_only(lambda *args:seen.append(args),sql,None,False,{})
            self.assertEqual(seen,[])

    def test_only_one_audit_import_changes_existing_wrapper_is_preserved(self):
        text=(helper.OLD_IMPORT+'\n\ndef _build_prior40_audit(root, now):\n    return {"fixture":True}\n'
            +'\ndef build_audit(root, now):\n    from ..guarded7_eu_import import augment_audit\n    return augment_audit(root, now, _build_prior40_audit(root, now))\n')
        for raw in (text.encode(),text.replace('\n','\r\n').encode(),b'\xef\xbb\xbf'+text.encode()):
            updated=helper.patch_audit(raw)
            self.assertEqual(helper.patch_audit(updated),updated)
            self.assertEqual(updated.decode('utf-8-sig').replace(helper.NEW_IMPORT,helper.OLD_IMPORT),raw.decode('utf-8-sig'))

    def test_unrecognised_guard_import_blocks_without_edit(self):
        with self.assertRaises(ValueError):helper.patch_audit(b'from custom import read_only\n')


if __name__=='__main__':unittest.main(verbosity=2)
