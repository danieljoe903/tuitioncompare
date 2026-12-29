"""Add exact Broadband scope without replacing existing comparison code."""
import ast,argparse
from pathlib import Path
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[4];p=root/'app/scraping/uk/bangor/calculation.py'
a=argparse.ArgumentParser();a.add_argument('--apply',action='store_true');o=a.parse_args()
raw=p.read_bytes();s=raw.decode('utf-8-sig');u=s;marker='# Bangor course-specific Broadband flyer v1'
if marker not in s:
    tree=ast.parse(s);node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PG_EXTRA_IDS' for t in n.targets));scope=ast.literal_eval(node.value)
    if len(scope)!=16 or 'C_UK008_41' in scope or not {'C_UK008_23','C_UK008_40'}<=scope:raise SystemExit('Unexpected PG scope; no changes.')
    lines=s.splitlines(keepends=True);lines[node.lineno-1:node.end_lineno]=['PG_EXTRA_IDS='+repr(scope|{'C_UK008_41'})+'\n'];u=''.join(lines)
    for name,statement in [('fee_error',"if tuition.course.course_id == 'C_UK008_41':\n    from app.scraping.uk.bangor.next_batch import flyer_fee_error\n    return flyer_fee_error(tuition, source)"),('fee_metadata',"if isinstance(raw, dict) and raw.get('broadband_flyer_review') is True:\n    from app.scraping.uk.bangor.next_batch import flyer_metadata\n    return flyer_metadata()")]:
        tree=ast.parse(u);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name);first=fn.body[0];lines=u.splitlines(keepends=True);indent=lines[first.lineno-1][:first.col_offset]
        lines[first.lineno-1:first.lineno-1]=[indent+marker+'\n'+''.join(indent+x+'\n' for x in statement.splitlines())];u=''.join(lines)
    compile(u,str(p),'exec')
else:
    if "flyer_fee_error(tuition, source)" not in s or "return flyer_metadata()" not in s:raise SystemExit('Incomplete existing integration; no changes.')
print('Bangor next-batch integration:', 'update' if u!=s else 'unchanged')
if o.apply and u!=s:
    backup=root/'script_backups'/('bangor-next-batch-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))/'calculation.py';backup.parent.mkdir(parents=True);backup.write_bytes(raw);p.write_text(u,encoding='utf-8');print('Applied. Backup:',backup)
else:print('No files changed.')
