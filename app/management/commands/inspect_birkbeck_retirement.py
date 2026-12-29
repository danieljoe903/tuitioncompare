"""Inspect transitive, generic, textual and local file references without DB writes."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.scraping.uk.birkbeck import retirement_audit as A
class Command(BaseCommand):
    help='Deep read-only inspection for the two Birkbeck duplicate candidates; includes sources linked through tuition rows.'
    def add_arguments(self,p):p.add_argument('--use-reviewed-source-review',action='store_true')
    def handle(self,*args,**o):
        try:r=A.inspect(use_reviewed=o['use_reviewed_source_review'])
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/birkbeck'/('duplicate-deep-inspection-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json';target.write_text(json.dumps(A.clean(r),indent=2,ensure_ascii=False),encoding='utf-8')
        summary=dict(run_date=r['run_date'],linked_financial_records=r['linked_financial_records'],fee_guards=r['fee_guards'],database_reference_hits=r['database_references']['references'],file_reference_summary={'total_matching_files':len(r['file_references']['hits']),'preserved_review_or_archive_files':sum(x['classification']=='preserved_review_or_archive' for x in r['file_references']['hits']),'preserved_guarded_import_datasets':[x for x in r['file_references']['hits'] if x['classification']=='preserved_guarded_import_dataset'],'operational_matches':[x for x in r['file_references']['hits'] if x['classification']=='operational_reference']},file_scan_omissions=r['file_references']['omitted'],blockers=r['blockers'],external_reference_audit_complete=False,database_changes=False,combined_register_changed=False)
        self.stdout.write(json.dumps(summary,indent=2,ensure_ascii=False));self.stdout.write('Report: '+str(target));self.stdout.write('Read-only; no retirements. External systems/opaque payloads are not claimed inspected. All IDs and financial references will be retained.')
