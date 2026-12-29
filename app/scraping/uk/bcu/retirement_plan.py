"""Fixed six-ID retirement/subject proposal and approved local reference policy."""
import copy,csv,hashlib,importlib.util,io,json
from pathlib import Path
from . import duplicate_pairs as P
REL='data/universities/uk/bcu/guarded-retirement'
PINS={'proposal.json':'5ee842951480ec4b121e161ba19143912a620b4aa04dc02bc0ce6fd58d0907d0','reference-policy.json':'f8f11103192783b59ba62db920f41a7b67b36bd1137c57c6d4c28b51b7a2b0af'}
OWNER='bcu_duplicate_retirement_v1'
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def load(root):
    folder=Path(root)/REL;out=[]
    for name,sha in PINS.items():
        p=folder/name;b=p.read_bytes()
        if p.is_symlink() or hashlib.sha256(b).hexdigest()!=sha:raise ValueError('Retirement proposal/reference policy changed: '+name)
        out.append(json.loads(b))
    plan,policy=out
    if len(plan['records'])!=3 or set(plan['canonical_ids'])&set(plan['proposed_retire_ids']) or set(plan['canonical_ids']+plan['proposed_retire_ids'])!=P.IDS:raise ValueError('Expected exact canonical/duplicate partition.')
    for x in plan['records']:
        if x['canonical_before']['level']!='MRES' or x['duplicate_before']['level']!='PG' or x['canonical_field_changes'] not in ({},{'subject_id':None}) or x['duplicate_field_changes']!={'is_active':False}:raise ValueError('Unexpected classification or mutation scope.')
    return plan,policy
def original(root):
    p,_=load(root);return sorted([copy.deepcopy(c) for x in p['records'] for c in [x['canonical_before'],x['duplicate_before']]],key=lambda c:c['course_id'])
def target(root):
    p,_=load(root);return sorted([copy.deepcopy(c) for x in p['records'] for c in [x['canonical_proposed_after'],x['duplicate_proposed_after']]],key=lambda c:c['course_id'])
def semantic(rows):return [{k:v for k,v in c.items() if k!='updated_at'} for c in sorted(rows,key=lambda c:c['course_id'])]
def safe_path(root,rel):
    root=Path(root).resolve();p=root/rel
    if p.is_symlink() or root not in p.resolve().parents or any(x.is_symlink() for x in p.parents if x!=root and root in x.parents):raise ValueError('Unsafe/symlink reference path: '+str(rel))
    return p
def normal_sha(blob):return hashlib.sha256(blob.replace(b'\r\n',b'\n')).hexdigest()
def import_guards(root):
    root=Path(root);_,policy=load(root);checked={}
    for rel,sha in policy['guard_dependency_sha256'].items():
        b=safe_path(root,rel).read_bytes()
        if normal_sha(b)!=sha:raise ValueError('Installed Top-up guard dependency changed: '+rel)
        checked[rel]=normal_sha(b)
    rel='app/management/commands/import_csv.py';b=safe_path(root,rel).read_bytes()
    if policy['original_reader_sha256'][rel] not in {normal_sha(b),hashlib.sha256(b).hexdigest()}:raise ValueError('Main CSV inactive-course preflight changed.')
    checked[rel]=normal_sha(b)
    for rel,sha in policy['original_reader_sha256'].items():
        if rel.endswith('/import_topup.py') or rel in checked:continue
        b=safe_path(root,rel).read_bytes()
        if sha not in {normal_sha(b),hashlib.sha256(b).hexdigest()}:raise ValueError('Reviewed diagnostic reader changed: '+rel)
        checked[rel]=normal_sha(b)
    rel='app/management/commands/import_topup.py';b=safe_path(root,rel).read_bytes()
    # Load only the already hash-verified pure connector, never the importer.
    spec=importlib.util.spec_from_file_location('_bcu_topup_integrity',root/'app/topup_guard_connector.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    if mod.MARKER not in b.decode('utf-8').replace('\r\n','\n') or mod.patch(b)!=b:raise ValueError('Top-up wrapper missing or changed.')
    checked[rel]=normal_sha(b)
    return checked
def csv_guards(root):
    root=Path(root);_,policy=load(root);checked={}
    for rel,expected in policy['csv_references'].items():
        p=safe_path(root,rel);b=p.read_bytes()
        if len(b)>16*1024*1024:raise ValueError('Reviewed CSV exceeds scan limit: '+rel)
        text=b.decode('utf-8-sig');reader=csv.DictReader(io.StringIO(text,newline=''))
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames):raise ValueError('Invalid CSV columns: '+rel)
        rows=[]
        for i,row in enumerate(reader,1):
            if i>100000:raise ValueError('CSV row limit: '+rel)
            hits=P.id_hits(row)
            if hits:
                if None in row or any(v is None for v in row.values()) or row.get('course_id') not in P.IDS or hits!={row['course_id']}:raise ValueError('Candidate CSV reference outside its reviewed row: '+rel)
                rows.append(digest(row))
        if sorted(rows)!=sorted(x['row_sha256'] for x in expected['matching_rows']):raise ValueError('Reviewed six-ID CSV rows/columns changed: '+rel)
        checked[rel]=dict(sha256=hashlib.sha256(b).hexdigest(),matching_rows=len(rows))
    return checked
