"""BCU saved-data final audit and existing cumulative register update. No DB writes."""
import contextlib,copy,hashlib,io,json,unittest
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from django.utils import timezone
from app.models import University,Course,Tuition,TuitionSource
from app.management.commands.audit_birkbeck_handoff import export_school,stable_state
from app.scraping.uk.birkbeck import retirement_audit as A
from app.scraping.uk.bcu import guarded4 as G,mba_supported as M,intakes184 as I,september71 as Sep,remaining109 as R,corrections16_preparation as Prep,duplicate_pairs as D,duplicate_references as Refs,retirement_plan as P,retirement_journal as J,retirement_service as S
from app.scraping.uk.bcu.final_records import UID,pending_records,summary
from app.scraping.uk.bcu.handoff_checks import SCRIPTS
from app.scraping.uk.bcu.handoff import validate_previous,merge_json,merge_register,section,write_registers,require_no_pending_update

def blob(value):return (json.dumps(A.clean(value),indent=2,ensure_ascii=False)+'\n').encode('utf-8')
def save(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(blob(value))
def run_checks(root):
    results=[]
    for spec in SCRIPTS:
        path=root/'scripts/universities/uk/bcu'/spec['name'];raw=path.read_bytes().replace(b'\r\n',b'\n')
        if hashlib.sha256(raw).hexdigest()!=spec['sha256']:raise ValueError('Required validation script changed: '+str(path))
        output=io.StringIO();ns={'__name__':'bcu_final_validation','__file__':str(path)};tests=0;calls=0;http=0
        with contextlib.redirect_stdout(output),contextlib.redirect_stderr(output):
            exec(compile(raw.decode('utf-8'),str(path),'exec'),ns)
            if spec['class_name']:
                suite=unittest.defaultTestLoader.loadTestsFromTestCase(ns[spec['class_name']]);result=unittest.TextTestRunner(stream=output,verbosity=1).run(suite);tests=result.testsRun
                if not result.wasSuccessful():raise ValueError('Required evidence checks failed: '+output.getvalue())
            elif spec['auto']:
                result=ns['result'];tests=result.testsRun
                if not result.wasSuccessful():raise ValueError('Required source checks failed: '+output.getvalue())
            else:calls=ns['calls'];http=ns['checks']
        if (tests or calls)!=spec['expected'] or (calls and (http!=12 or 'PASS:' not in output.getvalue())):raise ValueError('Unexpected required validation result: '+spec['name'])
        results.append(dict(script=str(path.relative_to(root)),normalized_sha256=spec['sha256'],real_comparison_api_calls=calls,evidence_and_source_tests=tests,http_source_fixture_checks=http,output=output.getvalue()))
    return results

def reviews(root):
    initial,_=I.load_review(root);jan,jfund=G.review();sep,sfund=Sep.load_review(root);remaining=R.load_review(root);prep=Prep.load_plan(root);resolution=M.review();dups=D.load(root);plan,_=P.load(root)
    all_reviews={'intakes184':initial,'january4':jan,'september71':sep,'remaining109':remaining,'preparation16':prep,'resolution16':resolution,'duplicate_pairs':dups}
    metadata={}
    for key,r in all_reviews.items():
        checked=date.fromisoformat(r['assessment_date']);expiry=checked+timedelta(days=r.get('evidence_max_age_days',14));fresh=checked<=G.today_local()<=expiry
        if not fresh:raise ValueError(key+': captured documentary evidence needs recheck before final handoff. No source is refreshed by this command.')
        sources=r.get('sources',{});metadata[key]=dict(assessment_date=checked.isoformat(),expires_on=expiry.isoformat(),sources_rechecked_live=False,source_capture_count=len(sources),successful_source_captures=sum(not x.get('error') for x in sources.values()),access_failures=[x for x in sources.values() if x.get('error')],sources=copy.deepcopy(sources))
    return dict(initial=initial,jan=jan,sep=sep,remaining=remaining,prep=prep,resolution=resolution,dups=dups,plan=plan,metadata=metadata,january_funding=jfund,september_funding=sfund)

def effective_comparison():
    factory=RequestFactory();endpoint=resolve('/api/compare-tuition/');records=[]
    for cid in sorted(set(G.IDS)|{M.CID}):
        c=Course.objects.get(pk=cid);t=Tuition.objects.get(course=c,residency='INTL');src=TuitionSource.objects.get(tuition=t);ev=src.raw_fees['evidence']
        request=factory.get('/api/compare-tuition/',dict(destination='UK',programme=c.level,subject=c.title,comparison_basis='annual',study_mode='full_time',delivery='on_campus'));request.session={}
        response=endpoint.func(request,*endpoint.args,**endpoint.kwargs)
        if response.status_code!=200:raise ValueError(cid+': effective comparison failed.')
        rows=[r for r in json.loads(response.content)['results'] if r['course_id']==cid]
        if len(rows)!=1:raise ValueError(cid+': current public scope missing or ambiguous.')
        row=rows[0];fee=M.fee_error(t,src) if cid==M.CID else G.fee_error(t,src);selection=M.selection_error(request,{}) if cid==M.CID else G.selection_error(request,G.manifest()[cid],{},ev)
        if row['fee_available'] or not (fee or selection):raise ValueError(cid+': no applicant confirmation session must remain guarded.')
        if any(row.get(k) is not None for k in ['tuition_fee','net_tuition','scholarship','tuition_deposit','scholarship_calculation','deposit_calculation']) or row['eligibility_questions']!={'scholarship':[],'deposit':[]}:raise ValueError(cid+': unknown applicant leaked monetary values/questions.')
        records.append(dict(course_id=cid,eligible_for_current_comparison=False,live_fee_guard_reason=fee,live_selection_guard_reason=selection,comparison_context='Actual Lagos run date, annual tuition, full-time campus selection; no applicant confirmations.',comparison_result=row))
    return records

def build_report(root,previous,folder):
    initial_state=stable_state();snapshot=export_school(UID);ctx=S.inspect(root)
    if ctx['journal']['state']!='retired':raise ValueError('Final handoff requires the exact current owned three-alias retirement. No automatic retirement or restore.')
    r=reviews(root);checks=run_checks(root);effective=effective_comparison()
    pending=pending_records(r['initial'],r['sep'],r['remaining'],r['prep'],r['resolution'],r['plan'],snapshot['courses'])
    verified=[]
    for cid in sorted(set(G.IDS)|{M.CID}):
        t=Tuition.objects.select_related('course').get(course_id=cid,residency='INTL');src=TuitionSource.objects.get(tuition=t);raw=src.raw_fees
        verified.append(dict(course_id=cid,title=t.course.title,amount=G.money(t.tuition_fee),currency=t.currency,academic_year=src.academic_year,fee_basis=src.fee_basis,qualification=raw['qualification'],intake_month=raw['intake_month'],intake_year=raw['intake_year'],duration_months=raw['duration_months'],evidence_receipt=raw['evidence'],source=next(x for x in snapshot['sources'] if x['id']==src.pk),scope='Annual entry-year tuition only; no whole-programme total, applicant award or deposit inferred.'))
    s=summary(snapshot['courses'],verified,effective,pending)
    if s['verified_fee_years']!={'2026/27':5} or s['verified_fee_bases']!={'annual_tuition':5}:raise ValueError('Verified BCU year/basis partition changed.')
    receipt=ctx['journal']['latest']['payload']['receipt_path'];path=J.receipt_path(root,receipt)
    nxt=University.objects.filter(country='UK').exclude(pk__in=set(previous['universities'])|{UID}).order_by('university_id').first();next_export=export_school(nxt.pk) if nxt else None
    stamp=timezone.now();report=dict(owner='bcu_final_handoff_v1',university_id=UID,university_name=snapshot['university']['name'],generated_at=stamp.isoformat(),audit_timestamp=stamp.timestamp(),audit_path=str(folder/'bcu-final-audit.json'),status='reviewed_with_outstanding_cases',database_changes=False,sources_revalidated=False,actual_availability_date=G.today_local().isoformat(),summary=s,verified_fee_scopes=verified,current_public_comparison=effective,outstanding_cases=pending,pending_groups=dict(Counter(x['group'] for x in pending)),pending_review_partitions=dict(Counter(x['review_partition'] for x in pending)),retired_duplicates=r['plan']['records'],retirement=dict(original_recovery_receipt=str(path),receipt_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),ownership_chain=ctx['journal']['events'],financial_source_and_history_rows_retained=True,preservation_fingerprint=ctx['financial_fingerprint'],reference_review=ctx['reference_review']),fee_guards=ctx['fee_guards'],tuition_provenance=snapshot['sources'],documentary_evidence=r['metadata'],original_documentary_assessments={k:r[k] for k in ['initial','sep','remaining','prep','resolution','dups']},saved_funding_and_questions=dict(january=r['january_funding'],september=r['september_funding'],correction_questions=r['prep']['scholarship_page_questions'],initial_funding_review=r['initial']['funding_review']),validation=dict(total_real_comparison_api_calls=sum(x['real_comparison_api_calls'] for x in checks)+len(effective),effective_current_date_calls=len(effective),evidence_and_source_tests=sum(x['evidence_and_source_tests'] for x in checks),http_source_fixture_checks=sum(x['http_source_fixture_checks'] for x in checks),scripts=[{k:v for k,v in x.items() if k!='output'} for x in checks],rerun_by_handoff_command=True,fee_regression_dates='Each stored receipt date; current public checks use run date.',real_applicant_awards_independently_verified=False,live_sources_refreshed=False),frontend_requirements=dict(scholarship_questions_location='scholarship_page',comparison_questions_added=False,net_rule='Gross tuition minus one confirmed applicable award matching the exact course/intake/fee scope.',deposit_rule='A tuition credit, not another fee; unknown amount/deadline is not zero.',implementation_deferred=True),followups=dict(january_application_windows=r['jan']['application_windows'],mba_january_application_windows=r['resolution']['january_application_windows'],january_receipt_expiry_dates=sorted({x['evidence_receipt']['expires_on'] for x in verified}),documentary_review_expiry_dates={k:v['expires_on'] for k,v in r['metadata'].items()},september_dates_status=r['sep']['application_review'],mapping_resolution=dict(supported=r['resolution']['new_mappings_supported'],still_unconfirmed=r['resolution']['new_mappings_unconfirmed']),scheduler='Deferred until UK reviews are complete; no scheduled refresh or automatic activation installed.'),next_university_id=nxt.pk if nxt else None,next_university_name=nxt.name if nxt else '',uk_inventory=[dict(university_id=u.pk,name=u.name,reviewed=u.pk in set(previous['universities'])|{UID}) for u in University.objects.filter(country='UK').order_by('university_id')],limitations=['Saved-data final audit, not a fresh source scrape or renewal of fee/application evidence.','Candidate restrictions and corrected mappings do not themselves verify an international fee, applicant award, deposit or visa entitlement.','Real comparison calls use synthetic request contexts; the public effective checks carry no applicant confirmations.','Local pre-delivery testing uses an isolated SQLite fixture with prior-university/API boundaries; run the command on the actual MySQL database.','Two register files cannot be crash-atomically replaced. Exact backups, drift checks, a shared lock and recovery journal are retained.','Reference review covers bounded inspectable local files/tables, not external systems or encrypted/opaque arbitrary payloads.'])
    if stable_state()!=initial_state or export_school(UID)!=snapshot:raise ValueError('Database changed during final audit; register unchanged. Rerun against current state.')
    return report,snapshot,next_export,checks,initial_state

