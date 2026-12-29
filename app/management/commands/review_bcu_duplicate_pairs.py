"""Inspect three MRes pairs and bounded local references, without selecting/retiring rows."""
import copy,json
from pathlib import Path
from datetime import date
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.management.commands.import_bcu_january4 import validate_scope,prior_guards
from app.scraping.uk.bcu import guarded4 as G,mba_supported as M,duplicate_pairs as P,duplicate_references as D
from app.scraping.uk.birkbeck import retirement_audit as A
def reconcile():
    before=stable_state();p=P.load(settings.BASE_DIR);blockers=[];guards={};now=G.today_local();pairs=[]
    try:
        if validate_scope(list(G.manifest().values()))!=set(G.IDS):raise ValueError('Four original BCU January receipts not owned.')
        t=Tuition.objects.select_related('course').get(course_id=M.CID,residency='INTL');src=TuitionSource.objects.get(tuition=t);checked=date.fromisoformat(src.raw_fees['evidence']['checked_on'])
        if checked>now or M.fee_error(t,src,today=checked):raise ValueError('The imported MBA scope/receipt changed.')
        guards.update(bcu_fee_receipts_passed=5,full_bcu_scope_guard_passed=True)
    except Exception as e:guards.update(bcu_fee_receipts_passed=None,full_bcu_scope_guard_passed=False,scope_error=str(e));blockers.append('BCU scope/receipt reconciliation requires review: '+str(e))
    try:guards.update(prior_guards())
    except Exception as e:guards.update(prior_guard_error=str(e));blockers.append('Prior university receipt guard needs review: '+str(e))
    dated=P.dated(p,now)
    if dated['evidence_recheck_required']:blockers.append('Dated identity evidence requires a fresh source review.')
    targets=D.target_sets();finance=D.financial(targets)
    for pair in p['pairs']:
        x=copy.deepcopy(pair);current=A.clean(list(Course.objects.filter(pk__in=pair['course_ids']).order_by('pk').values()));x['current_courses']=current
        byid={c['course_id']:c for c in current};bases={c['course_id']:c for c in pair['baseline_courses']}
        if set(byid)!=set(bases):blockers.append(pair['subject']+': course row missing.')
        for cid,c in byid.items():
            if not c['is_active']:blockers.append(cid+': already inactive; review current state before any proposal.')
            if c!=bases[cid]:blockers.append(cid+': differs from the captured baseline; inspect current fields before any proposal.')
            if finance[cid]['identifier_history_without_matching_tuition'] or any(a['identifier_differs_from_linked_course'] for a in finance[cid]['history_records']):blockers.append(cid+': audit identifier/tuition linkage needs review.')
            if finance[cid]['source_hash']['rows']:blockers.append(cid+': linked TuitionSource scope requires individual review before canonical selection.')
        x['field_differences']={k:{cid:c.get(k) for cid,c in byid.items()} for k in ['title','level','subject_id','duration','location','start_year','start_month','work_placement','ucas_cao_code','course_url'] if len({json.dumps(c.get(k),sort_keys=True) for c in current})>1}
        if {'level','subject_id'}&set(x['field_differences']):blockers.append(pair['subject']+': approve canonical level/subject classification before choosing a retirement direction.')
        x['financial_review']={cid:finance[cid] for cid in pair['course_ids']}
        x['subject_names']={c.pk:(c.subject.name if c.subject_id else None) for c in Course.objects.filter(pk__in=pair['course_ids']).select_related('subject')}
        x['legacy_financial_conflicts']={res:[dict(course_id=cid,**{k:t[k] for k in ['tuition_id','tuition_fee','legacy_scholarship','legacy_deposit','currency']}) for cid in pair['course_ids'] for t in finance[cid]['tuition_rows'] if t['residency']==res] for res in ['INTL','EU']}
        for res,rows in x['legacy_financial_conflicts'].items():
            if len({(a['tuition_fee'],a['legacy_scholarship'],a['legacy_deposit'],a['currency']) for a in rows})>1:blockers.append(pair['subject']+': review conflicting '+res+' legacy financial rows and approve preservation without transfer; these are not current verified quotes.')
        x['baseline_tuition_ids_preserved']={t['id'] for t in pair['baseline_tuitions']}=={t['tuition_id'] for cid in pair['course_ids'] for t in finance[cid]['tuition_rows']}
        if not x['baseline_tuition_ids_preserved']:blockers.append(pair['subject']+': tuition row inventory differs from baseline.')
        x['next_action']='Resolve PG/MRES classification and subject links; review every operational reference/importer and linked financial/source/history scope. Then prepare a separate explicit canonical/retire-ID proposal with row-preserving soft retirement and a guarded recovery receipt. No fee, scholarship or deposit is transferred or approved here.'
        pairs.append(x)
    db=D.database(targets);files=D.files(settings.BASE_DIR,targets);blockers.extend(db['blockers']);blockers.extend(files['blockers'])
    receipt_count=TuitionSource.objects.filter(tuition__course__university_id='UK012',tuition__residency='INTL',raw_fees__importer__in=[G.OWNER,M.OWNER]).count()
    report=dict(university_id='UK012',assessment_date=p['assessment_date'],**dated,pairs_assessed=3,records_assessed=6,pairs=pairs,linked_reference_targets=targets,fee_guards=guards,database_references=db,file_references=files,blockers=sorted(set(blockers)),canonical_selection_approved=False,canonical_ids=[],retire_ids=[],retirements=0,retirement_proposal_ready=False,database_changes=False,api_changes=False,frontend_changes=False,scheduler_changes=False,combined_register_changed=False,retained_bcu_fee_receipts=receipt_count,pending_bcu_fee_reviews=Course.objects.filter(university_id='UK012',is_active=True).count()-receipt_count,expected_retained_bcu_fee_receipts=5,expected_pending_bcu_fee_reviews=179,scope_limits='Bounded installed/unmanaged database relations, explicit course-ID/typed JSON references, decoded active DB sessions and local project text files. External systems, opaque payloads, arbitrary untyped numeric references and excluded paths are not claimed inspected.',status='reference_review_completed_retirement_not_approved')
    if stable_state()!=before:raise ValueError('Read-only duplicate inspection changed database state.')
    return report
