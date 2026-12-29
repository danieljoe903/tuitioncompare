"""Install the Design MA comparison and receipt hooks, preserving prior hooks."""
import hashlib
import os
from pathlib import Path

from . import import_medicine_connector as prior

BLOCK = '''        # Brunel owned September Design MA comparison v1
        if str(course.pk) == 'C_UK015_72':
            from app.scraping.uk.brunel.guarded_design_ma import comparison_result as design_ma_result
            results.append(design_ma_result(course, request, unavailable))
            continue

'''
OWNER_PATH = prior.OWNER_PATH
MEDICINE_OWNER_PATH = "app/scraping/uk/brunel/owned_medicine.py"
MEDICINE_CONNECTOR_PATH = "app/scraping/uk/brunel/import_medicine_connector.py"

PATCHES = {
    OWNER_PATH: (
        ("in (51, 52) else 'ready'", "in (51, 52, 53) else 'ready'"),
    ),
    MEDICINE_OWNER_PATH: (
        (
            "def normalize_to51(root, snapshot, today):\n",
            "def normalize_to51(root, snapshot, today):\n"
            "    from .owned_design_ma import normalize_to52\n"
            "    snapshot = normalize_to52(root, snapshot, today)\n",
        ),
        ("count in (51, 52)", "count in (51, 52, 53)"),
        ('if count == 52 else "ready"', 'if count in (52, 53) else "ready"'),
    ),
    MEDICINE_CONNECTOR_PATH: (
        ("if digest == AFTER_SHA:", 'if digest in (AFTER_SHA, "75e426c5504a69452c7e9492eb94393e9e04aed57a3f2677bb71c7d05cac17ba"):'),
    ),
}
PINS = {'app/scraping/uk/brunel/owned10.py': ('149350abf74cfa7ba18116c90a8d1b4f7b7fad785ebf5c8c92b13abda0605d94',
                                       '75e426c5504a69452c7e9492eb94393e9e04aed57a3f2677bb71c7d05cac17ba'),
 'app/scraping/uk/brunel/owned_medicine.py': ('cbcf7bb0578bd89ea3948b77ded8e0fa07dc6894eb1ce931b924a5535fded015',
                                              '7a3bb56e201d43b7cd1a7a144eb52307e2f31e6d53313a60563d99971d3189dd'),
 'app/scraping/uk/brunel/import_medicine_connector.py': ('384bc00cac357325cbdd2a4d015011ee7c8ff2aa987e5a481c9abf3982522e6e',
                                                         '2040178a5b5b819d6b6219db89eaa0bac51087c2b81a1abf99775807b5f27ca7')}


def digest(raw):
    return hashlib.sha256(prior.prior.normalized(raw).encode()).hexdigest()


CLINICAL_EXTENSIONS = {
    'app/scraping/uk/brunel/owned10.py': 'de91c735b89a34edeb0a315e6d4ece18a7c58d72fa2f3b34ed50c0b8757e6e2c',
    'app/scraping/uk/brunel/owned_medicine.py': 'b3ddb095bc2b2c63aabd0d69e823504b560602c9edac914736c654892f44aad3',
    'app/scraping/uk/brunel/import_medicine_connector.py': 'd4817bab2d9b441c5453f674a88acf81485f3d9343d18b3de9af7483065fa014',
}


def patch_file(raw, relative):
    before, after = PINS[relative]
    extensions = {'app/scraping/uk/brunel/owned10.py': 'db1c9ac7c7fea1d019156f5f4ada94b993ca891b4c9542270dd9c2d6904b0b52',
     'app/scraping/uk/brunel/owned_medicine.py': '3a7fc619ee7a4b48705f58ab30c09774b121a1698ca42514edfd30e474845958',
     'app/scraping/uk/brunel/import_medicine_connector.py': '5782ec2a4d085f1e7e6aa0aea78d0f439920c00cdd2929ff00cb8822a2cbed9e'}
    if digest(raw) in (after, extensions.get(relative), CLINICAL_EXTENSIONS.get(relative)):
        return raw
    if digest(raw) != before:
        raise ValueError(f"Source differs from the reviewed Medicine version at {relative}")
    patched = prior.replace_text(raw, PATCHES[relative])
    if digest(patched) != after:
        raise ValueError(f"Design MA hook verification failed at {relative}")
    return patched


def patch_view(raw):
    if prior.patch_view(raw) != raw:
        raise ValueError("Install the Medicine comparison hook first.")
    text = prior.prior.normalized(raw)
    if BLOCK in text:
        if text.count(BLOCK) != 1 or BLOCK + prior.BLOCK not in text:
            raise ValueError("Design MA comparison hook has moved or is duplicated.")
        return raw
    if "Brunel owned September Design MA comparison" in text or "brunel.guarded_design_ma" in text:
        raise ValueError("A partial Design MA comparison hook needs review.")
    return prior.replace_text(raw, ((prior.BLOCK, BLOCK + prior.BLOCK),))


def changes(root):
    root = Path(root)
    if not prior.prior.connected(root):
        raise ValueError("Expected the installed guarded10 comparison and receipt hooks.")
    items = []
    for relative in ("app/views.py", *PATCHES):
        path = root / relative
        if path.is_symlink():
            raise ValueError(f"Symlink hook target {relative}")
        old = path.read_bytes()
        new = patch_view(old) if relative == "app/views.py" else patch_file(old, relative)
        if old != new:
            items.append((path, old, new))
    return items


def connected(root):
    return not changes(root)


def install(root, folder, apply=False):
    root = Path(root)
    items = changes(root)
    if not apply:
        return {"state": "preview", "proposed_files": [str(p.relative_to(root)) for p, _, _ in items]}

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
            temporary = path.with_name(path.name + ".design-ma.tmp")
            file = temporary.open("xb")
            try:
                with file:
                    file.write(new)
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temporary, path)
                completed.append((path, old, new))
            finally:
                temporary.unlink(missing_ok=True)
        if not connected(root):
            raise ValueError("Design MA hooks failed verification.")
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
