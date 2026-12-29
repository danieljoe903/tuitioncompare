"""Install the Medicine view and ownership hooks with exact source backups."""
import ast
import hashlib
import os
from pathlib import Path

from . import import10_connector as prior

BLOCK = '''        # Brunel owned Medicine comparison v1
        if str(course.pk) == 'C_UK015_76':
            from app.scraping.uk.brunel.guarded_medicine import comparison_result as medicine_result
            results.append(medicine_result(course, request, unavailable))
            continue

'''
OWNER_PATH = "app/scraping/uk/brunel/owned10.py"
BEFORE_SHA = "f642313e5d048d29fee12984949b54f36ecd7b0d67f6ab2c1544607ce827cb2b"
AFTER_SHA = "149350abf74cfa7ba18116c90a8d1b4f7b7fad785ebf5c8c92b13abda0605d94"
REPLACEMENTS = (
    (
        '    """Verify and reverse only owned10 in memory; leave original41 receipts untouched."""\n',
        '    """Validate Medicine and ten-option receipts before checking the original 41."""\n'
        '    from .owned_medicine import normalize_to51\n'
        '    snapshot = normalize_to51(root, snapshot, today)\n',
    ),
    (
        'return \'already_imported\' if len(snapshot[\'sources\'])==51 else \'ready\'',
        'return \'already_imported\' if len(snapshot[\'sources\']) in (51, 52) else \'ready\'',
    ),
)


def replace_text(raw, replacements):
    text = raw.decode("utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    for old, new in replacements:
        old = old.replace("\n", ending)
        if text.count(old) != 1:
            raise ValueError("Medicine hook anchor differs from the reviewed source.")
        text = text.replace(old, new.replace("\n", ending), 1)
    ast.parse(text)
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    return bom + text.encode("utf-8")


def patch_owner(raw):
    digest = hashlib.sha256(prior.normalized(raw).encode()).hexdigest()
    if digest in (AFTER_SHA, "75e426c5504a69452c7e9492eb94393e9e04aed57a3f2677bb71c7d05cac17ba", "db1c9ac7c7fea1d019156f5f4ada94b993ca891b4c9542270dd9c2d6904b0b52", "de91c735b89a34edeb0a315e6d4ece18a7c58d72fa2f3b34ed50c0b8757e6e2c"):
        return raw
    if digest != BEFORE_SHA:
        raise ValueError("Existing owned10 source differs from the reviewed version.")
    patched = replace_text(raw, REPLACEMENTS)
    if hashlib.sha256(prior.normalized(patched).encode()).hexdigest() != AFTER_SHA:
        raise ValueError("Medicine ownership hook verification failed.")
    return patched


def patch_view(raw):
    if prior.patch_view(raw) != raw:
        raise ValueError("Install the prior guarded10 comparison hook first.")
    text = prior.normalized(raw)
    if BLOCK in text:
        if text.count(BLOCK) != 1 or BLOCK + prior.BLOCK not in text:
            raise ValueError("Medicine comparison hook has moved or is duplicated.")
        return raw
    if "Brunel owned Medicine comparison" in text or "brunel.guarded_medicine" in text:
        raise ValueError("A partial Medicine comparison hook needs review.")
    return replace_text(raw, ((prior.BLOCK, BLOCK + prior.BLOCK),))


def changes(root):
    root = Path(root)
    if not prior.connected(root):
        raise ValueError("Existing guarded10 hooks must pass before installing Medicine.")
    items = []
    for relative, patch in (("app/views.py", patch_view), (OWNER_PATH, patch_owner)):
        path = root / relative
        if path.is_symlink():
            raise ValueError(f"Symlink hook target {relative}")
        old = path.read_bytes()
        new = patch(old)
        if old != new:
            items.append((path, old, new))
    return items


def connected(root):
    return not changes(root)


def install(root, folder, apply=False):
    root = Path(root)
    items = changes(root)
    proposed = [str(path.relative_to(root)) for path, _, _ in items]
    if not apply:
        return {"state": "preview", "proposed_files": proposed}

    backups = Path(folder) / "backups"
    for path, old, _ in items:
        backup = backups / path.relative_to(root)
        backup.parent.mkdir(parents=True, exist_ok=True)
        with backup.open("xb") as file:
            file.write(old)

    completed = []
    try:
        for path, old, new in items:
            if path.read_bytes() != old:
                raise ValueError(f"Source changed during hook installation at {path}")
            temporary = path.with_name(path.name + ".medicine.tmp")
            file = temporary.open("xb")
            try:
                with file:
                    file.write(new)
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)
            completed.append((path, old, new))
        if not connected(root):
            raise ValueError("Medicine hooks failed verification.")
    except Exception:
        for path, old, new in reversed(completed):
            if path.read_bytes() != new:
                raise ValueError(f"Concurrent source edit. Review the backups at {backups}")
            path.write_bytes(old)
        raise
    for path, _, _ in items:
        for cache in (path.parent / "__pycache__").glob(path.stem + ".*.pyc"):
            if not cache.is_symlink():
                cache.unlink(missing_ok=True)
    return {"state": "installed" if items else "already_installed", "changed_files": len(items), "backups": str(backups)}
