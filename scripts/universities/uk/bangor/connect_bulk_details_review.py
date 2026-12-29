"""Add applied-detail reasons to the existing read-only reconciliation command."""
import argparse
import hashlib
from pathlib import Path
from datetime import datetime, timezone

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--apply', action='store_true'); options = parser.parse_args()
    root = Path(__file__).resolve().parents[4]
    path = root / 'app/scraping/uk/bangor/commands/reconcile_bangor_review_list.py'
    before = path.read_text(encoding='utf-8-sig')
    marker = '# Bangor applied bulk-detail review v2'
    if marker in before:
        if 'reason_info=reviewed_detail_reason(c, raw) or reason_info' not in before:
            raise SystemExit('Existing integration is incomplete; no file changed.')
        print('Applied-detail review integration: unchanged'); return
    import_line = 'from app.scraping.uk.bangor.review_reconciliation import REVIEW_REASONS,classify,summarize'
    branch = "            if state=='verified_fee':reason='Current international fee passes the Bangor comparison guard.';category='verified_fee'"
    old_note = "'Fifteen undergraduate September 2027 fee reviews remain outstanding until applicable fees are confirmed.',"
    if any(before.count(x) != 1 for x in [import_line, branch, old_note]):
        raise SystemExit('Reconciliation source differs from the supplied project. No file changed; return the current file for review.')
    after = before.replace(import_line, import_line + '\n' + marker + '\nfrom app.scraping.uk.bangor.bulk_details_v2 import reviewed_detail_reason')
    after = after.replace(branch, '            reason_info=reviewed_detail_reason(c, raw) or reason_info\n' + branch)
    after = after.replace(old_note, "str(summary['pending_by_category'].get('undergraduate_2027_fee_pending',0))+' undergraduate September 2027 fee reviews remain outstanding until applicable fees are confirmed.',")
    compile(after, str(path), 'exec')
    print('Applied-detail review integration: update')
    if options.apply:
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup = root / 'script_backups' / ('bangor-bulk-details-v2-' + stamp) / 'reconcile_bangor_review_list.py'
        backup.parent.mkdir(parents=True, exist_ok=False); backup.write_bytes(path.read_bytes())
        path.write_text(after, encoding='utf-8')
        print('Applied. Backup:', backup)
    else: print('Preview only. Use --apply to install the integration.')

if __name__ == '__main__': main()
