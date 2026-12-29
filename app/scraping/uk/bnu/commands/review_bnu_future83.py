"""Read-only review of the 83 matched BNU future-intake alternatives."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone
from app.scraping.uk.bnu import matched88 as E, future83 as F
from app.scraping.uk.bnu.commands.preview_bnu_matched88 import preview


def review(root, *, fetch=E.fetch_source, use_reviewed=False):
    today = E.today_local()
    plan = E.load(root)
    result = preview(root, fetch=fetch, use_reviewed=use_reviewed)
    E.require(E.today_local() == today, 'The local assessment date changed during review.')
    return F.assess(plan, result, today)


class Command(BaseCommand):
    help = 'Read-only future-intake and international-availability review for 83 BNU records.'

    def add_arguments(self, parser):
        parser.add_argument('--use-reviewed-source-review', action='store_true',
                            help='Use unexpired dated evidence for network failures, HTTP 403 or HTTP 429 only.')

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / 'logs/bnu' / ('future83-review-' + timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        folder.mkdir(parents=True)
        try:
            connection.ensure_connection()
            report = review(root, use_reviewed=options['use_reviewed_source_review'])
            path = folder / 'reconciliation.json'
            path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        except Exception as exc:
            (folder / 'failure.json').write_text(json.dumps({'error': str(exc), 'database_changes': False}), encoding='utf-8')
            raise CommandError(f'{exc} Report folder {folder}') from exc
        self.stdout.write(json.dumps({k:v for k,v in report.items() if k not in {'records','source_checks'}}, indent=2))
        self.stdout.write(f'Report {path}')
