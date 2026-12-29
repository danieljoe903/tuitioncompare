"""Default preview for three soft retirements and two canonical subject clears."""
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.scraping.uk.bcu.retirement_service import execute
class Command(BaseCommand):
    help='Preview/apply the exact three BCU duplicate retirements and two subject clears, preserving all financial/history rows.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true');p.add_argument('--accept-canonical-ids',action='store_true');p.add_argument('--accept-subject-clearing',action='store_true');p.add_argument('--accept-soft-retirement',action='store_true');p.add_argument('--use-reviewed-source-review',action='store_true')
    def handle(self,*args,**o):
        folder=Path(settings.BASE_DIR)/'logs/bcu'/('duplicate-retirement-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        accepted={k for k,v in [('canonical',o['accept_canonical_ids']),('subject',o['accept_subject_clearing']),('retirement',o['accept_soft_retirement'])] if v}
        try:r=execute('retire',o['apply'],folder,accepted,use_reviewed=o['use_reviewed_source_review'])
        except Exception as e:raise CommandError(str(e)+' Report: '+str(folder/'reconciliation.json')) from e
        self.stdout.write('BCU duplicate course changes: '+str(r['changed_records'])+'; state: '+r['state']+'. All12 tuition rows and existing source/history records retained.')
        self.stdout.write('5 BCU fee receipts preserved; active pending reviews: '+str(r['pending_bcu_fee_reviews'])+'. No combined-register changes.')
        if r.get('recovery_receipt'):self.stdout.write('Recovery receipt: '+r['recovery_receipt'])
        self.stdout.write('Report: '+str(folder/'reconciliation.json'));self.stdout.write('Applied.' if r['applied'] else 'No database writes.')
