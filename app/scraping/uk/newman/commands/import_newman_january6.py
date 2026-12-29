"""Default preview: exact six January2027 one-year PGT course fees."""
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.scraping.uk.newman.six_service import execute
class Command(BaseCommand):
    help='Preview/apply the reviewed six Newman January2027 fees; no assumed applicant award or deposit;30November cutoff enforced.'
    def add_arguments(self,p):
        for flag in ['apply','accept-intake-change','acknowledge-november-cutoff','use-reviewed-source-review']:p.add_argument('--'+flag,action='store_true')
    def handle(self,*args,**o):
        folder=Path(settings.BASE_DIR)/'logs/newman'/('january6-import-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        self.stdout.write('Checking exact January routes, six-fee ownership and previous universities. January deposits/conditions date:30November2026.')
        try:r=execute(o['apply'],folder,o['accept_intake_change'],o['acknowledge_november_cutoff'],o['use_reviewed_source_review'])
        except Exception as exc:raise CommandError(str(exc)+' Report: '+str(folder/'reconciliation.json')) from exc
        self.stdout.write('Newman January6 changed records: '+str(r['changed_records'])+'; state: '+r['state']+'. Retained fee scopes: '+str(r['retained_newman_fee_receipts'])+'; active pending: '+str(r['pending_newman_fee_reviews'])+'.')
        self.stdout.write('GBP13,500 one-year full-time PGT course fee,2026/27. Automatic GBP5,500 Excellence reduction is calculated only for confirmed applicable applicant scope; no scholarship106 inheritance, guessed deposit or public delivery guarantee. No register changes.')
        self.stdout.write('Report: '+str(folder/'reconciliation.json'));self.stdout.write('Applied.' if r['applied'] else 'No database writes.')
