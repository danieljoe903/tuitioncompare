"""Guarded extension for bulk corrections; preserves earlier branches."""
import argparse,ast
from pathlib import Path
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[4];p=root/'app/scraping/uk/bangor/calculation.py'
a=argparse.ArgumentParser();a.add_argument('--apply',action='store_true');o=a.parse_args();raw=p.read_bytes();s=raw.decode('utf-8-sig');tree=ast.parse(s)
old={'C_UK008_13','C_UK008_18','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45','C_UK008_36','C_UK008_37','C_UK008_66','C_UK008_67','C_UK008_48','C_UK008_62'};new={'C_UK008_23','C_UK008_40'}
n=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PG_EXTRA_IDS' for t in n.targets))
if ast.literal_eval(n.value) not in (old,old|new):raise SystemExit('Unexpected Bangor scope. No changes.')
lines=s.splitlines(keepends=True);lines[n.lineno-1:n.end_lineno]=['PG_EXTRA_IDS={'+','.join(repr(x) for x in sorted(old|new))+'}\n'];u=''.join(lines)
for fname,marker,statements in [
('fee_error','Bangor remaining bulk fee guard v1',"""if tuition.course.course_id in {'C_UK008_23','C_UK008_40'}:
    c=tuition.course
    r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    expected='22500.00' if c.course_id=='C_UK008_23' else '19000.00'
    expected_title='MSc Electronic Engineering' if c.course_id=='C_UK008_23' else 'MSc Public Health and Health Promotion'
    expected_url='https://www.bangor.ac.uk/courses/postgraduate-taught/'+('electronic-engineering-msc' if c.course_id=='C_UK008_23' else 'public-health-and-health-promotion-msc')
    if not (r.get('remaining_bulk_review') is True and r.get('importer')==OWNER and r.get('verified') is True and source.academic_year=='2026/27' and source.fee_basis=='annual_tuition' and tuition.currency=='GBP' and tuition.residency=='INTL' and str(tuition.tuition_fee)==expected and r.get('fee_amount')==expected and c.title==expected_title and c.level in ('PG','PGT') and c.start_month=='January' and c.start_year==2027 and c.duration=='1 Year' and c.course_url==expected_url and r.get('course_url')==expected_url and c.location==r.get('location')):
        return 'Bangor bulk-reviewed route, intake or fee requires verification.'
    return None
"""),
('fee_metadata','Bangor remaining bulk metadata v1',"""if RAW_EXPR.get('remaining_bulk_review') is True:
    return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note=RAW_EXPR.get('source_discrepancy','')+' Annual subject-band proposal reviewed for January 2027; actual scholarship award requires offer-letter confirmation.',duration_verified=True,published_duration='1 year full-time; other modes/options require separate confirmation')
""")]:
 if marker in u:continue
 tree=ast.parse(u);names=(fname,'metadata') if fname=='fee_metadata' else (fname,);matches=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
 if len(matches)!=1:raise SystemExit('Cannot locate '+fname+'. No changes.')
 fn=matches[0];args=[x.arg for x in fn.args.args+fn.args.kwonlyargs]
 if fname=='fee_metadata':
  if 'raw' in args:expr='raw'
  elif 'raw_fees' in args:expr='raw_fees'
  elif 'source' in args:expr='(source.raw_fees if source and isinstance(source.raw_fees,dict) else {})'
  else:raise SystemExit('Unsupported metadata parameters.')
  statements=statements.replace('RAW_EXPR',expr)
 body=fn.body;index=1 if isinstance(body[0],ast.Expr) and isinstance(body[0].value,ast.Constant) and isinstance(body[0].value.value,str) else 0
 first=body[index];lines=u.splitlines(keepends=True);indent=lines[first.lineno-1][:first.col_offset]
 if first.lineno==fn.lineno:raise SystemExit('One-line function requires review.')
 lines[first.lineno-1:first.lineno-1]=[indent+'# '+marker+'\n'+''.join(indent+x+'\n' for x in statements.splitlines())];u=''.join(lines)
compile(u,str(p),'exec');print('Remaining batch integration:', 'update' if u!=s else 'unchanged')
if o.apply and u!=s:
 b=root/'script_backups'/('bangor-remaining-batch-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))/'calculation.py';b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(raw);p.write_text(u,encoding='utf-8');print('Applied. Backup:',b)
else:print('No files changed.')
