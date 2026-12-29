"""Preview/install the exact reviewed index refresh, only before41 import."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection,transaction
from app.models import University
from django.utils import timezone
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import save
from app.scraping.uk.brunel import owned41 as O,index_review_20261108 as Update
class Command(BaseCommand):
    help='Review/apply the8November scholarship-index capture update; no database writes or expiry extension.'
    def add_arguments(self,parser):parser.add_argument('--apply',action='store_true')
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);folder=root/'logs/brunel'/('index-review-20261108-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                items=Update.changes(root)
                with transaction.atomic():
                    if options['apply'] and items:University.objects.select_for_update().get(pk='UK015')
                    _,state=O.read_state(root,O.today_local())
                    if items:
                        Update.require(state=='ready','This refresh is only for the unimported106-row state. Existing receipts require a separate owned update.')
                        report=Update.install(root,folder,apply=options['apply'])
                    else:report=dict(state='already_updated',changed_files=0,database_changes=False,evidence_dates_extended=False)
                report['database_import_state']=state
            save(folder/'reconciliation.json',report)
        except Exception as exc:
            save(folder/'failure.json',dict(error=str(exc),database_changes=False))
            raise CommandError(str(exc)+' Review folder: '+str(folder)) from exc
        self.stdout.write(json.dumps(report,indent=2,ensure_ascii=False))
        self.stdout.write('Review: '+str(folder/'reconciliation.json'))
        self.stdout.write('Only the reviewed general index snapshot and its plan pin are updated.41 proposals,all specific-source checks,funding holds and14November expiry retained. No database writes.')
