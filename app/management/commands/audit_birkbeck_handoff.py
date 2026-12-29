"""Audit Birkbeck, preserve ten earlier universities, and export the next school."""
import contextlib,hashlib,io,json,re,runpy,unittest
from collections import Counter
from datetime import date
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.db.models import Q
from django.test import RequestFactory
from django.urls import resolve
from django.utils import timezone
from app.models import University,Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.management.commands.review_birkbeck_remaining32 import reconcile,stable_state
from app.scraping.uk.birkbeck import core as B,retirement_audit as A,retirement_service as S
from app.scraping.uk.birkbeck.remaining32_review import load_review,REL,REVIEW_SHA
from app.scraping.uk.birkbeck.handoff import UID,validate_previous,merge_json,merge_register,section,write_registers,require_no_pending_update

TEST_SHA={
 'test_retirement.py':'12df9568fe014b267b64294674b41c7e86f76a40c528ec1040f8b970a171f081',
 'test_csv_import_guard.py':'d92041d25c28114540b664fe94bf938e3ddbf2bf583ffce350a1a0c2806bf4c6',
 'test_remaining32.py':'4ef8b1485d174ee1f18f66e49e19d400b98843d16ec65c625f426b6ad0a1cfde',
 'test_remaining32_evidence.py':'bd53791a8e3c6f5de39fc78af6cb884ebd0085dcce1c63e2bcaf83e7dfc4c44a'}
