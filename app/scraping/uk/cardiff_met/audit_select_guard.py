"""Keep the original SELECT-only policy while accepting Django multiline SELECTs."""
import re


def read_only(execute,sql,params,many,context):
    from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only as original_guard
    # Normalise only the first SELECT prefix. SQL strings/parameters and the
    # remaining query are untouched. The original guard still rejects writes.
    if not isinstance(sql,str):
        raise ValueError('Cardiff Met audit requires a text SELECT statement.')
    normalised=re.sub(r'\A\s*SELECT\s+', 'SELECT ',sql,count=1,flags=re.IGNORECASE)
    return original_guard(execute,normalised,params,many,context)


OLD_IMPORT='from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only'
NEW_IMPORT='from ..audit_select_guard import read_only'
AUDIT_PATH='app/scraping/uk/cardiff_met/commands/audit_cardiff_met.py'


def patch_audit(raw):
    import ast
    text=raw.decode('utf-8-sig')
    tree=ast.parse(text)
    expected=[n for n in tree.body if isinstance(n,ast.ImportFrom)
        and n.module=='app.scraping.uk.cccu.commands.preview_cccu_september52'
        and n.level==0 and [(a.name,a.asname) for a in n.names]==[('read_only',None)]]
    installed=[n for n in tree.body if isinstance(n,ast.ImportFrom)
        and n.module=='audit_select_guard' and n.level==2
        and [(a.name,a.asname) for a in n.names]==[('read_only',None)]]
    if installed:
        if len(installed)!=1 or expected:raise ValueError('The Cardiff Met audit guard imports need inspection.')
        return raw
    if len(expected)!=1 or text.count(OLD_IMPORT)!=1:
        raise ValueError('The installed Cardiff Met audit SELECT-guard import differs; no source changes.')
    updated=text.replace(OLD_IMPORT,NEW_IMPORT,1)
    # Prove the complete AST is unchanged except for the guard import.
    new_tree=ast.parse(updated)
    restored=ast.parse(updated)
    replacement=next(n for n in restored.body if isinstance(n,ast.ImportFrom)
        and n.module=='audit_select_guard' and n.level==2)
    replacement.module=expected[0].module;replacement.level=expected[0].level
    if ast.dump(restored,include_attributes=False)!=ast.dump(tree,include_attributes=False):
        raise ValueError('An unexpected audit function change was proposed.')
    compile(updated,AUDIT_PATH,'exec')
    prefix=b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b''
    return prefix+updated.encode('utf-8')
