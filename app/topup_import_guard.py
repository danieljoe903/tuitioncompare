"""Guard legacy Top-up/MRes reimports before their first write."""
import csv,hashlib,io
from contextlib import contextmanager
from pathlib import Path
FILES=('data/courses_tp.csv','data/tuition_tp.csv','data/courses_mres.csv','data/tuition_mres.csv')
MAX_BYTES=16*1024*1024
REVIEW_HELD_IDS=frozenset({'C_BCU012_RES_02','C_UK012_58','C_BCU012_RES_03','C_UK012_151','C_BCU012_RES_06','C_UK012_152'})
class PreflightError(ValueError):pass
def inputs(root):
    root=Path(root).resolve();out={}
    for name in FILES:
        p=root/name
        if p.is_symlink():raise PreflightError('Import dataset is a symlink: '+name)
        if not p.exists():out[name]=None;continue
        if not p.is_file() or p.stat().st_size>MAX_BYTES:raise PreflightError('Import dataset is not a regular file within16MiB: '+name)
        raw=p.read_bytes()
        try:
            reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
            if not reader.fieldnames or 'course_id' not in reader.fieldnames or len(reader.fieldnames)!=len(set(reader.fieldnames)):raise PreflightError('Missing/duplicate CSV columns: '+name)
            ids=set()
            for line,row in enumerate(reader,2):
                cid=(row.get('course_id') or '').strip()
                if not cid or None in row or any(v is None for v in row.values()):raise PreflightError('Malformed row/course_id: '+name+':'+str(line))
                if row['course_id']!=cid:raise PreflightError('Whitespace in course_id requires review: '+name+':'+str(line))
                ids.add(cid)
        except (UnicodeError,csv.Error) as exc:raise PreflightError('Unreadable CSV: '+name) from exc
        out[name]=dict(ids=ids,sha256=hashlib.sha256(raw).hexdigest())
    return out

def reject_protected(snapshots,lookup):
    ids=sorted({cid for value in snapshots.values() if value for cid in value['ids']})
    for i in range(0,len(ids),500):
        batch=ids[i:i+500]
        hits=[(cid,'BCU duplicate-reference review hold') for cid in batch if cid in REVIEW_HELD_IDS]+lookup(batch)
        if hits:
            detail='; '.join(str(cid)+' ('+reason+')' for cid,reason in sorted(set(hits)))
            raise PreflightError('Legacy Top-up/MRes import blocked before any writes: '+detail+'. Use a separately reviewed import/restore workflow.')
    return ids

def unchanged(root,snapshots):
    root=Path(root)
    for name,old in snapshots.items():
        p=root/name
        if p.is_symlink() or (old is None and p.exists()) or (old is not None and (not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=old['sha256'])):raise PreflightError('Import dataset changed during preflight/import: '+name)

def database_lookup(ids,lock=False):
    from app.models import Course,Tuition,TuitionSource
    if lock:
        list(Course.objects.select_for_update().filter(pk__in=ids).order_by('pk').values_list('pk',flat=True))
        list(Tuition.objects.select_for_update().filter(course_id__in=ids).order_by('pk').values_list('pk',flat=True))
    result=[(cid,'inactive course') for cid in Course.objects.filter(pk__in=ids,is_active=False).values_list('pk',flat=True)]
    result += [(cid,'existing tuition source/provenance') for cid in TuitionSource.objects.filter(tuition__course_id__in=ids).values_list('tuition__course_id',flat=True).distinct()]
    return result

@contextmanager
def guarded_inputs():
    from django.conf import settings
    from django.core.management.base import CommandError
    from django.db import transaction
    root=Path(settings.BASE_DIR).resolve()
    try:
        if Path.cwd().resolve()!=root:raise PreflightError('Run import_topup from the project folder containing manage.py.')
        with transaction.atomic():
            snapshots=inputs(root);reject_protected(snapshots,lambda ids:database_lookup(ids,lock=True));unchanged(root,snapshots)
            yield
            unchanged(root,snapshots)
    except PreflightError as exc:raise CommandError(str(exc)) from exc