class Command(BaseCommand):
    help='BCU saved-data audit; update existing cumulative Markdown/JSON and export the next UK university. No DB writes.'
    def add_arguments(self,p):p.add_argument('--preview',action='store_true',help='Save audit/proposed registers without replacing the existing combined register files.')
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);base=root/'logs/scraping-progress';md=base/'university_scraping_progress_register.md';jp=base/'university_scraping_progress_register.json';folder=None
        try:
            if not md.is_file() or not jp.is_file():raise ValueError('Both existing combined register files are required; no replacement register is invented.')
            if md.is_symlink() or jp.is_symlink():raise ValueError('Combined registers must be regular project files, not symlinks.')
            require_no_pending_update(base);oldmd=md.read_bytes();oldjson=jp.read_bytes();previous=json.loads(oldjson.decode('utf-8-sig'));text=oldmd.decode('utf-8');validate_previous(previous,text)
            folder=base/('bcu-handoff-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));self.stdout.write('Validating BCU ownership, all pending reasons, fee receipts and installed API/evidence checks...')
            connection.ensure_connection()
            with connection.execute_wrapper(Refs.readonly):report,snapshot,next_export,checks,initial=build_report(root,previous,folder)
            report.update(combined_register_update_requested=not options['preview'],register_update_journal=str(folder/'register-update.json') if not options['preview'] else None)
            combined=merge_json(previous,report);merged=merge_register(text,previous,report)
            if stable_state()!=initial:raise ValueError('Database changed before final handoff save; register unchanged.')
            folder.mkdir(parents=True);save(folder/'bcu-final-audit.json',report);save(folder/'bcu-database-snapshot.json',snapshot);save(folder/'outstanding-176-reviews.json',report['outstanding_cases']);(folder/'bcu-final-audit.md').write_text(section(report)+'\n',encoding='utf-8');(folder/'api-validation.txt').write_text('\n'.join(x['output'] for x in checks),encoding='utf-8');save(folder/'proposed-progress-register.json',combined);(folder/'proposed-progress-register.md').write_bytes(merged.encode('utf-8'))
            if next_export:save(folder/'next-uk-university-export.json',next_export)
            if options['preview']:
                if md.read_bytes()!=oldmd or jp.read_bytes()!=oldjson:raise ValueError('Combined registers changed during preview; rerun against current files.')
                self.stdout.write('Preview saved; existing combined registers unchanged.')
            else:
                write_registers(md,jp,oldmd,oldjson,merged.encode('utf-8'),blob(combined),folder)
                try:save(root/'data/universities/progress/bcu_latest_handoff.json',dict(university_id=UID,status=report['status'],audit_path=report['audit_path'],generated_at=report['generated_at'],summary=report['summary'],register_update_journal=str(folder/'register-update.json'),database_changes=False))
                except OSError as exc:self.stderr.write('Register updated; latest-handoff pointer could not be saved: '+str(exc))
                self.stdout.write('Existing combined Markdown/JSON updated; all previous university entries preserved. Exact backups and update journal retained.')
            self.stdout.write(json.dumps(report['summary'],indent=2));self.stdout.write('BCU audit: '+report['audit_path']);v=report['validation'];self.stdout.write(f"5 retained BCU scopes /176 active pending /3 retired; {v['total_real_comparison_api_calls']} real comparison API calls and {v['evidence_and_source_tests']} evidence/source tests passed. No database writes or fresh source check.")
            if next_export:self.stdout.write('Next university: '+str(report['next_university_id'])+' '+report['next_university_name']+'; export: '+str(folder/'next-uk-university-export.json'))
            else:self.stdout.write('No unaudited UK university found in the current database; no record invented.')
        except Exception as exc:raise CommandError(str(exc)+(' Audit folder: '+str(folder) if folder and folder.exists() else '')) from exc
