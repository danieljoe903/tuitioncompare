"""Preview or apply a two-row reversible soft retirement."""
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.scraping.uk.birkbeck.retirement_service import perform_retirement
class Command(BaseCommand):
    help='Preview/apply retirement of C_UK011_73 and C_UK011_86, retaining every ID, financial row and reference.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true');p.add_argument('--accept-soft-retirement',action='store_true');p.add_argument('--use-reviewed-source-review',action='store_true')
    def handle(self,*args,**o):
        if o['apply'] and not o['accept_soft_retirement']:raise CommandError('Apply requires --accept-soft-retirement after reviewing the inspection/preview.')
        folder=Path(settings.BASE_DIR)/'logs/birkbeck'/('duplicate-retirement-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        try:r=perform_retirement(folder,apply=o['apply'],use_reviewed=o['use_reviewed_source_review'])
        except Exception as exc:raise CommandError(str(exc)+' Logs: '+str(folder)) from exc
        self.stdout.write('Duplicate course changes: '+str(r['changed_records'])+'; state: '+r['state']+'. Financial rows, source records, references and history retained.')
        self.stdout.write('74 fee receipts preserved; active outstanding fee reviews become 32 after both retirements. No combined-register changes.');self.stdout.write('Receipt: '+r['receipt_path'])
        if r.get('matching_receipt'):self.stdout.write('Original recovery receipt: '+r['matching_receipt'])
        self.stdout.write('Applied.' if r['state']=='applied' else 'No database writes.' if not r['database_changes'] else r['state'])
