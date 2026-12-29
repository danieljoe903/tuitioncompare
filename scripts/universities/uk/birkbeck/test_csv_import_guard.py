"""Read-only CSV guard regression; no import or database mutation."""
import csv,io,shutil,os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.conf import settings
from django.core.management.base import CommandError
from app.management.commands.import_csv import Command
from app.scraping.uk.birkbeck import retirement_audit as A
root=Path(settings.BASE_DIR);ids=A.candidate_ids()
report=A.file_references();assert not report['blockers'],report['blockers']
for rel in A.REVIEWED_CSV_ROWS:
 row=next(h for h in report['hits'] if h['path']==rel)
 assert row['classification']=='preserved_guarded_import_dataset' and row['import_review']['inactive_reimport_blocked']
 assert row['import_review']['candidate_rows']==A.REVIEWED_CSV_ROWS[rel]['count']
with TemporaryDirectory() as folder:
 tmp=Path(folder);importer=tmp/'app/management/commands/import_csv.py';importer.parent.mkdir(parents=True);shutil.copy2(root/'app/management/commands/import_csv.py',importer)
 for rel in A.REVIEWED_CSV_ROWS:
  text=(root/rel).read_text(encoding='utf-8-sig');assert A.reviewed_import_csv(tmp,rel,text)
  assert A.reviewed_import_csv(tmp,'data/unreviewed.csv',text) is None
  r=csv.DictReader(io.StringIO(text));rows=[row for row in r if row.get('course_id') in ids];fields=r.fieldnames
  index=next(i for i,r in enumerate(rows) if r['course_id'] in ids)
  rows[index]['university_id']='WRONG';out=io.StringIO();writer=csv.DictWriter(out,fieldnames=fields);writer.writeheader();writer.writerows(rows)
  try:A.reviewed_import_csv(tmp,rel,out.getvalue())
  except ValueError:pass
  else:raise AssertionError('Changed candidate rows accepted')
  try:A.reviewed_import_csv(tmp,rel,text.replace('course_id,','wrong_id,',1))
  except ValueError:pass
  else:raise AssertionError('Changed CSV columns accepted')
 # Windows checkout normalization; a real code edit is still blocked.
 importer.write_bytes(importer.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
 rel='data/courses.csv';text=(root/rel).read_text(encoding='utf-8-sig');assert A.reviewed_import_csv(tmp,rel,text)
 with importer.open('ab') as f:f.write(b'\n# changed importer\n')
 try:A.reviewed_import_csv(tmp,rel,text)
 except ValueError:pass
 else:raise AssertionError('Unreviewed importer accepted')
 # Other operational CSV paths retain their original blocker.
 canonicals=A.canonical_ids()
 with patch.object(A,'candidate_ids',return_value=ids),patch.object(A,'canonical_ids',return_value=canonicals),patch.object(A.os,'walk',return_value=[(str(tmp/'data'),[],['unreviewed.csv'])]),patch.object(A.settings,'BASE_DIR',tmp):
  (tmp/'data').mkdir(exist_ok=True);(tmp/'data/unreviewed.csv').write_text(text, encoding='utf-8')
  assert any('Unreviewed operational file reference' in b for b in A.file_references()['blockers'])
print('PASS: both exact import datasets inventoried; altered candidate rows/columns/importer rejected; Windows CRLF accepted; unreviewed operational CSV still blocks.')

# Verify both input paths stop the ENTIRE command before any database writes.
from django.db import connection
import re
original=A.preservation();candidates=A.course_rows(ids);finance=A.candidate_finance()
assert all(not r['is_active'] for r in candidates), 'Run this read-only test after retirement.'
def readonly(execute,sql,params,many,context):
    assert re.match(r'^\s*(SELECT|PRAGMA|EXPLAIN)\b',sql,re.I),sql[:120]
    return execute(sql,params,many,context)
active=sorted(A.canonical_ids())[0];inactive=sorted(ids)[0]
for courses,tuition in [(inactive,active),(active,inactive)]:
    inputs={'data/courses.csv':'course_id\n'+courses+'\n', 'data/tuition_fees.csv':'course_id\n'+tuition+'\n'}
    def source(path,*args,**kwargs):
        assert str(path) in inputs,'Importer passed preflight and attempted another file'
        return io.StringIO(inputs[str(path)])
    with connection.execute_wrapper(readonly),patch('builtins.open',side_effect=source):
        try:Command().handle()
        except CommandError as exc:assert 'inactive course(s)' in str(exc) and 'before any writes' in str(exc)
        else:raise AssertionError('Inactive CSV import accepted')
with connection.execute_wrapper(readonly),patch('builtins.open',side_effect=lambda *a,**k:io.StringIO('course_id\n'+active+'\n')):
    Command().check_inactive_csv_courses()
assert A.preservation()==original and A.course_rows(ids)==candidates and A.candidate_finance()==finance
print('PASS: bulk import refuses inactive course IDs in either CSV before any writes; active-course preflight passes; existing rows and CSV bytes preserved. No user database writes.')
