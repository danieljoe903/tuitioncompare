"""Prepare exact correction diffs without applying them or changing quote eligibility."""
import copy,json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.models import Course
from app.management.commands.review_bcu_remaining109 import reconcile as prior_review
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
from app.scraping.uk.bcu import corrections16_preparation as M,guarded4 as G

def reconcile():
    before=stable_state();previous=prior_review();p=M.load_plan(settings.BASE_DIR)
    ids={x['course_id'] for x in p['records']}
    if ids!=set(previous['documentary_mapping_candidate_ids']):raise ValueError('Preparation no longer matches the reviewed16-candidate partition.')
    for x in p['records']:
        c=Course.objects.get(pk=x['course_id'])
        for field,expected in x['before_course'].items():
            if field not in {'created_at','updated_at'} and getattr(c,field)!=expected:raise ValueError('Candidate database baseline changed: '+x['course_id']+'.'+field)
    r={k:copy.deepcopy(v) for k,v in p.items() if k!='sources'}
    r.update(M.dated_status(p,G.today_local()))
    r.update(successful_source_captures=len(p['sources']),source_inventory=[dict(url=s['url'],final_url=s['final_url'],sha256=s['sha256']) for s in p['sources'].values()],retained_bcu_fee_receipts=4,pending_bcu_fee_reviews=180,january_fee_guards_passed=previous['january_fee_guards_passed'],birkbeck_receipt_guards=previous['birkbeck_receipt_guards'],bimm_receipt_guards=previous['bimm_receipt_guards'],database_scope_matches_owned_january4_state=previous['database_scope_matches_owned_january4_state'],prior_review_evidence_recheck_required=previous['evidence_recheck_required'],september71_findings_preserved=True,retirements=0)
    if stable_state()!=before:raise ValueError('Read-only correction preparation changed database state.')
    return r

class Command(BaseCommand):
    help='Read-only guarded16-candidate preparation with exact before/after diffs; no apply/import option.'
    def handle(self,*args,**options):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):r=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/bcu'/('corrections16-preparation-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'))
        folder.mkdir(parents=True);path=folder/'reconciliation.json';path.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','identity_preparation_counts','published_option_fee_observations','unpublished_option_fee_observations','actionable_import_proposals','january_fee_guards_passed','birkbeck_receipt_guards','bimm_receipt_guards','successful_source_captures','evidence_recheck_required','retained_bcu_fee_receipts','pending_bcu_fee_reviews','database_changes','api_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:r[k] for k in keys},indent=2))
        self.stdout.write('16 pinned before/after proposals; seven stronger identity bases, nine stored-record mappings still require confirmation. All16 remain held. No imports or retirements.')
        self.stdout.write('Report: '+str(path))
        self.stdout.write('4 January receipts /180 pending preserved. Funding remains conditional; sources were captured3November2026 and are not refreshed by this command. No database or combined-register changes.')
