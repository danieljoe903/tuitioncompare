"""Add one owned-state hook after the already-installed MBA scope hook."""
from pathlib import Path
from .mba_connector import insert,SCOPE as MBA_SCOPE
ANCHOR='    normalized=normalize_owned(normalized,current,baseline)\n'
BLOCK='''    # BCU reversible duplicate retirement ownership v1
    from app.scraping.uk.bcu.retirement_journal import normalize_owned as normalize_retirement
    normalized=normalize_retirement(normalized,current,baseline)
'''
def patch(raw):
    text=raw.decode('utf-8');normal=text.replace('\r\n','\n')
    if normal.count(MBA_SCOPE)!=1:raise ValueError('Expected the original installed MBA scope hook.')
    # Inserting before the final inventory check retains the exact MBA hook.
    from .mba_connector import ANCHOR as FINAL
    return insert(text,BLOCK,FINAL,'validate_scope').encode('utf-8')
def connected(root):
    from .mba_connector import connected as mba_connected
    text=(Path(root)/'app/management/commands/import_bcu_january4.py').read_text(encoding='utf-8-sig').replace('\r\n','\n')
    return mba_connected(root) and text.count(BLOCK)==1
