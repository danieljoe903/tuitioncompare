"""Add the Bournemouth September comparison guard and retain the original view."""
import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from app.scraping.uk.bournemouth.september35_connector import patch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    options = parser.parse_args()
    path = ROOT / 'app/views.py'
    old = path.read_bytes()
    new = patch(old)
    if new == old:
        print('Bournemouth September comparison guard is installed.')
        return
    if not options.apply:
        print('Preview: guard all 45 reviewed Bournemouth September routes.')
        return
    folder = ROOT / 'logs/bournemouth' / ('september35-connector-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    (folder / 'views.py').write_bytes(old)
    temp = folder / 'updated-views.tmp'
    temp.write_bytes(new)
    if path.read_bytes() != old:
        raise RuntimeError('Comparison source changed during installation.')
    os.replace(temp, path)
    print(f'Bournemouth September comparison guard installed. Backup: {folder / "views.py"}')


if __name__ == '__main__':
    main()
