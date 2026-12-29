"""Read-only, bounded reference inspection. Values/secrets are never printed."""
import csv,hashlib,io,json,os,re
from datetime import date,datetime,timedelta
from decimal import Decimal
from pathlib import Path
import requests
from django.apps import apps
from django.conf import settings
from django.db import connection
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,ScholarshipRule,DepositPolicy
from . import core as B,corrections4 as C4,corrections5 as C5
from .source_parser import parse

ROW_LIMIT=100000
FILE_LIMIT=16*1024*1024
TEXT_TYPES={'CharField','TextField','JSONField','SlugField','URLField','EmailField'}
def encode(v):
    if isinstance(v,(date,datetime)):return v.isoformat()
    if isinstance(v,Decimal):return str(v)
    if isinstance(v,(bytes,memoryview)):return {'binary_sha256':hashlib.sha256(bytes(v)).hexdigest(),'bytes':len(v)}
    return str(v)
def clean(v):return json.loads(json.dumps(v,default=encode,ensure_ascii=False))
def digest(v):return hashlib.sha256(json.dumps(v,default=encode,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def pairs():return C4.plan()['duplicate_pairs']
def candidate_ids():return {p['course_id'] for p in pairs()}
def canonical_ids():return {p['canonical_candidate'] for p in pairs()}
def course_rows(ids):return clean(list(Course.objects.filter(pk__in=ids).order_by('pk').values()))
def table_hash(qs):
    h=hashlib.sha256();n=0
    for row in qs.order_by(qs.model._meta.pk.name).values().iterator(chunk_size=200):
        h.update(json.dumps(row,default=encode,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode());h.update(b'\n');n+=1
        if n>ROW_LIMIT:raise ValueError('Preservation row limit exceeded: '+qs.model._meta.label)
    return dict(rows=n,sha256=h.hexdigest())
def preservation():
    out={}
    for m in apps.get_models(include_auto_created=True):
        if m._meta.proxy or not m._meta.managed:continue
        q=m._base_manager.all()
        if m is Course:q=q.exclude(pk__in=candidate_ids())
        out[m._meta.label]=table_hash(q)
    return out
def candidate_finance():
    ids=candidate_ids();ts=Tuition.objects.filter(course_id__in=ids);pk=list(ts.values_list('pk',flat=True))
    return {m._meta.label:table_hash(q) for m,q in [(Tuition,ts),(TuitionSource,TuitionSource.objects.filter(tuition_id__in=pk)),(TuitionUpdateAudit,TuitionUpdateAudit.objects.filter(tuition_id__in=pk)|TuitionUpdateAudit.objects.filter(course_identifier__in=ids))]}
def fee_guards():
    specs=B.comparison_manifest();base=B.manifest();five=C5.manifest();held=[]
    if len(base)!=65 or len(five)!=5 or len(specs)!=74 or candidate_ids()&set(specs):raise ValueError('Expected the protected 74 verified scopes; duplicates must not be verified fee owners.')
    for cid,s in specs.items():
        mod=B if cid in base else C5 if cid in five else C4;t=Tuition.objects.get(course_id=cid,residency='INTL');source=TuitionSource.objects.get(tuition=t)
        if any(getattr(t.course,k)!=v for k,v in s['expected_course'].items()) or t.currency!='GBP' or t.residency!='INTL' or B.money(t.tuition_fee)!=s['amount'] or B.money(t.scholarship)!='0.00' or t.tuition_deposit is not None or t.scholarship_source_id is not None:raise ValueError(cid+': protected course/fee/funding scope drift.')
        wanted=mod.source_defaults(s,{})
        if any(getattr(source,k)!=v for k,v in wanted.items() if k!='raw_fees') or not isinstance(source.raw_fees,dict) or any(source.raw_fees.get(k)!=v for k,v in wanted['raw_fees'].items() if k!='evidence'):raise ValueError(cid+': protected fee receipt/provenance drift.')
        if mod is B:B.funding()
        ev=source.raw_fees['evidence'];checked=date.fromisoformat(ev['checked_on'])
        if checked>B.today_local() or mod.evidence_error(s,ev,today=checked):raise ValueError(cid+': invalid protected evidence receipt.')
        reason=B.fee_error(t,source)
        if reason:
            temporal=('Application/fee evidence has expired','The intake has reached its start month','Exact application/fee evidence expired','Intake start month reached','January differential-evidence application deadline has passed')
            if not reason.startswith(temporal):raise ValueError(cid+': non-temporal live guard failure: '+reason)
            held.append(dict(course_id=cid,reason=reason))
    return dict(receipt_guards_passed=74,live_quote_guards_passed=74-len(held),live_quote_holds=held,note='Expired/closed public quotes stay suppressed; this command never refreshes or changes fee evidence.')

def alias_checks(use_reviewed=False):
    checks=[];root=Path(settings.BASE_DIR)/C4.REL;today=B.today_local()
    for p in pairs():
        s=C4.plan()['duplicate_evidence'][p['source_key']];checked=today
        try:
            r=requests.get(s['url'],timeout=(10,35),headers={'User-Agent':'TuitionCompare duplicate identity review'});r.raise_for_status();blob=r.content
            if r.url!=s['final_url']:raise ValueError('Official alias target changed: '+s['url'])
            method='live_http_validated'
        except requests.RequestException as exc:
            status=getattr(getattr(exc,'response',None),'status_code',None)
            if not use_reviewed or not (isinstance(exc,(requests.Timeout,requests.ConnectionError)) or status in (403,429)):raise
            checked=date.fromisoformat(C4.plan()['assessment_date'])
            if not checked<=today<=checked+timedelta(days=14):raise ValueError('Reviewed alias evidence expired.')
            blob=(root/s['html_file']).read_bytes()
            if hashlib.sha256(blob).hexdigest()!=s['sha256']:raise ValueError('Pinned alias evidence changed.')
            method='reviewed_capture_after_http_failure'
        html=blob.decode('utf-8');h=re.search(r'<h1\b[^>]*>(.*?)</h1>',html,re.I|re.S)
        if not h or parse(h.group(1)).text()!=s['heading']:raise ValueError('Official canonical identity heading changed.')
        checks.append(dict(course_id=p['course_id'],canonical=p['canonical_candidate'],url=s['url'],final_url=s['final_url'],checked_on=checked.isoformat(),method=method,sha256=hashlib.sha256(blob).hexdigest()))
    return checks

def linked_financial():
    out={}
    for cid in sorted(candidate_ids()|canonical_ids()):
        ts=list(Tuition.objects.filter(course_id=cid).order_by('pk'));details=[]
        for t in ts:
            sources=list(TuitionSource.objects.filter(tuition=t));details.append(dict(tuition_id=t.pk,residency=t.residency,currency=t.currency,tuition_fee=B.money(t.tuition_fee),scholarship=B.money(t.scholarship),deposit=None if t.tuition_deposit is None else B.money(t.tuition_deposit),scholarship_source_id=t.scholarship_source_id,source_records=[dict(source_id=s.pk,academic_year=s.academic_year,source_url=s.source_url,fee_basis=s.fee_basis,raw_fees_sha256=digest(s.raw_fees),explicitly_verified=isinstance(s.raw_fees,dict) and s.raw_fees.get('verified') is True,importer=s.raw_fees.get('importer') if isinstance(s.raw_fees,dict) else None) for s in sources],linked_audit_rows=TuitionUpdateAudit.objects.filter(tuition=t).count()))
        out[cid]=details
    return out

def hits(value,ids):
    if isinstance(value,str):return [cid for cid in ids if cid in value]
    if isinstance(value,(dict,list,tuple)):return hits(json.dumps(value,default=encode,ensure_ascii=False),ids)
    return []

def database_references():
    ids=candidate_ids()|canonical_ids();candidates=candidate_ids();found=[];blockers=[];scanned=[];models=list(apps.get_models(include_auto_created=True));known={m._meta.db_table:m for m in models if not m._meta.proxy}
    target_sets={}
    for cid in ids:
        tuition_ids=list(Tuition.objects.filter(course_id=cid).values_list('pk',flat=True));source_ids=list(TuitionSource.objects.filter(tuition_id__in=tuition_ids).values_list('pk',flat=True));audit_ids=list((TuitionUpdateAudit.objects.filter(tuition_id__in=tuition_ids)|TuitionUpdateAudit.objects.filter(course_identifier=cid)).values_list('pk',flat=True))
        target_sets[cid]={Course:[cid],Tuition:tuition_ids,TuitionSource:source_ids,TuitionUpdateAudit:audit_ids}
    safe_fk={(Tuition,'course'),(TuitionSource,'tuition'),(TuitionUpdateAudit,'tuition')}
    archive_models={TuitionSource._meta.label,TuitionUpdateAudit._meta.label,'admin.LogEntry'}
    for m in models:
        if m._meta.proxy:continue
        fields=list(m._meta.concrete_fields)
        for f in fields:
            target=getattr(f,'related_model',None);label=m._meta.label+'.'+f.name
            if target in [Course,Tuition,TuitionSource,TuitionUpdateAudit]:
                for cid in ids:
                    pks=target_sets[cid][target]
                    if not pks:continue
                    vals=target._base_manager.filter(pk__in=pks).values_list(f.target_field.attname,flat=True);n=m._base_manager.filter(**{f.attname+'__in':vals}).count()
                    if n:
                        found.append(dict(kind='foreign_key',field=label,course_id=cid,rows=n,preserved=True))
                        if cid in candidates and (m,f.name) not in safe_fk:blockers.append('Unreviewed operational FK: '+label+' -> '+cid)
                scanned.append(label)
            if f.primary_key or f.get_internal_type() not in TEXT_TYPES:continue
            counts={cid:0 for cid in ids};n=0
            for value in m._base_manager.values_list(f.attname,flat=True).iterator(chunk_size=200):
                n+=1
                if n>ROW_LIMIT:raise ValueError('Reference row limit exceeded: '+label)
                for cid in hits(value,ids):counts[cid]+=1
            for cid,count in counts.items():
                if count:
                    archive=m._meta.label in archive_models
                    found.append(dict(kind='text_or_json_substring',field=label,course_id=cid,rows=count,preserved=True,archive=archive))
                    if cid in candidates and not archive:blockers.append('Unreviewed operational text/JSON reference: '+label+' -> '+cid)
            scanned.append(label+' (substring scan)')
        # GenericForeignKey and the conventional content_type/object_id pair, without creating ContentTypes.
        generic={(getattr(f,'ct_field',None),getattr(f,'fk_field',None)) for f in m._meta.private_fields if f.__class__.__name__=='GenericForeignKey'}
        if {'content_type','object_id'}<={f.name for f in fields}:generic.add(('content_type','object_id'))
        for ctname,oidname in generic:
            ctf=m._meta.get_field(ctname);ctmodel=ctf.related_model;oidfield=m._meta.get_field(oidname)
            for cid,targets in target_sets.items():
                for target,pks in targets.items():
                    ct=ctmodel._base_manager.filter(app_label=target._meta.app_label,model=target._meta.model_name).first()
                    if not ct or not pks:continue
                    try:n=m._base_manager.filter(**{ctf.attname:ct.pk,oidname+'__in':[str(pk) for pk in pks]}).count()
                    except (ValueError,TypeError):
                        if oidfield.get_internal_type().endswith('IntegerField') and target is Course:continue
                        raise
                    if n:
                        found.append(dict(kind='generic_reference',field=m._meta.label+'.'+oidname,target_model=target._meta.label,course_id=cid,rows=n,preserved=True))
                        if cid in candidates and m._meta.label not in archive_models:blockers.append('Unreviewed generic reference: '+m._meta.label+' -> '+cid)
            scanned.append(m._meta.label+'.'+str(ctname)+'/'+str(oidname)+' (generic)')
        if m._meta.label=='sessions.Session':
            for session in m._base_manager.filter(expire_date__gt=timezone.now()).iterator(chunk_size=200):
                for cid in hits(session.get_decoded(),ids):
                    found.append(dict(kind='active_decoded_session',course_id=cid,rows=1,preserved=True))
                    if cid in candidates:blockers.append('Active decoded session references '+cid)
            scanned.append('sessions.Session (decoded active sessions; no session IDs/values output)')
    # Inspect DB tables/views not represented by installed models, and unmanaged model tables.
    with connection.cursor() as cursor:
        tables=connection.introspection.get_table_list(cursor)
        for table in tables:
            if table.name in known and known[table.name]._meta.managed:continue
            descriptions=connection.introspection.get_table_description(cursor,table.name);constraints=connection.introspection.get_constraints(cursor,table.name)
            for name,c in constraints.items():
                foreign=c.get('foreign_key');cols=c.get('columns') or []
                if not foreign or len(cols)!=1:continue
                target=next((t for t in [Course,Tuition,TuitionSource,TuitionUpdateAudit] if t._meta.db_table==foreign[0]),None)
                if target is None:continue
                for cid,targets in target_sets.items():
                    pks=targets[target]
                    if not pks:continue
                    sql='SELECT COUNT(*) FROM '+connection.ops.quote_name(table.name)+' WHERE '+connection.ops.quote_name(cols[0])+' IN ('+','.join(['%s']*len(pks))+')';cursor.execute(sql,pks);n=cursor.fetchone()[0]
                    if n:
                        found.append(dict(kind='unmapped_database_fk',field=table.name+'.'+cols[0],course_id=cid,rows=n,preserved=True))
                        if cid in candidates:blockers.append('Unmapped database FK: '+table.name+' -> '+cid)
            for col in descriptions:
                typ=connection.introspection.get_field_type(col.type_code,col)
                if typ not in TEXT_TYPES:continue
                cursor.execute('SELECT '+connection.ops.quote_name(col.name)+' FROM '+connection.ops.quote_name(table.name));counts={cid:0 for cid in ids};n=0
                while True:
                    batch=cursor.fetchmany(200)
                    if not batch:break
                    for row in batch:
                        n+=1
                        if n>ROW_LIMIT:raise ValueError('Unmapped database row limit exceeded: '+table.name)
                        for cid in hits(row[0],ids):counts[cid]+=1
                for cid,count in counts.items():
                    if count:
                        found.append(dict(kind='unmapped_database_text',field=table.name+'.'+col.name,course_id=cid,rows=count,preserved=True))
                        if cid in candidates:blockers.append('Unmapped database text reference: '+table.name+' -> '+cid)
            scanned.append(table.name+' (unmapped/unmanaged DB table or view)')
    return dict(references=found,scanned_fields=scanned,blockers=sorted(set(blockers)),external_systems_inspected=False,binary_or_encrypted_non_session_payloads_inspected=False)

SKIP_DIRS={'.git','.venv','venv','venv312','VENV','node_modules','__pycache__','.pytest_cache','.mypy_cache','site-packages'}
EXT={'.py','.html','.json','.md','.txt','.yaml','.yml','.toml','.ini','.cfg','.js','.jsx','.ts','.tsx','.sql','.csv','.xml'}
# These two retained bootstrap datasets have a reviewed, preflight-guarded reader.
# Hash normalization permits Git CRLF conversion without weakening code checks.
CSV_IMPORTER_SHA256 = '78a0ec0bdc449b241f8cc00f827c4b172431717b7097712dba5aaad8bb4929d0'
REVIEWED_CSV_ROWS = {'data/courses.csv': {'columns': ['course_id', 'course_url', 'duration_years', 'entry_requirements', 'level', 'location', 'modules', 'overview', 'start_month', 'start_year', 'subject_code', 'title', 'university_id'], 'rows_sha256': '39add839e02de058c983e21ecda43e9c571b1f9c296579b090764a70a93460a4', 'count': 2}, 'data/tuition_fees.csv': {'columns': ['academic_year', 'course_id', 'currency', 'residency', 'scholarship_amount', 'tuition_deposit', 'tuition_fee', 'tuition_id', 'university_id'], 'rows_sha256': 'db7955fd6e67bdf5d9a17a7a3d34bb7db5140a4e043901726ec47b515c249b82', 'count': 4}}

def reviewed_import_csv(root, rel, text):
    if rel not in REVIEWED_CSV_ROWS:
        return None
    importer = root / 'app/management/commands/import_csv.py'
    if importer.is_symlink():
        raise ValueError('CSV importer must not be a symlink')
    blob = importer.read_bytes()
    normalized = blob.replace(b'\r\n', b'\n')
    if hashlib.sha256(normalized).hexdigest() != CSV_IMPORTER_SHA256:
        raise ValueError('CSV importer inactive-course preflight is not the reviewed version')
    reader = csv.DictReader(io.StringIO(text, newline=''))
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError('Invalid or duplicate CSV columns')
    expected = REVIEWED_CSV_ROWS[rel]
    if set(reader.fieldnames) != set(expected['columns']):
        raise ValueError('CSV columns differ from reviewed import dataset')
    rows = []
    retired_ids = candidate_ids()
    for row in reader:
        matched = hits(row, retired_ids)
        if matched:
            if None in row or any(v is None for v in row.values()):
                raise ValueError('Malformed candidate CSV row')
            if row.get('course_id') not in retired_ids or set(matched) != {row['course_id']}:
                raise ValueError('Candidate reference outside its own CSV course row')
            rows.append(row)
    if len(rows) != expected['count'] or digest(sorted(rows, key=lambda r: json.dumps(r, sort_keys=True))) != expected['rows_sha256']:
        raise ValueError('Candidate CSV rows differ from reviewed import dataset')
    return dict(candidate_rows=len(rows), importer_path=importer.relative_to(root).as_posix(),
                importer_sha256=hashlib.sha256(blob).hexdigest(), inactive_reimport_blocked=True)

def file_references():
    root=Path(settings.BASE_DIR).resolve();ids=candidate_ids()|canonical_ids();found=[];blockers=[];omitted=[];n=0
    allowed_commands={'review_birkbeck_identity28.py','review_birkbeck_remaining43.py','review_birkbeck_remaining102_open_intakes.py','review_birkbeck_duplicate_references.py','inspect_birkbeck_retirement.py','retire_birkbeck_duplicates.py','restore_birkbeck_duplicates.py'}
    for folder,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=[d for d in dirs if d not in SKIP_DIRS and not (Path(folder)/d).is_symlink()]
        for name in files:
            p=Path(folder)/name
            if p.suffix.lower() not in EXT or p.is_symlink():continue
            rel=p.relative_to(root).as_posix();parts=set(p.relative_to(root).parts);archival=('logs' in parts or any('backup' in x.lower() for x in parts) or rel.startswith('scripts/universities/') or rel.startswith('data/universities/uk/birkbeck/') or p.suffix.lower() in {'.md'} or name in allowed_commands)
            try:
                if p.stat().st_size>FILE_LIMIT:
                    omitted.append(dict(path=rel,reason='size_limit',archival=archival))
                    if not archival:blockers.append('Operational file exceeds scan limit: '+rel)
                    continue
                blob=p.read_bytes();encoding='utf-32' if blob.startswith((b'\xff\xfe\x00\x00',b'\x00\x00\xfe\xff')) else 'utf-16' if blob.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig';text=blob.decode(encoding,errors='replace');n+=1
            except (OSError,UnicodeError) as exc:
                omitted.append(dict(path=rel,reason=type(exc).__name__,archival=archival))
                if not archival:blockers.append('Operational file could not be read as UTF-8: '+rel)
                continue
            matched=hits(text,ids)
            if matched:
                import_review = None
                if rel in REVIEWED_CSV_ROWS:
                    try:
                        import_review = reviewed_import_csv(root, rel, text)
                    except (OSError, UnicodeError, ValueError, csv.Error) as exc:
                        blockers.append('Import dataset review failed: ' + rel + ': ' + str(exc))
                found.append(dict(path=rel,sha256=hashlib.sha256(blob).hexdigest(),course_ids=matched,classification='preserved_guarded_import_dataset' if import_review else 'preserved_review_or_archive' if archival else 'operational_reference',preserved=True,import_review=import_review))
                if import_review:
                    found.append(dict(path=import_review['importer_path'], sha256=import_review['importer_sha256'], course_ids=[], classification='reviewed_import_guard_dependency', preserved=True))
                if not archival and not import_review and candidate_ids()&set(matched):blockers.append('Unreviewed operational file reference: '+rel)
    return dict(files_scanned=n,hits=found,omitted=omitted,blockers=sorted(set(blockers)),external_files_and_urls_inspected=False,archive_scope='Review/evidence data, university scripts, logs/backups and Markdown documents are inventoried and retained; they are not rewritten.')
def file_hashes_still_match(report):
    root=Path(settings.BASE_DIR).resolve()
    for row in report['hits']:
        p=root/row['path']
        if root not in p.resolve().parents or not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:raise ValueError('Referenced file changed during operation: '+row['path'])

def inspect(use_reviewed=False,check_aliases=True):
    p=C4.plan();bases={b['course_id']:b for b in p['duplicate_baselines']};blockers=[]
    if set(Course.objects.filter(university_id='UK011').values_list('pk',flat=True))!=set(p['original_birkbeck_ids']):blockers.append('Birkbeck 108-course inventory changed.')
    if Course.objects.filter(university_id='UK011',is_active=False).exclude(pk__in=candidate_ids()).exists():blockers.append('Additional inactive Birkbeck records require inventory reconciliation before this two-row retirement.')
    for pair in pairs():
        a=Course.objects.get(pk=pair['course_id']);b=Course.objects.get(pk=pair['canonical_candidate'])
        if str(a.university_id)!='UK011' or str(b.university_id)!='UK011' or not b.is_active:blockers.append('Canonical university/active scope changed.')
        if any(getattr(a,k)!=bases[a.pk][k] for k in [*B.FIELDS,'university_id','subject_id'] if k!='is_active'):blockers.append(a.pk+': candidate identity differs from reviewed baseline.')
    finance=linked_financial()
    for cid in candidate_ids():
        original=[v for v in B.plan()['snapshot']['tuitions'] if v['course_id']==cid];current=finance[cid]
        if {x['id'] for x in original}!={x['tuition_id'] for x in current}:blockers.append(cid+': baseline tuition row inventory changed.')
        for t in current:
            if any(s['explicitly_verified'] for s in t['source_records']):blockers.append(cid+': linked source explicitly claims a verified fee; review distinct scope before retirement.')
    guards=fee_guards();database=database_references();files=file_references();blockers+=database['blockers']+files['blockers']
    aliases=alias_checks(use_reviewed) if check_aliases else []
    return dict(university_id='UK011',run_date=B.today_local().isoformat(),pairs=pairs(),linked_financial_records=finance,fee_guards=guards,database_references=database,file_references=files,official_alias_evidence=aliases,blockers=sorted(set(blockers)),external_reference_audit_complete=False,scope_note='Local installed models/tables, generic relations, decoded active DB sessions and bounded UTF-8 project text files inspected. Unreachable external systems and opaque payloads are not claimed inspected. Soft retirement retains all IDs, rows and references.',database_changes=False,combined_register_changed=False)
