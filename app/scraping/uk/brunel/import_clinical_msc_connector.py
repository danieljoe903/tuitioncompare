"""Install the clinical MSc comparison and ownership hooks with source backups."""
import os
from pathlib import Path

from . import import_x100_connector as prior

BLOCK = "        # Brunel owned September clinical MSc comparison v1\n        if str(course.pk) in {'C_UK015_46', 'C_UK015_47'}:\n            from app.scraping.uk.brunel.guarded_clinical_msc import comparison_result as clinical_msc_result\n            results.append(clinical_msc_result(course, request, unavailable))\n            continue\n\n"
PATCHES = {
    'app/scraping/uk/brunel/owned10.py': (
        ("in (51, 52, 53, 54) else 'ready'", "in (51, 52, 53, 54, 55, 56) else 'ready'"),
    ),
    'app/scraping/uk/brunel/owned_medicine.py': (
        ('count in (51, 52, 53, 54)', 'count in (51, 52, 53, 54, 55, 56)'),
        ('if count in (52, 53, 54) else', 'if count in (52, 53, 54, 55, 56) else'),
    ),
    'app/scraping/uk/brunel/owned_design_ma.py': (
        ('count in (52, 53, 54)', 'count in (52, 53, 54, 55, 56)'),
        ('if count in (53, 54) else', 'if count in (53, 54, 55, 56) else'),
    ),
    'app/scraping/uk/brunel/owned_x100.py': (
        ('def normalize_to53(root, snapshot, today):\n', 'def normalize_to53(root, snapshot, today):\n    from .owned_clinical_msc import normalize_to54\n    snapshot = normalize_to54(root, snapshot, today)\n'),
        ('count in (53, 54)', 'count in (53, 54, 55, 56)'),
        ('if count == 54 else', 'if count in (54, 55, 56) else'),
    ),
    'app/scraping/uk/brunel/import_medicine_connector.py': (
        ('    if digest in (AFTER_SHA, "75e426c5504a69452c7e9492eb94393e9e04aed57a3f2677bb71c7d05cac17ba", "db1c9ac7c7fea1d019156f5f4ada94b993ca891b4c9542270dd9c2d6904b0b52"):', '    if digest in (AFTER_SHA, "75e426c5504a69452c7e9492eb94393e9e04aed57a3f2677bb71c7d05cac17ba", "db1c9ac7c7fea1d019156f5f4ada94b993ca891b4c9542270dd9c2d6904b0b52", "de91c735b89a34edeb0a315e6d4ece18a7c58d72fa2f3b34ed50c0b8757e6e2c"):'),
    ),
    'app/scraping/uk/brunel/import_design_ma_connector.py': (
        ('def patch_file(raw, relative):', "CLINICAL_EXTENSIONS = {\n    'app/scraping/uk/brunel/owned10.py': 'de91c735b89a34edeb0a315e6d4ece18a7c58d72fa2f3b34ed50c0b8757e6e2c',\n    'app/scraping/uk/brunel/owned_medicine.py': 'b3ddb095bc2b2c63aabd0d69e823504b560602c9edac914736c654892f44aad3',\n    'app/scraping/uk/brunel/import_medicine_connector.py': 'd4817bab2d9b441c5453f674a88acf81485f3d9343d18b3de9af7483065fa014',\n}\n\n\ndef patch_file(raw, relative):"),
        ('if digest(raw) in (after, extensions.get(relative)):', 'if digest(raw) in (after, extensions.get(relative), CLINICAL_EXTENSIONS.get(relative)):'),
    ),
    'app/scraping/uk/brunel/import_x100_connector.py': (
        ('def patch_file(raw, relative):', "CLINICAL_EXTENSIONS = {\n    'app/scraping/uk/brunel/owned10.py': 'de91c735b89a34edeb0a315e6d4ece18a7c58d72fa2f3b34ed50c0b8757e6e2c',\n    'app/scraping/uk/brunel/owned_medicine.py': 'b3ddb095bc2b2c63aabd0d69e823504b560602c9edac914736c654892f44aad3',\n    'app/scraping/uk/brunel/owned_design_ma.py': 'cd08b94a26380c4b03e286d01b328976fe2416867115455a964bc6c42a43cbc1',\n    'app/scraping/uk/brunel/import_medicine_connector.py': 'd4817bab2d9b441c5453f674a88acf81485f3d9343d18b3de9af7483065fa014',\n    'app/scraping/uk/brunel/import_design_ma_connector.py': '10e2bb4d14d4cd707000ddedaa2d650546c1bc4b1cf2d03e56ed1a37a115d208',\n}\n\n\ndef patch_file(raw, relative):"),
        ('if prior.digest(raw) == after:', 'if prior.digest(raw) in (after, CLINICAL_EXTENSIONS.get(relative)):'),
    ),
}
PINS = {
    'app/scraping/uk/brunel/owned10.py': (
        'db1c9ac7c7fea1d019156f5f4ada94b993ca891b4c9542270dd9c2d6904b0b52',
        'de91c735b89a34edeb0a315e6d4ece18a7c58d72fa2f3b34ed50c0b8757e6e2c',
    ),
    'app/scraping/uk/brunel/owned_medicine.py': (
        '3a7fc619ee7a4b48705f58ab30c09774b121a1698ca42514edfd30e474845958',
        'b3ddb095bc2b2c63aabd0d69e823504b560602c9edac914736c654892f44aad3',
    ),
    'app/scraping/uk/brunel/owned_design_ma.py': (
        '20d63089b0d787ae28c46ec1a6deb4bce9f9002ca1321c1f065f962be5ae0c7c',
        'cd08b94a26380c4b03e286d01b328976fe2416867115455a964bc6c42a43cbc1',
    ),
    'app/scraping/uk/brunel/owned_x100.py': (
        '7ec6c986007e5f1ec38b3b7afb05b6ead3e2dd594cdf4569a97dcdd0b4ba3275',
        '93569c2e30853d760c4a3ff595a7974ef8c6ec75ffd27601e3f3f55b9e57e25e',
    ),
    'app/scraping/uk/brunel/import_medicine_connector.py': (
        '5782ec2a4d085f1e7e6aa0aea78d0f439920c00cdd2929ff00cb8822a2cbed9e',
        'd4817bab2d9b441c5453f674a88acf81485f3d9343d18b3de9af7483065fa014',
    ),
    'app/scraping/uk/brunel/import_design_ma_connector.py': (
        '0d58f92ee0c9161777ee21c3f5591587905cb2bc98b9adc3d8d7d2f1e68566ba',
        '10e2bb4d14d4cd707000ddedaa2d650546c1bc4b1cf2d03e56ed1a37a115d208',
    ),
    'app/scraping/uk/brunel/import_x100_connector.py': (
        '63cd736ec628e9cc0287d168597bc406b3a5d902252174f7c263b92b01e7f449',
        '6b6b523b1017541c77e74a313250d01c41f41e782e01a8ab22e7e114bc3f1643',
    ),
}


