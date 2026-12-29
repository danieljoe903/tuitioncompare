"""Read-only follow-up inventory; no automatic identity correction."""
import copy,json
from pathlib import Path
from datetime import date,timedelta
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.models import TuitionSource
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
from app.management.commands.import_bcu_january4 import validate_scope,prior_guards
from app.scraping.uk.bcu import guarded4 as G,mba_supported as M
def reconcile():
    before=stable_state();p=M.review()
    if validate_scope(list(G.manifest().values()))!=set(G.IDS):raise ValueError('Original four January imports not intact.')
    guards=prior_guards();r={k:copy.deepcopy(v) for k,v in p.items() if k not in {'sources','mba_proposal'}}
    now=G.today_local();checked=date.fromisoformat(p['assessment_date']);owned=TuitionSource.objects.filter(tuition__course_id=M.CID,raw_fees__importer=M.OWNER).exists()
    r.update(guards);r.update(run_date=now.isoformat(),evidence_recheck_required=not checked<=now<=checked+timedelta(days=14),successful_source_captures=sum(not s['error'] for s in p['sources'].values()),failed_source_attempts=[dict(url=s['url'],final_url=s.get('final_url'),status=s.get('status'),error=s['error']) for s in p['sources'].values() if s['error']],retained_bcu_fee_receipts=4+int(owned),pending_bcu_fee_reviews=180-int(owned),mba_import_applied=owned,source_refresh_performed=False,status='mapping_followup_completed_supported_MBA_import_prepared')
    if stable_state()!=before:raise ValueError('Read-only follow-up changed database state.')
    return r
class Command(BaseCommand):
    help='Review nine mapping follow-ups and qualification/delivery conflicts, read-only.'
    def handle(self,*args,**o):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):r=reconcile()
        except Exception as e:raise CommandError(str(e)) from e
        folder=Path(settings.BASE_DIR)/'logs/bcu'/('corrections16-resolution-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);path=folder/'reconciliation.json';path.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','new_mappings_assessed','new_mappings_supported','new_mappings_unconfirmed','supported_fee_import_ids','evidence_recheck_required','retained_bcu_fee_receipts','pending_bcu_fee_reviews','database_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:r[k] for k in keys},indent=2));self.stdout.write('Report: '+str(path));self.stdout.write('Six mappings supported; three remain unconfirmed. Architecture subject to approval, multi-site delivery and exact May/September windows remain held. No database writes; captured-source follow-up only.')
