"""Read-only availability review of original 53 plus guarded W410 if installed."""
import json
from pathlib import Path
from collections import Counter
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now
from app.models import Tuition,TuitionSource
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm.intake_availability import plan,status_for
from app.scraping.uk.bimm.w410 import CID
# BIMM three advertised routes v1
from app.scraping.uk.bimm.documentary2027 import CID as DOC_ID
class Command(BaseCommand):
    help='Audit original 53 BIMM scopes and verified W410, without database writes.'
    def handle(self,*args,**options):
        p=plan();specs=comparison_manifest();original={r['course_id'] for r in p['records']}
        if len(original)!=53 or set(specs)-{CID,DOC_ID}!=original:raise CommandError('BIMM verified inventory differs; refresh assessment.')
        decisions=[];pending=[]
        for cid,s in sorted(specs.items()):
            rows=list(Tuition.objects.filter(course_id=cid,residency='INTL'));src=TuitionSource.objects.filter(tuition=rows[0]).first() if len(rows)==1 else None
            error=fee_error(rows[0],src) if len(rows)==1 else 'Missing or ambiguous fee.'
            if error:
                if cid==DOC_ID:pending.append(cid);continue
                raise CommandError(cid+': fee evidence guard failed.')
            decision=status_for(cid,s)
            if not decision:raise CommandError(cid+': missing availability review.')
            decisions.append(decision)
        report={'records':decisions,'effective_counts':dict(Counter(r['status'] for r in decisions)),'fee_guards_passed':len(decisions),'pending_additional_routes':pending,'eligible_for_current_comparison':sum(r['eligible_for_current_comparison'] for r in decisions),'database_changes':False,'combined_register_changed':False}
        folder=Path(settings.BASE_DIR)/'logs/bimm'/('intake53-audit-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json';target.write_text(json.dumps(report,indent=2),encoding='utf-8')
        self.stdout.write(json.dumps({k:v for k,v in report.items() if k!='records'},indent=2));self.stdout.write('Report: '+str(target))
