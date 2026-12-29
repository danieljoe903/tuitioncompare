"""Bounded local reference inventory. No row, source, file or history is changed."""
import csv,hashlib,io,json,os,re
from collections import Counter
from pathlib import Path
from django.apps import apps
from django.conf import settings
from django.db import connection
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule
from app.scraping.uk.birkbeck import retirement_audit as A
from . import duplicate_pairs as P
ROW_LIMIT=100000
FILE_LIMIT=16*1024*1024
TOTAL_BYTES=512*1024*1024
FILE_COUNT=20000
TEXT_TYPES={'CharField','TextField','JSONField','SlugField','URLField','EmailField'}
MODEL_NAMES={Course:'course',Tuition:'tuition',TuitionSource:'source',TuitionUpdateAudit:'audit'}
ARCHIVE_MODELS={TuitionSource._meta.label,TuitionUpdateAudit._meta.label,'admin.LogEntry'}
SAFE_FK={(Tuition,'course'),(TuitionSource,'tuition'),(TuitionUpdateAudit,'tuition')}
def readonly(execute,sql,params,many,context):
    # SQLite schema introspection opens an atomic read transaction. Transaction
    # control is permitted; INSERT/UPDATE/DELETE/DDL remain rejected throughout.
    if not re.match(r'^\s*(SELECT|PRAGMA|EXPLAIN|SHOW|DESCRIBE|BEGIN|START\s+TRANSACTION|SAVEPOINT|RELEASE|ROLLBACK|COMMIT)\b',sql,re.I):raise ValueError('Reference review attempted non-read SQL: '+sql[:80])
    return execute(sql,params,many,context)
def target_sets():
    out={}
    for cid in sorted(P.IDS):
        ts=list(Tuition.objects.filter(course_id=cid).values_list('pk',flat=True))
        out[cid]=dict(course=[cid],tuition=ts,source=list(TuitionSource.objects.filter(tuition_id__in=ts).values_list('pk',flat=True)),audit=list((TuitionUpdateAudit.objects.filter(tuition_id__in=ts)|TuitionUpdateAudit.objects.filter(course_identifier=cid)).values_list('pk',flat=True)))
    return out
def financial(targets):
    out={}
    for cid,tg in targets.items():
        rows=[]
        for t in Tuition.objects.filter(pk__in=tg['tuition']).order_by('pk'):
            sources=[]
            for s in TuitionSource.objects.filter(tuition=t).order_by('pk'):
                raw=s.raw_fees if isinstance(s.raw_fees,dict) else {}
                sources.append(dict(source_id=s.pk,academic_year=s.academic_year,source_url=s.source_url,source_course_code=s.source_course_code,source_course_name=s.source_course_name,fee_basis=s.fee_basis,raw_fees_sha256=A.digest(s.raw_fees),explicit_verified_claim=raw.get('verified') is True,importer=raw.get('importer'),checked_at=A.clean(s.checked_at),ownership_and_exact_fee_not_approved=True))
            audits=TuitionUpdateAudit.objects.filter(tuition=t).order_by('pk')
            rows.append(dict(tuition_id=t.pk,residency=t.residency,currency=t.currency,tuition_fee=str(t.tuition_fee),legacy_scholarship=str(t.scholarship),legacy_deposit=None if t.tuition_deposit is None else str(t.tuition_deposit),scholarship_source_id=t.scholarship_source_id,scholarship_source_hash=A.table_hash(Scholarship.objects.filter(pk=t.scholarship_source_id)),scholarship_rule_hash=A.table_hash(ScholarshipRule.objects.filter(scholarship_id=t.scholarship_source_id)),source_records=sources,linked_audit_ids=list(audits.values_list('pk',flat=True)),linked_audit_hash=A.table_hash(audits),monetary_values_verified_for_current_quotes=False))
        history=[dict(audit_id=a.pk,tuition_id=a.tuition_id,course_identifier=a.course_identifier,created_at=A.clean(a.created_at),before_sha256=A.digest(a.before),after_sha256=A.digest(a.after),referenced_pair_ids=sorted(P.id_hits(a.before)|P.id_hits(a.after)),identifier_differs_from_linked_course=a.course_identifier!=cid) for a in TuitionUpdateAudit.objects.filter(pk__in=tg['audit']).order_by('pk')]
        out[cid]=dict(tuition_rows=rows,tuition_hash=A.table_hash(Tuition.objects.filter(pk__in=tg['tuition'])),source_hash=A.table_hash(TuitionSource.objects.filter(pk__in=tg['source'])),all_linked_or_identifier_history_hash=A.table_hash(TuitionUpdateAudit.objects.filter(pk__in=tg['audit'])),history_records=history,identifier_history_without_matching_tuition=list(TuitionUpdateAudit.objects.filter(course_identifier=cid).exclude(tuition_id__in=tg['tuition']).values_list('pk',flat=True)))
    return out
