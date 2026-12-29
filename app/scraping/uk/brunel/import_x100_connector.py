"""Install the X100 comparison and ownership hooks with exact source backups."""
import os
from pathlib import Path

from . import import_design_ma_connector as prior

BLOCK = "        # Brunel owned September Primary PGCE X100 comparison v1\n        if str(course.pk) == 'C_UK015_36':\n            from app.scraping.uk.brunel.guarded_x100 import comparison_result as x100_result\n            results.append(x100_result(course, request, unavailable))\n            continue\n\n"
PATCHES = {'app/scraping/uk/brunel/owned10.py': (("in (51, 52, 53) else 'ready'", "in (51, 52, 53, 54) else 'ready'"),),
 'app/scraping/uk/brunel/owned_medicine.py': (('count in (51, 52, 53)', 'count in (51, 52, 53, 54)'),
                                              ('if count in (52, 53) else "ready"',
                                               'if count in (52, 53, 54) else "ready"')),
 'app/scraping/uk/brunel/owned_design_ma.py': (('def normalize_to52(root, snapshot, today):\n',
                                                'def normalize_to52(root, snapshot, today):\n'
                                                '    from .owned_x100 import normalize_to53\n'
                                                '    snapshot = normalize_to53(root, snapshot, today)\n'),
                                               ('count in (52, 53)', 'count in (52, 53, 54)'),
                                               ('if count == 53 else "ready"',
                                                'if count in (53, 54) else "ready"')),
 'app/scraping/uk/brunel/import_medicine_connector.py': (('if digest in (AFTER_SHA, '
                                                          '"75e426c5504a69452c7e9492eb94393e9e04aed57a3f2677bb71c7d05cac17ba"):',
                                                          'if digest in (AFTER_SHA, '
                                                          '"75e426c5504a69452c7e9492eb94393e9e04aed57a3f2677bb71c7d05cac17ba", '
                                                          '"db1c9ac7c7fea1d019156f5f4ada94b993ca891b4c9542270dd9c2d6904b0b52"):'),),
 'app/scraping/uk/brunel/import_design_ma_connector.py': (('    if digest(raw) == after:',
                                                           '    extensions = '
                                                           "{'app/scraping/uk/brunel/owned10.py': "
                                                           "'db1c9ac7c7fea1d019156f5f4ada94b993ca891b4c9542270dd9c2d6904b0b52',\n"
                                                           "     'app/scraping/uk/brunel/owned_medicine.py': "
                                                           "'3a7fc619ee7a4b48705f58ab30c09774b121a1698ca42514edfd30e474845958',\n"
                                                           '     '
                                                           "'app/scraping/uk/brunel/import_medicine_connector.py': "
                                                           "'5782ec2a4d085f1e7e6aa0aea78d0f439920c00cdd2929ff00cb8822a2cbed9e'}\n"
                                                           '    if digest(raw) in (after, '
                                                           'extensions.get(relative)):'),)}
PINS = {'app/scraping/uk/brunel/owned10.py': ('75e426c5504a69452c7e9492eb94393e9e04aed57a3f2677bb71c7d05cac17ba',
                                       'db1c9ac7c7fea1d019156f5f4ada94b993ca891b4c9542270dd9c2d6904b0b52'),
 'app/scraping/uk/brunel/owned_medicine.py': ('7a3bb56e201d43b7cd1a7a144eb52307e2f31e6d53313a60563d99971d3189dd',
                                              '3a7fc619ee7a4b48705f58ab30c09774b121a1698ca42514edfd30e474845958'),
 'app/scraping/uk/brunel/owned_design_ma.py': ('14e98430f1298fa73766bb2be8a4a68d457b95dbd826cc92c4cc9db8687c9ab5',
                                               '20d63089b0d787ae28c46ec1a6deb4bce9f9002ca1321c1f065f962be5ae0c7c'),
 'app/scraping/uk/brunel/import_medicine_connector.py': ('2040178a5b5b819d6b6219db89eaa0bac51087c2b81a1abf99775807b5f27ca7',
                                                         '5782ec2a4d085f1e7e6aa0aea78d0f439920c00cdd2929ff00cb8822a2cbed9e'),
 'app/scraping/uk/brunel/import_design_ma_connector.py': ('94c32a60aac48d69e8b52b19e54c4d9a940da28e852613d808afb8e6c8e54b59',
                                                          '0d58f92ee0c9161777ee21c3f5591587905cb2bc98b9adc3d8d7d2f1e68566ba')}


CLINICAL_EXTENSIONS = {
    'app/scraping/uk/brunel/owned10.py': 'de91c735b89a34edeb0a315e6d4ece18a7c58d72fa2f3b34ed50c0b8757e6e2c',
    'app/scraping/uk/brunel/owned_medicine.py': 'b3ddb095bc2b2c63aabd0d69e823504b560602c9edac914736c654892f44aad3',
    'app/scraping/uk/brunel/owned_design_ma.py': 'cd08b94a26380c4b03e286d01b328976fe2416867115455a964bc6c42a43cbc1',
    'app/scraping/uk/brunel/import_medicine_connector.py': 'd4817bab2d9b441c5453f674a88acf81485f3d9343d18b3de9af7483065fa014',
    'app/scraping/uk/brunel/import_design_ma_connector.py': '10e2bb4d14d4cd707000ddedaa2d650546c1bc4b1cf2d03e56ed1a37a115d208',
}


def patch_file(raw, relative):
    before, after = PINS[relative]
    if prior.digest(raw) in (after, CLINICAL_EXTENSIONS.get(relative)):
        return raw
    if prior.digest(raw) != before:
        raise ValueError(f"Source differs from the reviewed Design MA version at {relative}")
    patched = prior.prior.replace_text(raw, PATCHES[relative])
    if prior.digest(patched) != after:
        raise ValueError(f"X100 hook verification failed at {relative}")
    return patched


def patch_view(raw):
    if prior.patch_view(raw) != raw:
        raise ValueError("Install the Design MA comparison hook first.")
    text = prior.prior.prior.normalized(raw)
    if BLOCK in text:
        if text.count(BLOCK) != 1 or BLOCK + prior.BLOCK not in text:
            raise ValueError("X100 comparison hook has moved or is duplicated.")
        return raw
    if "Brunel owned September Primary PGCE X100 comparison" in text or "brunel.guarded_x100" in text:
        raise ValueError("A partial X100 comparison hook needs review.")
    return prior.prior.replace_text(raw, ((prior.BLOCK, BLOCK + prior.BLOCK),))


def changes(root):
    root = Path(root)
    if not prior.prior.prior.connected(root):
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
            temporary = path.with_name(path.name + ".x100.tmp")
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
            raise ValueError("X100 hooks failed verification.")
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
