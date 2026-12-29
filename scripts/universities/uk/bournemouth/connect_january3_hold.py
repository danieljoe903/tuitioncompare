"""Add the Bournemouth January comparison hold and retain the original view."""
import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from app.scraping.uk.bournemouth.connector import patch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    options = parser.parse_args()
    path = ROOT / 'app/views.py'
    old = path.read_bytes()
    new = patch(old)
    if new == old:
        print('Bournemouth January3 comparison hold is installed.')
        return
    if not options.apply:
        print('Preview: add the Bournemouth hold for C_UK014_95, C_UK014_97 and C_UK014_98.')
        return
    folder = ROOT / 'logs/bournemouth' / ('january3-connector-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    (folder / 'views.py').write_bytes(old)
    temp = folder / 'updated-views.tmp'
    temp.write_bytes(new)
    if path.read_bytes() != old:
        raise RuntimeError('Comparison source changed during installation.')
    os.replace(temp, path)
    print(f'Bournemouth January3 comparison hold installed. Backup: {folder / "views.py"}')


if __name__ == '__main__':
    main()
