"""Extend only the reviewed comparison scope, preserving other Bangor guards."""
import argparse,ast
from pathlib import Path
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[4]
p=root/'app/scraping/uk/bangor/calculation.py'
a=argparse.ArgumentParser();a.add_argument('--apply',action='store_true');o=a.parse_args()
raw=p.read_bytes();s=raw.decode('utf-8-sig');tree=ast.parse(s)
node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PG_EXTRA_IDS' for t in n.targets))
ids=ast.literal_eval(node.value);new={'C_UK008_48','C_UK008_62'}
old={'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45','C_UK008_36','C_UK008_37','C_UK008_66','C_UK008_67'}
if ids not in (old,old|new):raise SystemExit('Unexpected Bangor scope; no files changed.')
lines=s.splitlines(keepends=True);lines[node.lineno-1:node.end_lineno]=['PG_EXTRA_IDS='+('{'+','.join(repr(x) for x in sorted(old|new))+'}')+'\n'];updated=''.join(lines)
old_amount="{'C_UK008_50','C_UK008_46','C_UK008_49'}"
new_amount="{'C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_48','C_UK008_62'}"
if new_amount not in updated:
 if updated.count(old_amount)!=2:raise SystemExit('Expected two reviewed fee checks; no files changed.')
 updated=updated.replace(old_amount,new_amount)
marker='Bangor social pair evidence note v1'
if marker not in updated:
 tree=ast.parse(updated)
 candidates=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('fee_metadata','metadata')]
 if len(candidates)!=1:
  functions=', '.join(n.name for n in tree.body if isinstance(n,ast.FunctionDef))
  raise SystemExit('Cannot identify fee metadata safely. No files changed. Available functions: '+functions)
 fn=candidates[0];args=[x.arg for x in fn.args.args+fn.args.kwonlyargs]
 if 'raw' in args:expression='raw'
 elif 'raw_fees' in args:expression='raw_fees'
 elif 'source' in args:expression="(source.raw_fees if source and isinstance(source.raw_fees,dict) else {})"
 else:raise SystemExit('Unsupported metadata arguments '+repr(args)+'. No files changed.')
 # Insert before the first statement, respecting local indentation and multi-line signatures.
 body=fn.body
 index=1 if isinstance(body[0],ast.Expr) and isinstance(body[0].value,ast.Constant) and isinstance(body[0].value.value,str) else 0
 if index>=len(body):raise SystemExit('Empty metadata function. No files changed.')
 first=body[index];lines=updated.splitlines(keepends=True)
 indent=lines[first.lineno-1][:first.col_offset]
 if first.lineno==fn.lineno:raise SystemExit('One-line metadata function requires review. No files changed.')
 branch=(indent+'# '+marker+'\n'+indent+"if isinstance("+expression+", dict) and "+expression+".get('social_pair_review') is True:\n"+indent+"    return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='January 2027 annual international fee matched to the published Arts/Humanities band, not an individual course quotation. Individual course heading retains an older January year; the January intake list names this course. Scholarship amount requires offer-letter confirmation.',duration_verified=True,published_duration='1 year full-time; 2 years part-time (course text)')\n")
 lines[first.lineno-1:first.lineno-1]=[branch];updated=''.join(lines)
compile(updated,str(p),'exec')
changed=updated!=s
print('Social pair integration:', 'update' if changed else 'unchanged')
if o.apply and changed:
 backup=root/'script_backups'/('bangor-social-pair-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))/'calculation.py';backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(raw);p.write_text(updated,encoding='utf-8');print('Applied. Backup:',backup)
else:print('No files changed.')
