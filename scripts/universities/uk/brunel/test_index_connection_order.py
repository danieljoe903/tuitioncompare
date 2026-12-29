"""Offline command-order regression using a cold MySQL-like connection double."""
import ast,contextlib,copy,io,json,tempfile,types,unittest
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
COMMAND=ROOT/'app/scraping/uk/brunel/commands/review_brunel_scholarship_index_update.py'
class CommandError(Exception):pass
class BaseCommand:
    def __init__(self):self.stdout=types.SimpleNamespace(write=lambda text:None)
class FakeConnection:
    def __init__(self,warm=False):self.connected=warm;self.guarded=False;self.events=[]
    def sql(self,sql):
        if self.guarded and sql.split()[0] not in {'SELECT','BEGIN','COMMIT','ROLLBACK'}:raise ValueError('Reference review attempted non-read SQL: '+sql)
        self.events.append(sql)
    def ensure_connection(self):
        self.events.append('ensure_connection')
        if not self.connected:self.sql('SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED');self.connected=True
    @contextlib.contextmanager
    def execute_wrapper(self,guard):
        self.events.append('guard_enter');self.guarded=True
        try:yield
        finally:self.guarded=False;self.events.append('guard_exit')
def build_command(root,conn,*,remove_initialisation=False,attempt_write=False):
    tree=ast.parse(COMMAND.read_text(encoding='utf-8'));node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Command')
    if remove_initialisation:
        for n in ast.walk(node):
            if isinstance(n,ast.Try):n.body[:]=[s for s in n.body if not (isinstance(s,ast.Expr) and isinstance(s.value,ast.Call) and isinstance(s.value.func,ast.Attribute) and s.value.func.attr=='ensure_connection')]
    @contextlib.contextmanager
    def atomic():
        conn.ensure_connection();conn.sql('BEGIN')
        try:yield
        finally:conn.sql('COMMIT')
    def state(*args):conn.sql('SELECT course_scope');return {},'ready'
    def install(*args,**kwargs):
        if attempt_write:conn.sql('UPDATE tuition SET tuition_fee=1')
        return dict(state='applied',changed_files=3,database_changes=False)
    def require(ok,message):
        if not ok:raise ValueError(message)
    objects=types.SimpleNamespace(select_for_update=lambda:types.SimpleNamespace(get=lambda **kw:conn.sql('SELECT university FOR UPDATE')))
    saved=[]
    namespace=dict(BaseCommand=BaseCommand,CommandError=CommandError,Path=Path,settings=types.SimpleNamespace(BASE_DIR=root),timezone=types.SimpleNamespace(now=lambda:datetime(2026,11,8,tzinfo=timezone.utc)),connection=conn,readonly=object(),transaction=types.SimpleNamespace(atomic=atomic),University=types.SimpleNamespace(objects=objects),O=types.SimpleNamespace(read_state=state,today_local=lambda:None),Update=types.SimpleNamespace(changes=lambda r:[1],require=require,install=install),save=lambda p,v:saved.append((p,v)),json=json)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(COMMAND),'exec'),namespace)
    return namespace['Command'](),saved
class Checks(unittest.TestCase):
    def test_cold_connection_initialises_before_guard(self):
        with tempfile.TemporaryDirectory() as root:
            c=FakeConnection();command,saved=build_command(Path(root),c);command.handle(apply=True)
            self.assertLess(c.events.index('SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED'),c.events.index('guard_enter'))
            self.assertEqual(saved[-1][1]['state'],'applied');self.assertFalse(saved[-1][1]['database_changes'])
    def test_warm_connection_and_write_protection(self):
        with tempfile.TemporaryDirectory() as root:
            c=FakeConnection(warm=True);command,_=build_command(Path(root),c);command.handle(apply=True);self.assertNotIn('SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED',c.events)
            c=FakeConnection();command,_=build_command(Path(root),c,attempt_write=True)
            with self.assertRaisesRegex(CommandError,'UPDATE tuition'):command.handle(apply=True)
    def test_original_order_reproduces_reported_failure(self):
        with tempfile.TemporaryDirectory() as root:
            c=FakeConnection();command,_=build_command(Path(root),c,remove_initialisation=True)
            with self.assertRaisesRegex(CommandError,'SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED'):command.handle(apply=True)
if __name__=='__main__':unittest.main()
