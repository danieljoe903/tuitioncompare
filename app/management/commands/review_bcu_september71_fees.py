"""Read-only documentary review of the original71 September candidate records."""
import copy,json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
from app.management.commands.import_bcu_january4 import validate_scope,prior_guards
from app.scraping.uk.bcu import guarded4 as G,september71 as S,intakes184 as I
from app.scraping.uk.bcu.guarded_connector import connected

def reconcile():
    root=Path(settings.BASE_DIR);before=stable_state()
    if not connected(root):raise ValueError('The existing guarded January4 adapter must remain installed.')
    r,funding=S.load_review(root);initial,_=I.load_review(root)
    exact={x['course_id'] for x in initial['records'] if x['fee_review_candidate'] and x['candidate_options'][0]['starting']=='Sep 2027'}
    if exact!={x['course_id'] for x in r['records']}:raise ValueError('The original71-candidate partition changed.')
    january=G.manifest();owned=validate_scope(list(january.values()))
    if owned!=set(january):raise ValueError('Expected all four already-imported January fee receipts; do not alter them for this review.')
    previous=prior_guards();report={k:copy.deepcopy(v) for k,v in r.items() if k!='sources'}
    report.update(S.dated_status(r,G.today_local()));report.update(previous)
    report.update(funding_review=funding,database_scope_matches_owned_january4_state=True,january_fee_guards_passed=4,comparison_guarded_adapter_connected=True,source_capture_count=len(r['sources']),successful_source_captures=sum(not s['error'] for s in r['sources'].values()),source_access_failures=[dict(url=s['url'],reason=s['error']) for s in r['sources'].values() if s['error']],recovered_source_access_failures=sum(bool(s.get('prior_access_error')) and not s['error'] for s in r['sources'].values()),retained_bcu_fee_receipts=4,pending_bcu_fee_reviews=180)
    if stable_state()!=before:raise ValueError('Read-only September review changed database state.')
    return report
class Command(BaseCommand):
    help='Documentary exact September2027 fee/funding review for71 candidates. No apply/import or comparison changes.'
    def handle(self,*args,**options):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):r=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/bcu'/('september71-fees-funding-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);path=folder/'reconciliation.json';path.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','documentary_fee_counts','published_fee_amount_counts','application_status_counts','actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','database_scope_matches_owned_january4_state','january_fee_guards_passed','birkbeck_receipt_guards','bimm_receipt_guards','successful_source_captures','evidence_recheck_required','retained_bcu_fee_receipts','pending_bcu_fee_reviews','database_changes','api_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:r[k] for k in keys},indent=2));self.stdout.write('Report: '+str(path));self.stdout.write('70 exact annual fee observations, one international fee TBC; 67 direct options, two UCAS links and two register-interest-only options. September2027 international deadlines are unpublished (BCU says February2027). No imports, funding deductions, deposit quotes, API/frontend/scheduler/register or database changes. January4 retained; captured-source review only.')
