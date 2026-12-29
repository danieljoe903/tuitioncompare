"""Patch only the supplied legacy importer; no database access."""
import ast,hashlib
SHA='8578b19f5ef3fbd2354180db7dc85837e474757b5df9cc24eb887488fbfaaecc'
MARKER='    # Guarded Top-up/MRes legacy import v1'
OLD='    def handle(self, *args, **kwargs):'
NEW='''    # Guarded Top-up/MRes legacy import v1
    def handle(self, *args, **kwargs):
        from app.topup_import_guard import guarded_inputs
        with guarded_inputs():
            return self._import_checked(*args, **kwargs)

    def _import_checked(self, *args, **kwargs):'''
def patch(blob):
    text=blob.decode('utf-8');normal=text.replace('\r\n','\n');ast.parse(normal)
    if MARKER in normal:
        if normal.count(NEW)!=1:raise ValueError('Partial/modified Top-up guard; refusing overwrite.')
        restored=normal.replace(NEW,OLD,1).replace("encoding='utf-8-sig'","encoding='utf-8'")
        restored_raw=restored.replace('\n','\r\n' if b'\r\n' in blob else '\n').encode()
        if hashlib.sha256(restored.encode()).hexdigest()!=SHA and hashlib.sha256(restored_raw).hexdigest()!=SHA:raise ValueError('Installed importer body changed; refusing overwrite.')
        return blob
    if hashlib.sha256(blob).hexdigest()!=SHA and hashlib.sha256(normal.encode()).hexdigest()!=SHA:raise ValueError('Importer differs from the supplied reviewed version; refusing overwrite.')
    if normal.count(OLD)!=1 or normal.count("encoding='utf-8'")!=4:raise ValueError('Expected one handle and four CSV readers.')
    wanted=normal.replace(OLD,NEW,1).replace("encoding='utf-8'","encoding='utf-8-sig'")
    ast.parse(wanted)
    if wanted.replace(NEW,OLD,1).replace("encoding='utf-8-sig'","encoding='utf-8'")!=normal:raise ValueError('Unexpected edits outside importer guard.')
    return wanted.replace('\n','\r\n' if b'\r\n' in blob else '\n').encode()
