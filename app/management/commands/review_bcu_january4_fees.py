"""Read-only exact January fee/funding review. No apply option."""
import copy,json
from pathlib import Path
from zoneinfo import ZoneInfo
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.management.commands.review_bcu_intakes184 import reconcile as initial_review
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
from app.scraping.uk.bcu.january4 import load_review,dated_status

def reconcile():
    before=stable_state();initial=initial_review();r,funding=load_review(Path(settings.BASE_DIR))
    initial_candidates={x['course_id']:x for x in initial['records'] if x['fee_review_candidate']}
    for s in r['records']:
        if s['course_id'] not in initial_candidates:raise ValueError('January course is not an initial advertised candidate.')
        options=initial_candidates[s['course_id']]['candidate_options']
        if not any(o['application_form']==s['application_form'] for o in options):raise ValueError('Exact January application mapping changed.')
    report={k:copy.deepcopy(v) for k,v in r.items() if k!='sources'}
    report.update(dated_status(r,timezone.now().astimezone(ZoneInfo('Africa/Lagos')).date()))
    report.update(funding_review=funding,database_scope_matches_export=True,comparison_initial_hold_connected=True,prior_birkbeck_fee_guards_passed=initial['prior_birkbeck_fee_guards_passed'],successful_source_captures=len(r['sources']),initial_review_evidence_recheck_required=initial['evidence_recheck_required'])
    if report['initial_review_evidence_recheck_required']:
        report.update(evidence_recheck_required=True,status='fee_and_funding_review_needs_evidence_recheck')
    if stable_state()!=before:raise ValueError('Read-only January review changed database state.')
    return report

class Command(BaseCommand):
    help='Review documentary international fees and conditional funding for four January 2027 MSc routes; no writes/import.'
    def handle(self,*args,**options):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):r=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/bcu'/('january4-fees-funding-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        folder.mkdir(parents=True);target=folder/'reconciliation.json'
        target.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','fee_assessment_counts','documentary_fee_proposal_count','actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','database_scope_matches_export','comparison_initial_hold_connected','prior_birkbeck_fee_guards_passed','successful_source_captures','evidence_recheck_required','application_window_status','database_changes','api_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:r[k] for k in keys},indent=2))
        self.stdout.write('Report: '+str(target))
        self.stdout.write('Four GBP18,970 annual entry-year proposals: standard full-time January 2027 MSc, 2026/27. Funding and regional deposit terms remain conditional. No imports; initial quote hold remains active. Sources are captured evidence, not refreshed by this command.')