def database(targets):
    found=[];blockers=[];scanned=[];models=list(apps.get_models(include_auto_created=True));known={m._meta.db_table:m for m in models if not m._meta.proxy}
    def add(cid,kind,field,count,archival=False,**extra):
        if not count:return
        found.append(dict(course_id=cid,kind=kind,field=field,rows=count,preserved=True,archival=archival,**extra))
        if not archival:blockers.append(kind+': '+field+' -> '+cid)
    for m in models:
        if m._meta.proxy:continue
        for f in m._meta.concrete_fields:
            target=getattr(f,'related_model',None);label=m._meta.label+'.'+f.name
            if target in MODEL_NAMES:
                for cid,tg in targets.items():
                    pks=tg[MODEL_NAMES[target]]
                    if not pks:continue
                    values=target._base_manager.filter(pk__in=pks).values_list(f.target_field.attname,flat=True)
                    q=m._base_manager.filter(**{f.attname+'__in':values})
                    add(cid,'foreign_key',label,q.count(),(m,f.name) in SAFE_FK or m._meta.label in ARCHIVE_MODELS,target_model=target._meta.label,row_hash=A.table_hash(q))
                scanned.append(label+' (foreign key)')
            if f.primary_key or f.get_internal_type() not in TEXT_TYPES:continue
            counts=Counter();total=0
            for v in m._base_manager.values_list(f.attname,flat=True).iterator(chunk_size=200):
                total+=1
                if total>ROW_LIMIT:raise ValueError('Database text scan row limit: '+label)
                counts.update(P.id_hits(v)|P.typed_hits(v,targets))
            for cid,n in counts.items():add(cid,'text_or_typed_json',label,n,m._meta.label in ARCHIVE_MODELS)
            scanned.append(label+' (exact course IDs / explicit typed JSON keys)')
        generic={(getattr(f,'ct_field',None),getattr(f,'fk_field',None)) for f in m._meta.private_fields if f.__class__.__name__=='GenericForeignKey'}
        fields={f.name for f in m._meta.concrete_fields}
        if {'content_type','object_id'}<=fields:generic.add(('content_type','object_id'))
        for ctname,oidname in generic:
            ctf=m._meta.get_field(ctname);oidf=m._meta.get_field(oidname)
            for cid,tg in targets.items():
                for target,key in MODEL_NAMES.items():
                    ct=ctf.related_model._base_manager.filter(app_label=target._meta.app_label,model=target._meta.model_name).first()
                    if not ct or not tg[key]:continue
                    if oidf.get_internal_type().endswith('IntegerField') and target is Course:continue
                    q=m._base_manager.filter(**{ctf.attname:ct.pk,oidname+'__in':[str(x) for x in tg[key]]})
                    add(cid,'generic_reference',m._meta.label+'.'+oidname,q.count(),m._meta.label in ARCHIVE_MODELS,target_model=target._meta.label,row_hash=A.table_hash(q))
            scanned.append(m._meta.label+' (generic references; no ContentTypes created)')
        if m._meta.label=='sessions.Session':
            counts=Counter()
            for i,s in enumerate(m._base_manager.filter(expire_date__gt=timezone.now()).iterator(chunk_size=200),1):
                if i>ROW_LIMIT:raise ValueError('Active session scan limit.')
                value=s.get_decoded();counts.update(P.id_hits(value)|P.typed_hits(value,targets))
            for cid,n in counts.items():add(cid,'active_decoded_session',m._meta.label,n)
            scanned.append('sessions.Session (decoded active data; no session IDs/values output)')
    # Cover actual tables/views not represented by managed installed models.
    with connection.cursor() as cur:
        for table in connection.introspection.get_table_list(cur):
            if table.name in known and known[table.name]._meta.managed:continue
            desc=connection.introspection.get_table_description(cur,table.name);constraints=connection.introspection.get_constraints(cur,table.name)
            for c in constraints.values():
                fk=c.get('foreign_key');cols=c.get('columns') or []
                if not fk or len(cols)!=1:continue
                target=next((m for m in MODEL_NAMES if m._meta.db_table==fk[0]),None)
                if target is None:continue
                for cid,tg in targets.items():
                    values=list(target._base_manager.filter(pk__in=tg[MODEL_NAMES[target]]).values_list(fk[1],flat=True))
                    if not values:continue
                    cur.execute('SELECT COUNT(*) FROM '+connection.ops.quote_name(table.name)+' WHERE '+connection.ops.quote_name(cols[0])+' IN ('+','.join(['%s']*len(values))+')',values)
                    add(cid,'unmapped_database_fk',table.name+'.'+cols[0],cur.fetchone()[0],target_model=target._meta.label)
            for col in desc:
                if connection.introspection.get_field_type(col.type_code,col) not in TEXT_TYPES:continue
                cur.execute('SELECT '+connection.ops.quote_name(col.name)+' FROM '+connection.ops.quote_name(table.name));counts=Counter();n=0
                while True:
                    batch=cur.fetchmany(200)
                    if not batch:break
                    for row in batch:
                        n+=1
                        if n>ROW_LIMIT:raise ValueError('Unmapped database row limit: '+table.name)
                        counts.update(P.id_hits(row[0])|P.typed_hits(row[0],targets))
                for cid,n in counts.items():add(cid,'unmapped_database_text',table.name+'.'+col.name,n)
            scanned.append(table.name+' (unmapped/unmanaged table or view)')
    return dict(references=found,scanned_fields=scanned,blockers=sorted(set(blockers)),external_databases_inspected=False,opaque_payloads_and_arbitrary_numeric_keys_inspected=False)

