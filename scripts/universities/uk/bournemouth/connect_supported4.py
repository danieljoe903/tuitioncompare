"""Install four-course hooks with exact backups and rollback on file errors."""
import argparse
import ast
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from app.scraping.uk.bournemouth.supported4_connector import patch as view_patch

PRIOR = '''        state = inspect(plan, proposals, snapshot, root, today)'''
PRIOR_NEW = '''        # Bournemouth supported4 ownership normalization v1
        from app.scraping.uk.bournemouth.commands.import_bournemouth_supported4 import normalize_owned
        normal = normalize_owned(snapshot, root, today)
        state = inspect(plan, proposals, normal, root, today)'''
PREP = '''        check_inventory(plan['records'], snapshot)'''
PREP_NEW = '''        # Bournemouth supported4 preparation normalization v1
        from app.scraping.uk.bournemouth.commands.import_bournemouth_supported4 import normalize_owned
        check_inventory(plan['records'], normalize_owned(snapshot, root, today))'''


def insert(raw, old, new):
    text = raw.decode('utf-8')
    normalized = text.lstrip('\ufeff').replace('\r\n', '\n')
    ast.parse(normalized)
    if normalized.count(new) == 1:
        return raw
    if normalized.count(old) != 1 or 'supported4 ownership normalization' in normalized or 'supported4 preparation normalization' in normalized:
        raise ValueError('Expected the original reviewed command anchor.')
    ending = '\r\n' if '\r\n' in text else '\n'
    updated = text.replace(old.replace('\n', ending), new.replace('\n', ending), 1).encode('utf-8')
    if updated == raw:
        raise ValueError('Mixed line endings at command anchor.')
    ast.parse(updated.decode('utf-8-sig'))
    return updated


def changes(root):
    paths = [
        root / 'app/views.py',
        root / 'app/scraping/uk/bournemouth/commands/import_bournemouth_september35.py',
        root / 'app/scraping/uk/bournemouth/commands/prepare_bournemouth_guarded7.py',
    ]
    raw = [p.read_bytes() for p in paths]
    updated = [view_patch(raw[0]), insert(raw[1], PRIOR, PRIOR_NEW), insert(raw[2], PREP, PREP_NEW)]
    return [(p, old, new) for p, old, new in zip(paths, raw, updated) if old != new]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    opts = parser.parse_args()
    items = changes(ROOT)
    if not items:
        print('Bournemouth supported4 hooks are installed.')
        return
    if not opts.apply:
        print('Preview: install the four-course comparison and ownership hooks.')
        return
    folder = ROOT / 'logs/bournemouth' / ('supported4-connector-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    for path, old, new in items:
        target = folder / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(old)
    done = []
    try:
        for path, old, new in items:
            if path.read_bytes() != old:
                raise ValueError('Project source changed during installation.')
            temp = path.with_name(path.name + '.supported4.tmp')
            temp.write_bytes(new)
            os.replace(temp, path)
            done.append((path, old, new))
    except Exception:
        for path, old, new in reversed(done):
            if path.read_bytes() == new:
                path.write_bytes(old)
        raise
    print(f'Bournemouth supported4 hooks installed. Backups: {folder}')


if __name__ == '__main__':
    main()
