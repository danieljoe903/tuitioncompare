"""Extend LLM scope without replacing existing Bangor fee or restriction guards."""
import argparse,ast
from pathlib import Path
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[4];p=root/'app/scraping/uk/bangor/calculation.py'
a=argparse.ArgumentParser();a.add_argument('--apply',action='store_true');o=a.parse_args()
raw=p.read_bytes();s=raw.decode('utf-8-sig');tree=ast.parse(s)
nodes=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PG_EXTRA_IDS' for t in n.targets)]
if len(nodes)!=1:raise SystemExit('Expected PG_EXTRA_IDS assignment missing. No files changed.')
node=nodes[0];ids=ast.literal_eval(node.value)
old={'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45','C_UK008_36','C_UK008_37','C_UK008_66','C_UK008_67','C_UK008_48','C_UK008_62'}
new={'C_UK008_18'}
if ids not in (old,old|new):raise SystemExit('Unexpected Bangor scope. No files changed.')
lines=s.splitlines(keepends=True);lines[node.lineno-1:node.end_lineno]=['PG_EXTRA_IDS={'+','.join(repr(x) for x in sorted(old|new))+'}\n'];updated=''.join(lines)
# Locate the two reviewed GBP 19,000 membership sets by their AST values, allowing whitespace variants.
old_amount={'C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_48','C_UK008_62'}
tree=ast.parse(updated);sets=[n for n in ast.walk(tree) if isinstance(n,ast.Set) and all(isinstance(v,ast.Constant) and isinstance(v.value,str) for v in n.elts) and {v.value for v in n.elts} in (old_amount,old_amount|new)]
if len(sets)!=2:raise SystemExit('Expected two reviewed fee-membership checks missing. No files changed.')
lines=updated.splitlines(keepends=True)
for n in sorted(sets,key=lambda x:(x.lineno,x.col_offset),reverse=True):
 if n.lineno!=n.end_lineno:raise SystemExit('Multi-line fee set requires review. No files changed.')
 line=lines[n.lineno-1];lines[n.lineno-1]=line[:n.col_offset]+'{'+','.join(repr(x) for x in sorted(old_amount|new))+'}'+line[n.end_col_offset:]
updated=''.join(lines);marker='Bangor LLM January 2027 metadata v1'
if marker not in updated:
 tree=ast.parse(updated);candidates=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('fee_metadata','metadata')]
 if len(candidates)!=1:raise SystemExit('Cannot locate fee metadata safely. No files changed.')
 fn=candidates[0];args=[x.arg for x in fn.args.args+fn.args.kwonlyargs]
 if 'raw' in args:expr='raw'
 elif 'raw_fees' in args:expr='raw_fees'
 elif 'source' in args:expr="(source.raw_fees if source and isinstance(source.raw_fees,dict) else {})"
 else:raise SystemExit('Unsupported metadata arguments. No files changed.')
 body=fn.body;index=1 if isinstance(body[0],ast.Expr) and isinstance(body[0].value,ast.Constant) and isinstance(body[0].value.value,str) else 0
 first=body[index];lines=updated.splitlines(keepends=True);indent=lines[first.lineno-1][:first.col_offset]
 if first.lineno==fn.lineno:raise SystemExit('One-line metadata function needs review. No files changed.')
 branch=indent+'# '+marker+'\n'+indent+'if isinstance('+expr+',dict) and '+expr+".get('law_next_review') is True:\n"+indent+"    return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='January 2027 annual Law subject-band fee, not an individual course quotation. Older individual heading retained; exact course is named in the January 2027 intake evidence. Offer-letter award confirmation required.',duration_verified=True,published_duration='1 year full-time (individual LLM course page)')\n"
 lines[first.lineno-1:first.lineno-1]=[branch];updated=''.join(lines)
compile(updated,str(p),'exec');changed=updated!=s
print('LLM integration:', 'update' if changed else 'unchanged')
if o.apply and changed:
 backup=root/'script_backups'/('bangor-law-next-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))/'calculation.py';backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(raw);p.write_text(updated,encoding='utf-8');print('Applied. Backup:',backup)
else:print('No files changed.')
