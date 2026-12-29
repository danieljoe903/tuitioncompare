"""Read-only109-route review; no corrections, imports or retirements."""
import copy,json
from pathlib import Path
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.management.commands.review_bcu_september71_fees import reconcile as september_review
from app.management.commands.audit_birkbeck_handoff import stable_state,readonly
from app.scraping.uk.bcu import remaining109 as R,guarded4 as G,intakes184 as I
from app.scraping.uk.birkbeck import retirement_audit as A

def references(pair):
    ids=pair['course_ids'];ts=Tuition.objects.filter(course_id__in=ids);tids=list(ts.values_list('pk',flat=True));result=[]
    for model in apps.get_models(include_auto_created=True):
        if model._meta.proxy or not model._meta.managed:continue
        for field in model._meta.fields:
            if not field.is_relation or field.related_model not in {Course,Tuition}:continue
            targets=ids if field.related_model is Course else tids
            q=model._base_manager.filter(**{field.attname+'__in':targets})
            result.append(dict(model=model._meta.label,field=field.name,target_model=field.related_model._meta.label,**A.table_hash(q)))
    source_q=TuitionSource.objects.filter(tuition_id__in=tids);audits=TuitionUpdateAudit.objects.filter(course_identifier__in=ids)
    return dict(course_ids=ids,active_ids=list(Course.objects.filter(pk__in=ids,is_active=True).values_list('pk',flat=True)),tuition_ids=tids,financial_rows=A.table_hash(ts),source_rows=A.table_hash(source_q),course_identifier_audit_rows=A.table_hash(audits),direct_foreign_key_inventory=result,retirement_authorized=False,reference_review_complete=False,remaining_reference_checks='Operational CSV/files, JSON/text references and any indirect operational dependencies still need bounded review before a separate reversible-retirement proposal. No canonical row is chosen here.')

def reconcile():
    root=Path(settings.BASE_DIR);before=stable_state();previous=september_review();r=R.load_review(root);initial,_=I.load_review(root)
    ids={x['course_id'] for x in r['records']}
    if ids!={x['course_id'] for x in initial['records'] if not x['fee_review_candidate']}:raise ValueError('Original remaining109 partition changed.')
    if ids&set(G.manifest()) or ids&{x['course_id'] for x in previous['records']}:raise ValueError('Reviewed sets overlap.')
    report={k:copy.deepcopy(v) for k,v in r.items() if k!='sources'};report.update(R.dated_status(r,G.today_local()))
    report.update(database_scope_matches_owned_january4_state=previous['database_scope_matches_owned_january4_state'],january_fee_guards_passed=previous['january_fee_guards_passed'],birkbeck_receipt_guards=previous['birkbeck_receipt_guards'],bimm_receipt_guards=previous['bimm_receipt_guards'],retained_bcu_fee_receipts=4,pending_bcu_fee_reviews=180,september71_findings_preserved=True,september71_evidence_recheck_required=previous['evidence_recheck_required'],successful_source_captures=sum(not s['error'] for s in r['sources'].values()),source_access_failures=[dict(url=s['url'],reason=s['error']) for s in r['sources'].values() if s['error']],duplicate_reference_results=[references(p) for p in r['duplicate_pairs']])
    if stable_state()!=before:raise ValueError('Read-only109 review unexpectedly changed database state.')
    return report
class Command(BaseCommand):
    help='Assess109 remaining BCU identities/admissions routes and bounded duplicate references; read-only, no apply option.'
    def handle(self,*args,**options):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):r=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/bcu'/('remaining109-review-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);path=folder/'reconciliation.json';path.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','assessment_counts','candidate_international_unavailability_count','candidate_banner_panel_conflict_count','actionable_import_proposals','retirements','database_scope_matches_owned_january4_state','january_fee_guards_passed','birkbeck_receipt_guards','bimm_receipt_guards','successful_source_captures','evidence_recheck_required','retained_bcu_fee_receipts','pending_bcu_fee_reviews','database_changes','api_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:r[k] for k in keys},indent=2));self.stdout.write('Documentary mapping/correction candidates: '+str(len(r['documentary_mapping_candidate_ids']))+'; possible duplicate pairs: '+str(len(r['duplicate_pairs']))+'. These are not approved imports or retirements.');self.stdout.write('Report: '+str(path));self.stdout.write('4 January fee receipts /180 pending unchanged; completed September71 findings preserved. Source files are captured evidence, not refreshed by this command. No course, tuition, funding, API, frontend, scheduler, combined-register or database changes.')