def text_bytes(v):return (json.dumps(A.clean(v),ensure_ascii=False,indent=2)+'\n').encode('utf-8')
def save(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(text_bytes(value))
def readonly(execute,sql,params,many,context):
    if not re.match(r'^\s*(SELECT|PRAGMA|EXPLAIN)\b',sql,re.I):raise ValueError('Audit attempted non-read database SQL: '+sql[:100])
    return execute(sql,params,many,context)
def export_school(uid):
    courses=Course.objects.filter(university_id=uid);ts=Tuition.objects.filter(course__university_id=uid)
    return A.clean(dict(database_changes=False,university_id=uid,university=University.objects.filter(pk=uid).values().get(),courses=list(courses.order_by('pk').values()),tuitions=list(ts.order_by('pk').values()),sources=list(TuitionSource.objects.filter(tuition__in=ts).order_by('pk').values()),tuition_update_audits=list(TuitionUpdateAudit.objects.filter(Q(tuition__in=ts)|Q(course_identifier__in=courses.values('pk'))).distinct().order_by('pk').values()),scholarships=list(Scholarship.objects.filter(university_id=uid).order_by('pk').values()),scholarship_rules=list(ScholarshipRule.objects.filter(scholarship__university_id=uid).order_by('pk').values()),deposit_policies=list(DepositPolicy.objects.filter(university_id=uid).order_by('pk').values())))
def run_checks(root):
    results=[]
    for name,expected in [('test_retirement.py',150),('test_remaining32.py',68),('test_csv_import_guard.py',0),('test_remaining32_evidence.py',0)]:
        path=root/'scripts/universities/uk/birkbeck'/name;code=path.read_text(encoding='utf-8-sig').replace('\r\n','\n');h=hashlib.sha256(code.encode()).hexdigest()
        if h!=TEST_SHA[name]:raise ValueError('Required validation script differs from reviewed version: '+str(path))
        output=io.StringIO();namespace={'__name__':'birkbeck_handoff_validation','__file__':str(path)};tests=0
        with contextlib.redirect_stdout(output),contextlib.redirect_stderr(output):
            exec(compile(code,str(path),'exec'),namespace)
            if name=='test_remaining32_evidence.py':
                suite=unittest.defaultTestLoader.loadTestsFromTestCase(namespace['EvidenceChecks']);result=unittest.TextTestRunner(stream=output,verbosity=1).run(suite);tests=result.testsRun
                if tests!=8 or not result.wasSuccessful():raise ValueError('Remaining32 evidence tests failed: '+output.getvalue())
        if namespace.get('calls',0)!=expected or (not tests and 'PASS:' not in output.getvalue()):raise ValueError('Unexpected validation result: '+name)
        results.append(dict(script=str(path.relative_to(root)),normalized_sha256=h,real_comparison_api_calls=expected,evidence_tests=tests,output=output.getvalue()))
    return results

def effective_comparison(specs):
    factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');records=[]
    for cid,s in specs.items():
        c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');src=TuitionSource.objects.get(tuition=t)
        q=dict(destination='UK',programme=c.level,subject=c.title,comparison_basis='annual',study_mode=s['study_mode'],delivery=s['delivery'])
        request=factory.get('/api/compare-tuition/',q);request.session={};response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
        if response.status_code!=200:raise ValueError(cid+': effective comparison failed.')
        rows=[row for row in json.loads(response.content)['results'] if row['course_id']==cid]
        if len(rows)!=1:raise ValueError(cid+': current comparison scope missing or ambiguous.')
        row=rows[0];reason=B.fee_error(t,src);selection=B.selection_error(request,cid)
        if row['fee_available']:
            if reason or selection or B.money(row['tuition_fee'])!=s['amount'] or B.money(row['net_tuition'])!=s['amount'] or B.money(row['scholarship'])!='0.00' or row.get('tuition_deposit') is not None:raise ValueError(cid+': current quote disagrees with the saved guards.')
        else:
            if not (reason or selection):raise ValueError(cid+': current comparison suppressed without a known fee/selection guard.')
            if any(row.get(k) is not None for k in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']):raise ValueError(cid+': unavailable quote leaked monetary values.')
        if row['eligibility_questions']!={'scholarship':[],'deposit':[]}:raise ValueError('Comparison must not add eligibility questions.')
        records.append(dict(course_id=cid,title=c.title,spec=s,evidence_receipt=src.raw_fees['evidence'],live_fee_guard_reason=reason,live_selection_guard_reason=selection,eligible_for_current_comparison=bool(row['fee_available']),comparison_context='Actual run date; exact reviewed mode/delivery selected; no applicant confirmation session.',comparison_result=row))
    return records

def build_report(root,previous,folder):
    initial=stable_state();snapshot=export_school(UID);review=reconcile()
    if review['evidence_recheck_required']:raise ValueError('The remaining32 documentary review needs evidence recheck before final handoff.')
    evidence=load_review(root);checks=run_checks(root);specs=B.comparison_manifest();verified=effective_comparison(specs);pending=review['records'];receipt_path,receipt=S.latest_matching_receipt(A.course_rows(A.candidate_ids()))
    if {x['course_id'] for x in pending}!=set(Course.objects.filter(university_id=UID,is_active=True).exclude(pk__in=specs).values_list('pk',flat=True)):raise ValueError('Final pending partition changed.')
    if len(verified)!=74 or len(pending)!=32 or len(A.candidate_ids())!=2:raise ValueError('Expected 74 / 32 / 2 final partition.')
    s=dict(total_course_records=108,active_courses=106,inactive_courses=2,retired_duplicate_courses=2,verified_international_fees=74,outstanding_active_fee_reviews=32,all_fee_unverified_records=34,international_restricted_courses=0,eligible_for_current_comparison=sum(x['eligible_for_current_comparison'] for x in verified),verified_needs_individual_confirmation_or_recheck=sum(not x['eligible_for_current_comparison'] for x in verified),verified_fee_years=dict(Counter(x['spec']['academic_year'] for x in verified)),verified_fee_bases=dict(Counter(x['spec']['fee_basis'] for x in verified)),verified_study_modes=dict(Counter(x['spec']['study_mode'] for x in verified)),verified_delivery=dict(Counter(x['spec']['delivery'] for x in verified)),confirmed_applicant_awards_inferred=0,numeric_deposit_quotes_inferred=0,database_changes=False,status='reviewed_with_outstanding_cases')
    if s['verified_fee_years']!={'2027/28':72,'2026/27':2} or s['verified_fee_bases']!={'annual_tuition':74}:raise ValueError('Unexpected fee-year/basis partition.')
    nxt=University.objects.filter(country='UK').exclude(pk__in=set(previous['universities'])|{UID}).order_by('university_id').first();next_export=export_school(nxt.pk) if nxt else None
    ledgers=[]
    for rel in sorted({src['raw_fees'].get('funding_file') for src in snapshot['sources'] if isinstance(src['raw_fees'],dict) and src['raw_fees'].get('verified') is True and src['raw_fees'].get('funding_file')}):
        path=root/rel;blob=path.read_bytes();data=json.loads(blob.decode('utf-8-sig'));ledgers.append(dict(path=rel,sha256=hashlib.sha256(blob).hexdigest(),data=data.get('funding_review',data)))
    methods=Counter()
    for x in verified:
        ev=x['evidence_receipt']
        if 'method' in ev:methods[ev['method']]+=1
        for v in ev.get('sources',{}).values():methods[v.get('method','unspecified')]+=1
    stamp=timezone.now();report=dict(owner='birkbeck_final_handoff_v1',university_id=UID,university_name=snapshot['university']['name'],generated_at=stamp.isoformat(),audit_timestamp=stamp.timestamp(),audit_path=str(folder/'birkbeck-final-audit.json'),status='reviewed_with_outstanding_cases',database_changes=False,sources_revalidated=False,actual_availability_date=B.today_local().isoformat(),summary=s,verified_fee_scopes=verified,outstanding_cases=pending,pending_groups=review['group_counts'],pending_assessment_counts=review['assessment_counts'],retired_duplicates=A.pairs(),retirement=dict(original_recovery_receipt=str(receipt_path),receipt_sha256=hashlib.sha256(Path(receipt_path).read_bytes()).hexdigest(),receipt=receipt,financial_source_and_history_rows_retained=True),remaining32_assessment=review,remaining32_evidence=dict(manifest_path=REL+'/review.json',manifest_sha256=REVIEW_SHA,assessment_date=evidence['assessment_date'],sources=evidence['sources']),tuition_provenance=snapshot['sources'],saved_funding_and_questions=ledgers,source_evidence_methods=dict(methods),validation=dict(total_real_comparison_api_calls=sum(x['real_comparison_api_calls'] for x in checks)+len(verified),effective_current_date_calls=len(verified),captured_evidence_tests=8,scripts=[{k:v for k,v in x.items() if k!='output'} for x in checks],rerun_by_handoff_command=True,fee_regression_dates='Each fee receipt date; BIMM fixed regression 31 October 2026. Live effective checks use run date.',real_applicant_awards_independently_verified=False,real_individual_deposit_quotes_inferred=False),frontend_requirements=dict(scholarship_questions_location='scholarship_page',comparison_questions_added=False,net_rule='Tuition minus a confirmed applicable award for the exact course, intake, mode, currency and comparison period.',deposit_rule='Tuition credit, not another fee or scholarship deduction; unknown remains unknown.',frontend_implementation_deferred=True),followups=dict(january_main_application_deadline='2026-11-09',january_pre_cas_category_application_deadline='2026-10-26',january_scope_note='Two imported January scopes require confirmed applicant deadline category; four other January records still lack an exact route.',fee_receipt_expiry_dates=sorted({x['evidence_receipt']['expires_on'] for x in verified}),remaining32_evidence_recheck_after='2026-11-16',partner_october2027_applications_open='2027-04-28',partner_april2027_application_deadline='2027-03-17',research_fees='Obtain exact October 2027 international tuition; do not reuse January/April 2027 fees.',scheduler='Deferred until UK reviews complete; fresh evidence required before any automatic activation.'),next_university_id=nxt.pk if nxt else None,next_university_name=nxt.name if nxt else '',uk_inventory=[dict(university_id=u.pk,name=u.name,reviewed=u.pk in set(previous['universities'])|{UID}) for u in University.objects.filter(country='UK').order_by('university_id')],limitations=['Saved-data final audit, not a new source scrape. Retained receipt verification and current public availability are separate.','No real applicant award, deposit quote or visa entitlement was independently established.','Tests use synthetic request contexts. BIMM synthetic regression receipts used in local fixture validation are not fresh source evidence.','Local pre-delivery validation used SQLite; run this command against your own MySQL installation.','Concurrent non-cooperating filesystem writers cannot be made transactionally atomic across two register files; exact backups, drift checks and an update journal are retained.'])
    if stable_state()!=initial or export_school(UID)!=snapshot:raise ValueError('Database changed during audit; no register update. Rerun against current state.')
    return report,snapshot,next_export,checks,initial

class Command(BaseCommand):
    help='Birkbeck final saved-data audit, guarded combined-register update and next-school export. No database writes.'
    def add_arguments(self,p):p.add_argument('--preview',action='store_true',help='Save the audit and proposed registers without changing the combined registers.')
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);base=root/'logs/scraping-progress';md=base/'university_scraping_progress_register.md';jp=base/'university_scraping_progress_register.json'
        if not md.is_file() or not jp.is_file():raise CommandError('Both existing combined Markdown/JSON registers are required; no replacement register is invented.')
        folder=None
        try:
            require_no_pending_update(base);oldmd=md.read_bytes();oldjson=jp.read_bytes();text=oldmd.decode('utf-8');previous=json.loads(oldjson.decode('utf-8-sig'));validate_previous(previous,text)
            stamp=timezone.now();folder=base/('birkbeck-handoff-'+stamp.strftime('%Y%m%dT%H%M%S%fZ'))
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):report,snapshot,next_export,checks,initial=build_report(root,previous,folder)
            report.update(combined_register_update_requested=not options['preview'],register_update_journal=str(folder/'register-update.json') if not options['preview'] else None)
            combined=merge_json(previous,report);merged=merge_register(text,previous,report)
            if stable_state()!=initial:raise ValueError('Database changed before saving the final handoff; register unchanged.')
            folder.mkdir(parents=True);save(folder/'birkbeck-final-audit.json',report);save(folder/'birkbeck-database-snapshot.json',snapshot);save(folder/'outstanding-32-reviews.json',report['outstanding_cases']);(folder/'birkbeck-final-audit.md').write_text(section(report)+'\n',encoding='utf-8');(folder/'api-validation.txt').write_text('\n'.join(x['output'] for x in checks),encoding='utf-8');save(folder/'proposed-progress-register.json',combined);(folder/'proposed-progress-register.md').write_bytes(merged.encode('utf-8'))
            if next_export:save(folder/'next-uk-university-export.json',next_export)
            if options['preview']:
                if md.read_bytes()!=oldmd or jp.read_bytes()!=oldjson:raise ValueError('Combined registers changed during preview; rerun.')
                self.stdout.write('Preview: audit and proposed register files saved; existing combined registers unchanged.')
            else:
                write_registers(md,jp,oldmd,oldjson,merged.encode('utf-8'),text_bytes(combined),folder)
                pointer=root/'data/universities/progress/birkbeck_latest_handoff.json'
                try:save(pointer,dict(university_id=UID,status=report['status'],audit_path=report['audit_path'],generated_at=report['generated_at'],summary=report['summary'],register_update_journal=str(folder/'register-update.json'),database_changes=False))
                except OSError as exc:self.stderr.write('Combined registers updated, but latest-handoff pointer could not be saved: '+str(exc))
                self.stdout.write('Existing combined Markdown/JSON updated; all previous university entries preserved. Exact backups and update journal are in the audit folder.')
            self.stdout.write(json.dumps(report['summary'],indent=2));self.stdout.write('Birkbeck audit: '+report['audit_path']);self.stdout.write('74 retained fee scopes / 32 active pending / 2 retired; 292 real comparison API calls and 8 evidence tests passed. No database writes; no fresh source check.')
            if next_export:self.stdout.write('Next university: '+str(report['next_university_id'])+' '+report['next_university_name']+'; export: '+str(folder/'next-uk-university-export.json'))
            else:self.stdout.write('No unaudited UK university was found in the current database; no next-school record invented.')
        except Exception as exc:
            raise CommandError(str(exc)+(' Audit folder: '+str(folder) if folder and folder.exists() else '')) from exc
