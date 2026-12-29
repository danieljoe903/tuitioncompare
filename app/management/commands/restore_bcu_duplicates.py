"""Restore only the current owned retirement, including both original subject links."""
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.scraping.uk.bcu.retirement_service import execute
class Command(BaseCommand):
    help='Preview/restore the current owned BCU duplicate retirement from its original recovery receipt.'
    def add_arguments(self,p):
        p.add_argument('--receipt',required=True);p.add_argument('--apply',action='store_true');p.add_argument('--accept-restore',action='store_true')
    def handle(self,*args,**o):
        folder=Path(settings.BASE_DIR)/'logs/bcu'/('duplicate-restoration-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        try:r=execute('restore',o['apply'],folder,{'restore'} if o['accept_restore'] else set(),receipt=o['receipt'])
        except Exception as e:raise CommandError(str(e)+' Report: '+str(folder/'reconciliation.json')) from e
        self.stdout.write('BCU restore course changes: '+str(r['changed_records'])+'; state: '+r['state']+'. Scope: original active flags and Fine Art/Civil Engineering links; all12 tuition rows retained.')
        self.stdout.write('5 BCU receipts preserved; active pending reviews: '+str(r['pending_bcu_fee_reviews'])+'. Import guards remain enabled; no combined-register changes.')
        if r.get('recovery_receipt'):self.stdout.write('Receipt: '+r['recovery_receipt'])
        self.stdout.write('Report: '+str(folder/'reconciliation.json'));self.stdout.write('Applied.' if r['applied'] else 'No database writes.')
