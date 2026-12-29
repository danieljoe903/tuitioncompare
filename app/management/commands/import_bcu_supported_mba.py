"""Preview/apply the one supported fee candidate; all15 others stay held."""
import hashlib,json
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from pathlib import Path
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import transaction
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.management.commands.import_bcu_january4 import validate_scope,prior_guards,protected,clean
from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu import guarded4 as G,mba_supported as M,corrections16_preparation as P,january4 as J
from app.scraping.uk.bcu.mba_connector import connected

def policy_text(blob):return J.Tree(blob.decode('utf-8-sig')).root.text()
def source_check(k,src,folder,use_reviewed):
    root=Path(settings.BASE_DIR);pin=root/M.REL/src['file'];today=G.today_local();checked=today
    def validate(blob):
        if src['url']==M.spec()['final_url']:P.validate_course(M.spec(),blob)
        elif policy_text(blob)!=policy_text(pin.read_bytes()):raise ValueError('MBA funding/deadline/deposit policy text changed; re-review before import.')
    try:
        response=requests.get(src['url'],timeout=(10,40),headers={'User-Agent':'TuitionCompare exact January MBA verification'});response.raise_for_status()
        if response.url!=src['final_url']:raise ValueError('MBA source redirected away from the reviewed exact URL.')
        blob=response.content;validate(blob);method='live_http_validated'
    except requests.RequestException as exc:
        status=getattr(getattr(exc,'response',None),'status_code',None)
        if not use_reviewed or not (isinstance(exc,(requests.Timeout,requests.ConnectionError)) or status in (403,429)):raise
        checked=date.fromisoformat(M.review()['assessment_date'])
        if not checked<=today<=checked+timedelta(days=14):raise ValueError('MBA reviewed evidence expired; refresh sources.') from exc
        blob=pin.read_bytes()
        if hashlib.sha256(blob).hexdigest()!=src['sha256']:raise ValueError('MBA reviewed capture changed.')
        validate(blob);method='reviewed_capture_after_http_failure'
    sha=hashlib.sha256(blob).hexdigest();(folder/(k+'-'+sha+'.source')).write_bytes(blob)
    return k,dict(url=src['url'],final_url=src['final_url'],sha256=sha,method=method,checked_on=checked.isoformat())
def collect_evidence(folder,use_reviewed):
    r=M.review();keys=r['mba_required_source_keys']
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(source_check,k,r['sources'][k],folder,use_reviewed) for k in keys];sources=dict(j.result() for j in jobs)
    checked=min(date.fromisoformat(v['checked_on']) for v in sources.values())
    if G.today_local()>=max(date.fromisoformat(w['applications_close']) for w in r['january_application_windows'].values()):raise ValueError('Latest published January application deadline reached; no import or extension.')
    ev=dict(checked_on=checked.isoformat(),expires_on=(checked+timedelta(days=14)).isoformat(),proposal_sha256=M.digest(M.spec()),resolution_sha256=M.PLAN_SHA,sources=sources)
    reason=M.evidence_error(ev)
    if reason:raise ValueError(reason)
    return ev
def validate():
    if validate_scope(list(G.manifest().values()))!=set(G.IDS):raise ValueError('Expected four existing January receipts.')
    return prior_guards()
class Command(BaseCommand):
    help='Preview/apply only C_UK012_118: standard15month January2027 MBA, entry-year annual fee; no inferred funding.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true')
        for name in ['title','qualification','intake','duration']:p.add_argument('--accept-'+name+'-change',action='store_true')
        p.add_argument('--use-reviewed-source-review',action='store_true',help='Only timeout/connection failure/403/429; original date retained. Never bypass changed scope, price, policy, redirect or404.')
    def handle(self,*args,**o):
        root=Path(settings.BASE_DIR);folder=root/'logs/bcu'/('supported-mba-import-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);captures=folder/'sources';captures.mkdir();path=folder/'reconciliation.json'
        report=dict(database_changes=False,combined_register_changed=False,applied=False,course_id=M.CID,supported_fee_import_ids=[M.CID],other15_candidates_imported=False,scholarship_deductions_inferred=0,numeric_deposit_quotes_inferred=0)
        def save():path.write_text(json.dumps(clean(report),indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        try:
            if o['apply']:
                missing=['--accept-'+n+'-change' for n in ['title','qualification','intake','duration'] if not o['accept_'+n+'_change']]
                if missing:raise ValueError('Apply requires explicit correction acceptance: '+' '.join(missing))
            if not connected(root):raise ValueError('Install the supported MBA hooks first: python scripts/universities/uk/bcu/connect_supported_mba.py --apply')
            M.review();before=stable_state();report.update(validate());ev=collect_evidence(captures,o['use_reviewed_source_review'])
            if stable_state()!=before:raise ValueError('Database changed during source checks; retry.')
            with transaction.atomic():
                list(Course.objects.select_for_update().filter(university_id='UK012'));list(Tuition.objects.select_for_update().filter(course__university_id='UK012'));list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK012'))
                validate();untouched=protected({M.CID});t=Tuition.objects.select_related('course').get(course_id=M.CID,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first();old=M.state(t,src);new=M.wanted(ev)
                changed=M.semantic(old)!=M.semantic(new) or bool(src and src.raw_fees['evidence']['checked_on']!=ev['checked_on'])
                report.update(before=old,after=new,changed_records=int(changed),exact_source_guards_passed=1,required_source_count=len(ev['sources']),evidence=ev,protected_record_hashes=untouched)
                # Persist recovery data before beginning any model writes.
                save()
                if o['apply']:
                    if changed:
                        fields=[k for k,v in M.expected_course().items() if getattr(t.course,k)!=v]
                        for k in fields:setattr(t.course,k,M.expected_course()[k])
                        if fields:t.course.save(update_fields=[*fields,'updated_at'])
                        t.tuition_fee='20370.00';t.currency='GBP';t.scholarship=0;t.tuition_deposit=None;t.scholarship_source_id=None
                        t.save(update_fields=['tuition_fee','currency','scholarship','tuition_deposit','scholarship_source'])
                        src=TuitionSource.objects.update_or_create(tuition=t,defaults=new['source'])[0]
                        TuitionUpdateAudit.objects.create(tuition=t,course_identifier=M.CID,residency='INTL',before=old,after=clean(new))
                    t.refresh_from_db();reason=M.fee_error(t,src)
                    if reason:raise ValueError('MBA post-import guard failed: '+reason)
                    validate()
                    if protected({M.CID})!=untouched:raise ValueError('Protected records changed; rolling back MBA import.')
                    report.update(applied=True,database_changes=bool(changed))
                count=4+int(TuitionSource.objects.filter(tuition__course_id=M.CID,raw_fees__importer=M.OWNER).exists())
                report.update(retained_bcu_fee_receipts=count,pending_bcu_fee_reviews=184-count,quote_scope='Exact current applicant category required; annual entry-year tuition only, no programme total.')
        except Exception as exc:report.update(error=str(exc),applied=False,database_changes=False);save();raise CommandError(str(exc)+' Report: '+str(path)) from exc
        save();self.stdout.write('BCU supported MBA changed records: '+str(report['changed_records'])+'; exact source guards:1/1; original January4 receipts preserved.')
        self.stdout.write('MBA,15months full time, January2027: GBP20,370 annual2026/27 entry-year tuition. No whole-programme total, inherited scholarship or numeric deposit quote. Other15 correction candidates remain held.')
        self.stdout.write('Report: '+str(path));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database writes.')
