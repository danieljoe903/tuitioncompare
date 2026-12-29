"""Preview/apply exact restoration from a validated retirement receipt."""
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.scraping.uk.birkbeck.retirement_service import perform_restore
class Command(BaseCommand):
    help='Preview/restore original active flags and timestamps from an owned two-course retirement receipt. No financial/reference changes.'
    def add_arguments(self,p):p.add_argument('--receipt',required=True);p.add_argument('--apply',action='store_true')
    def handle(self,*args,**o):
        folder=Path(settings.BASE_DIR)/'logs/birkbeck'/('duplicate-restore-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        try:r=perform_restore(o['receipt'],folder,apply=o['apply'])
        except Exception as exc:raise CommandError(str(exc)+' Logs: '+str(folder)) from exc
        self.stdout.write('Course restore changes: '+str(r['changed_records'])+'; state: '+r['state']+'. No financial rows or references moved.');self.stdout.write('Receipt: '+r['receipt_path']);self.stdout.write('Applied.' if r['state']=='restored' else 'Preview/no-op; no database writes.')
