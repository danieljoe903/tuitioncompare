"""Exact, reversible source hooks; preserves every prior adapter and receipt."""
import ast,hashlib,os
from pathlib import Path
from app.scraping.uk.brunel.import41_connector import BLOCK as ANCHOR
BLOCK='''        # Brunel owned guarded10 comparison v1
        from app.scraping.uk.brunel.guarded10_preparation import IDS as brunel10_ids
        if str(course.pk) in brunel10_ids:
            from app.scraping.uk.brunel.guarded10 import comparison_result as brunel10_result
            results.append(brunel10_result(course, request, unavailable))
            continue

'''
PATCHES={'app/scraping/uk/brunel/owned41.py': {'before_sha': '08460082146a1bc78bc7cdba095454dd307e2c6fd2fb070d00bfbfbc48a672d6', 'after_sha': '1b0a4d2b28358526d299e600a7791c5c503aa0c30ccaab2341af40de1b1bd3a0', 'replacements': [("snapshot=export_school('UK015');state,_=inspect(snapshot,plan,base,today)", "snapshot=export_school('UK015')\n        from app.scraping.uk.brunel.owned10 import normalize_to41\n        state,_=inspect(normalize_to41(root,snapshot,today),plan,base,today)"), ('def normalize_snapshot(root,snapshot,today):return inspect(snapshot,load_plan(root),baseline(root),today)[1]', 'def normalize_snapshot(root,snapshot,today):\n    from app.scraping.uk.brunel.owned10 import normalize_to41\n    return inspect(normalize_to41(root,snapshot,today),load_plan(root),baseline(root),today)[1]'), ("def retained_count(root,today):return 41 if read_state(root,today)[1]=='already_imported' else 0", "def retained_count(root,today):\n    snapshot,state=read_state(root,today)\n    return len(snapshot['sources']) if state=='already_imported' else 0")]}, 'app/scraping/uk/brunel/commands/import_brunel_september41.py': {'before_sha': '46a7143cc5e23543e379d65ef88e8a76d15cbca45acfaa8b3dd9ca03c111e9d3', 'after_sha': '98361601ef0c7485057dec0ea87350e5dda5f21192390cefaedc8e14f0a3557b', 'replacements': [("retained_fee_scopes=41 if state=='already_imported' else 0,pending_fee_reviews=65 if state=='already_imported' else 106,held_other_records=65", "retained_fee_scopes=len(initial['sources']),pending_fee_reviews=106-len(initial['sources']),held_other_records=106-len(initial['sources'])")]}, 'app/scraping/uk/brunel/commands/review_brunel_remaining65.py': {'before_sha': '8bd8adc6fba3bbe68765313dce1a02baa311eb39383ceeea76db0dc97f8bbbcf', 'after_sha': '867bb76f288fa5d2c482680424c770bf39b6d131ebf9b160bfce97bc1912cde7', 'replacements': [("snapshot,state=O.read_state(root,today);R.require(state=='already_imported','Expected41 imported Brunel fee receipts; no writes.')", "snapshot,state=O.read_state(root,today);R.require(state=='already_imported','Expected imported Brunel fee receipts; no writes.')\n    R.require(len(snapshot['sources'])==41,'This remaining65 review is superseded after the ten-option import. Use import_brunel_guarded10 for current ownership status; no stale65-hold report issued.')")]}, 'app/scraping/uk/brunel/commands/prepare_brunel_guarded10.py': {'before_sha': '41ea21d263a1278edca9c6706bb1ecdbe0597fe9745dd44e1147f3fd3b04bd4a', 'after_sha': 'fb69b163a3e342a0bc40a34dad8b428481d1c9a5de5f9cbea49700936b7601d0', 'replacements': [("G.require(state == 'already_imported', 'Expected41 owned Brunel receipts; no writes.')", "G.require(state == 'already_imported', 'Expected owned Brunel receipts; no writes.')\n    G.require(len(snapshot['sources']) == 41, 'The ten options are already imported; use import_brunel_guarded10 for current status. No stale preparation report issued.')")]}}
def normalized(raw):return raw.decode('utf-8-sig').replace('\r\n','\n')
def patch_view(raw):
    s=normalized(raw);text=raw.decode('utf-8-sig');tree=ast.parse(s)
    if s.count(ANCHOR)!=1:raise ValueError('Exact existing Brunel41 comparison hook required.')
    functions=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=='compare_tuition'];line=s[:s.index(ANCHOR)].count('\n')+1
    if len(functions)!=1 or not functions[0].lineno<line<=functions[0].end_lineno:raise ValueError('Comparison anchor outside expected function.')
    if BLOCK in s:
        if s.count(BLOCK)!=1 or BLOCK+ANCHOR not in s:raise ValueError('Moved/duplicate ten-option hook.')
        return raw
    if 'Brunel owned guarded10' in s:raise ValueError('Partial ten-option hook; no overwrite.')
    ending='\r\n' if '\r\n' in text else '\n';a=ANCHOR.replace('\n',ending);b=BLOCK.replace('\n',ending)
    if text.count(a)!=1:raise ValueError('Mixed hook line endings.')
    after=text.replace(a,b+a,1);ast.parse(after)
    return (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+after.encode('utf-8')
def patch_file(raw,relative):
    spec=PATCHES[relative];s=normalized(raw);sha=hashlib.sha256(s.encode()).hexdigest()
    if sha==spec['after_sha']:return raw
    if sha!=spec['before_sha']:raise ValueError('Source differs from pinned version: '+relative)
    text=raw.decode('utf-8-sig');ending='\r\n' if '\r\n' in text else '\n'
    for old,new in spec['replacements']:
        if s.count(old)!=1:raise ValueError('Missing exact source anchor: '+relative)
        text=text.replace(old.replace('\n',ending),new.replace('\n',ending),1);s=s.replace(old,new,1)
    if hashlib.sha256(s.encode()).hexdigest()!=spec['after_sha']:raise ValueError('Unexpected patch result.')
    ast.parse(s)
    return (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+text.encode('utf-8')
def changes(root):
    root=Path(root);items=[]
    for relative in ['app/views.py',*PATCHES]:
        p=root/relative
        if p.is_symlink():raise ValueError('Symlink source target rejected.')
        old=p.read_bytes();new=patch_view(old) if relative=='app/views.py' else patch_file(old,relative)
        if old!=new:items.append((p,old,new))
    return items
def connected(root):return not changes(root)
def install(root,folder,apply=False,replace=os.replace):
    root=Path(root);folder=Path(folder);items=changes(root)
    if not apply:return dict(state='preview',proposed_files=[str(p.relative_to(root)) for p,_,_ in items],database_changes=False)
    for p,old,new in items:
        target=folder/'backups'/p.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(old)
    if any(p.read_bytes()!=old for p,old,new in items):raise ValueError('Source drift before hook install.')
    done=[]
    try:
        for p,old,new in items:
            if p.read_bytes()!=old:raise ValueError('Source drift during hook install.')
            temp=p.with_name(p.name+'.guarded10.tmp')
            with temp.open('wb') as stream:stream.write(new);stream.flush();os.fsync(stream.fileno())
            replace(temp,p);done.append((p,old,new))
        if not connected(root):raise ValueError('Installed hooks did not verify.')
    except Exception:
        for p,old,new in reversed(done):
            if p.read_bytes()!=new:raise ValueError('Concurrent source edit; exact backups retained.')
            p.write_bytes(old)
        raise
    for p,old,new in items:
        for cache in (p.parent/'__pycache__').glob(p.stem+'.*.pyc'):
            if not cache.is_symlink():cache.unlink(missing_ok=True)
    return dict(state='installed' if items else 'already_installed',changed_files=len(items),backups=str(folder/'backups'),database_changes=False)