class Command(BaseCommand):
    help='Read-only inspection of three BCU MRes pairs, including indirect tuition/source/history references. No apply flag.'
    def handle(self,*args,**o):
        folder=Path(settings.BASE_DIR)/'logs/bcu'/('duplicate-pairs-review-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);path=folder/'reconciliation.json'
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(D.readonly):r=reconcile()
        except Exception as e:
            path.write_text(json.dumps(dict(error=str(e),status='reference_review_incomplete',retirement_proposal_ready=False,database_changes=False,combined_register_changed=False),indent=2)+'\n',encoding='utf-8');raise CommandError(str(e)+' Report: '+str(path)) from e
        path.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        summary={k:r[k] for k in ['pairs_assessed','records_assessed','assessment_date','run_date','evidence_recheck_required','fee_guards','retained_bcu_fee_receipts','pending_bcu_fee_reviews','canonical_selection_approved','retirements','retirement_proposal_ready','database_changes','combined_register_changed','status']}
        summary.update(database_reference_groups=len(r['database_references']['references']),operational_file_references=sum(x['classification']=='operational_reference' for x in r['file_references']['hits']),possible_dataset_readers=len(r['file_references']['possible_dataset_readers']),blocker_count=len(r['blockers']))
        self.stdout.write(json.dumps(summary,indent=2));self.stdout.write('Report: '+str(path));self.stdout.write('All six rows, financial/source records and history retained. No canonical row selected and no retirement proposed. Review field conflicts, linked records and operational CSV/importer references in the report. Sources are captured evidence; this command does not refresh live pages.')