SKIP={'.git','.venv','venv','venv312','VENV','node_modules','__pycache__','.pytest_cache','.mypy_cache','site-packages'}
EXT={'.py','.html','.json','.jsonl','.md','.txt','.yaml','.yml','.toml','.ini','.cfg','.js','.jsx','.ts','.tsx','.sql','.csv','.xml','.sh','.ps1','.bat'}
def archive(rel):
    parts=Path(rel).parts
    return 'logs' in parts or any('backup' in x.lower() for x in parts) or rel.startswith('data/universities/') or rel.startswith('scripts/universities/') or rel.startswith('app/scraping/') or rel.endswith('.md') or Path(rel).name in {'review_bcu_duplicate_pairs.py'}
def decode(blob):
    enc='utf-32' if blob.startswith((b'\xff\xfe\x00\x00',b'\x00\x00\xfe\xff')) else 'utf-16' if blob.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'
    return blob.decode(enc)
def files(root,targets):
    root=Path(root).resolve();found=[];omitted=[];blockers=[];scanned=0;size=0;code=[];operational_complete=True
    def omit(rel,reason):
        nonlocal operational_complete
        omitted.append(dict(path=rel,reason=reason,archival=archive(rel)))
        if not archive(rel):blockers.append('Uninspected operational path: '+rel);operational_complete=False
    for folder,dirs,names in os.walk(root,followlinks=False):
        dirs.sort(key=lambda n:(n in {'logs','backups'},n))
        for n in list(dirs):
            p=Path(folder)/n
            if n in SKIP:dirs.remove(n)
            elif p.is_symlink():omit(p.relative_to(root).as_posix(),'symlink_directory_not_followed');dirs.remove(n)
        for name in sorted(names):
            p=Path(folder)/name;rel=p.relative_to(root).as_posix()
            if p.suffix.lower() not in EXT:continue
            if p.is_symlink():omit(rel,'symlink_file_not_followed');continue
            try:
                length=p.stat().st_size
                if length>FILE_LIMIT or size+length>TOTAL_BYTES or scanned>=FILE_COUNT:omit(rel,'scan_size_or_count_limit');continue
                blob=p.read_bytes();text=decode(blob);size+=len(blob);scanned+=1
            except (OSError,UnicodeError):omit(rel,'unreadable_or_unsupported_encoding');continue
            if not archive(rel) and p.suffix.lower() in {'.py','.js','.ts','.tsx','.jsx','.sh','.ps1'}:code.append((rel,text,hashlib.sha256(blob).hexdigest()))
            matched=P.id_hits(text)|P.typed_hits(text,targets);csv_rows=[]
            if p.suffix.lower()=='.csv':
                try:
                    reader=csv.DictReader(io.StringIO(text,newline=''))
                    if not reader.fieldnames or len(reader.fieldnames)!=len(set(reader.fieldnames)):raise ValueError('CSV headers invalid')
                    for i,row in enumerate(reader,2):
                        if i>ROW_LIMIT:raise ValueError('CSV row limit')
                        hits=P.id_hits(row)|P.typed_hits(row,targets)
                        if hits:matched.update(hits);csv_rows.append(dict(line=i,course_ids=sorted(hits),row_sha256=P.digest(row)))
                except (ValueError,csv.Error):omit(rel,'CSV_parse_or_row_limit');continue
            if matched:
                archival=archive(rel);found.append(dict(path=rel,sha256=hashlib.sha256(blob).hexdigest(),course_ids=sorted(matched),classification='review_evidence_or_archive' if archival else 'operational_reference',preserved=True,csv_matching_rows=csv_rows))
                if not archival:blockers.append('Unreviewed operational file reference: '+rel)
    readers=[]
    for hit in found:
        if hit['classification']!='operational_reference':continue
        for rel,text,sha in code:
            if rel==hit['path']:continue
            if hit['path'] in text or Path(hit['path']).name in text:
                readers.append(dict(path=rel,sha256=sha,referenced_dataset=hit['path'],classification='possible_dataset_reader_requires_code_review',inactive_course_preflight_approved_for_these_pairs=False))
    return dict(files_scanned=scanned,bytes_scanned=size,hits=found,possible_dataset_readers=readers,omitted=omitted,blockers=sorted(set(blockers)),operational_scan_complete_within_limits=operational_complete,files_outside_project_inspected=False,binary_or_encrypted_payloads_inspected=False,exclusions=sorted(SKIP))