def patch_file(raw, relative):
    before, after = PINS[relative]
    if prior.prior.digest(raw) == after:
        return raw
    if prior.prior.digest(raw) != before:
        raise ValueError(f"Source differs from the reviewed X100 version at {relative}")
    patched = prior.prior.prior.replace_text(raw, PATCHES[relative])
    if prior.prior.digest(patched) != after:
        raise ValueError(f"Clinical MSc hook verification failed at {relative}")
    return patched


def patch_view(raw):
    if prior.patch_view(raw) != raw:
        raise ValueError("Install the X100 comparison hook first.")
    text = prior.prior.prior.prior.normalized(raw)
    if BLOCK in text:
        if text.count(BLOCK) != 1 or BLOCK + prior.BLOCK not in text:
            raise ValueError("Clinical MSc comparison hook has moved or is duplicated.")
        return raw
    if "Brunel owned September clinical MSc comparison" in text or "brunel.guarded_clinical_msc" in text:
        raise ValueError("A partial clinical MSc comparison hook needs review.")
    return prior.prior.prior.replace_text(raw, ((prior.BLOCK, BLOCK + prior.BLOCK),))


def changes(root):
    root = Path(root)
    if not prior.prior.prior.prior.connected(root):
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
            temporary = path.with_name(path.name + ".clinical-msc.tmp")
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
            raise ValueError("Clinical MSc hooks failed verification.")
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
