"""Preview or atomically apply selected, reviewed Birkbeck corrections."""
import copy,hashlib,json
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from pathlib import Path
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils import timezone
from app.models import Course,University,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.birkbeck import core as B,corrections4 as C

def clean(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
def semantic(v):
    v=copy.deepcopy(clean(v))
    if v.get('source'):v['source']['raw_fees'].pop('evidence',None)
    return v

def source_check(url,validator,pinned_path,pinned_sha,folder,use_reviewed,expected_final_url=None):
    today=B.today_local()
    try:
        r=requests.get(url,timeout=(10,40),headers={'User-Agent':'TuitionCompare exact scope verification'});r.raise_for_status();blob=r.content
        if expected_final_url and r.url!=expected_final_url:raise ValueError('Former-title URL no longer redirects to the reviewed course.')
        validator(blob);checked=today;method='live_http_validated'
    except requests.RequestException as exc:
        status=getattr(getattr(exc,'response',None),'status_code',None)
        if not use_reviewed or not (isinstance(exc,(requests.Timeout,requests.ConnectionError)) or status in (403,429)):raise
        checked=date.fromisoformat(C.plan()['assessment_date'])
        if not checked<=today<=checked+timedelta(days=C.plan()['evidence_max_age_days']):raise ValueError('Reviewed capture expired.') from exc
        blob=pinned_path.read_bytes()
        if hashlib.sha256(blob).hexdigest()!=pinned_sha:raise ValueError('Reviewed source capture changed.')
        validator(blob);method='reviewed_capture_after_http_failure'
    sha=hashlib.sha256(blob).hexdigest();(folder/(sha+'.source')).write_bytes(blob)
    receipt=dict(url=url,sha256=sha,method=method)
    if expected_final_url:receipt['final_url']=expected_final_url
    return receipt,checked

def evidence(s,folder,use_reviewed=False):
    root=Path(settings.BASE_DIR)/C.REL;p=C.plan();receipts={};dates=[]
    rec,checked=source_check(s['course_url'],lambda blob:C.validate_source(s,blob),root/s['source_file'],s['source_sha256'],folder,use_reviewed);receipts['course']=rec;dates.append(checked)
    deps=[('identity',p['sources'][s['identity_key']],lambda b:C.validate_identity(s,b)),('admissions',p['sources'][s['admissions_key']],lambda b:C.validate_admissions(s,b))]
    if s['redirect_key']:deps.append(('redirect',p['sources'][s['redirect_key']],lambda b:C.validate_source(s,b)))
    for key,src,validator in deps:
        rec,checked=source_check(src['url'],validator,root/src['html_file'],src['sha256'],folder,use_reviewed,expected_final_url=s['course_url'] if key=='redirect' else None);receipts[key]=rec;dates.append(checked)
    # A mixed receipt retains the oldest assessment, never extends reviewed capture validity.
    checked=min(dates);ev=dict(checked_on=checked.isoformat(),expires_on=(checked+timedelta(days=p['evidence_max_age_days'])).isoformat(),proposal_sha256=B.digest(s),sources=receipts)
    # If any fallback was used, all fallback source captures have the common pinned assessment date.
    error=C.evidence_error(s,ev)
    if error:raise ValueError(error)
    return ev

def protected(ids):
    qs={'universities':University.objects.all(),'courses':Course.objects.exclude(pk__in=ids),'tuitions':Tuition.objects.exclude(course_id__in=ids,residency='INTL'),'sources':TuitionSource.objects.exclude(tuition__course_id__in=ids,tuition__residency='INTL'),'scholarships':Scholarship.objects.all(),'rules':ScholarshipRule.objects.all(),'deposits':DepositPolicy.objects.all(),'other_audits':TuitionUpdateAudit.objects.exclude(course_identifier__in=ids)}
    return {k:B.digest(clean(list(q.order_by(q.model._meta.pk.name).values()))) for k,q in qs.items()}

def original_guards():
    from app.scraping.uk.birkbeck.corrections5 import manifest as previous_five
    specs={**B.manifest(),**previous_five()};errors=[]
    if len(B.manifest())!=65 or set(specs)!=set(C.plan()['protected_verified70_ids']):raise ValueError('Previous Birkbeck 70 manifest changed.')
    for cid in specs:
        t=Tuition.objects.get(course_id=cid,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first();error=B.fee_error(t,src)
        if error:errors.append(cid+': '+error)
    if errors:raise ValueError('Protected 70 fee guards failed: '+'; '.join(errors))
    return 70

class Command(BaseCommand):
    help='Preview/apply four exact Birkbeck intake/title/qualification/mapping corrections; no inherited scholarship/deposit.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true')
        p.add_argument('--accept-intake-change',action='store_true')
        p.add_argument('--accept-title-change',action='store_true')
        p.add_argument('--accept-qualification-change',action='store_true')
        p.add_argument('--accept-reviewed-mappings',action='store_true')
        p.add_argument('--course-ids',nargs='+',help='Explicit subset of the four reviewed IDs; one atomic transaction per selected set.')
        p.add_argument('--use-reviewed-source-review',action='store_true',help='Only for network failure/403/429; pinned captures retain their original check date and never bypass changed content/404/deadlines.')
    def handle(self,*args,**o):
        p=C.plan();specs=p['specs'];allowed=C.manifest();ids=set(o['course_ids'] or allowed)
        if not ids or not ids<=set(allowed):raise CommandError('Select only reviewed corrections4 course IDs.')
        specs=[s for s in specs if s['course_id'] in ids]
        if o['apply'] and not all(o[k] for k in ['accept_intake_change','accept_title_change','accept_qualification_change','accept_reviewed_mappings']):raise CommandError('Apply requires all four --accept-intake-change --accept-title-change --accept-qualification-change --accept-reviewed-mappings flags after reviewing the preview.')
        root=Path(settings.BASE_DIR)
        if o['apply'] and (C.MARKER not in (root/'app/scraping/uk/birkbeck/core.py').read_text(encoding='utf-8-sig') or '# Birkbeck guarded corrections5 v1' not in (root/'app/scraping/uk/birkbeck/calculation.py').read_text(encoding='utf-8-sig') or set(B.comparison_manifest())!=set(p['protected_verified70_ids'])|set(allowed)):raise CommandError('Install the complete corrections4 connector before apply.')
        folder=root/'logs/birkbeck'/('corrections4-import-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);captures=folder/'sources';captures.mkdir();target=folder/'reconciliation.json'
        report=dict(selected_ids=sorted(ids),assessment_date=p['assessment_date'],run_date=B.today_local().isoformat(),database_changes=False,combined_register_changed=False,applied=False,items=[],source_blockers=[],scholarship_deductions_inferred=0,applicant_deposit_quotes_inferred=0)
        def output():target.write_text(json.dumps(clean(report),indent=2,ensure_ascii=False),encoding='utf-8')
        try:
            evs={}
            def check(s):
                dest=captures/s['course_id'];dest.mkdir()
                try:return s['course_id'],evidence(s,dest,o['use_reviewed_source_review']),None
                except Exception as exc:return s['course_id'],None,str(exc)
            with ThreadPoolExecutor(max_workers=5) as pool:
                for cid,ev,error in pool.map(check,specs):
                    if error:report['source_blockers'].append(dict(course_id=cid,reason=error))
                    else:evs[cid]=ev
            report['exact_source_guards_passed']=len(evs);report['evidence']=evs;report['original_verified_fee_guards']=original_guards()
            if report['source_blockers']:raise ValueError('At least one selected source/deadline blocked; selected set not imported.')
            with transaction.atomic():
                courses=list(Course.objects.select_for_update().filter(university_id='UK011'))
                if {c.pk for c in courses}!=set(p['original_birkbeck_ids']):raise ValueError('Original 108-course inventory changed; re-review.')
                list(Tuition.objects.select_for_update().filter(course_id__in=ids,residency='INTL'));list(TuitionSource.objects.select_for_update().filter(tuition__course_id__in=ids,tuition__residency='INTL'))
                untouched=protected(ids);todo=[]
                for s in specs:
                    cid=s['course_id'];c=next(c for c in courses if c.pk==cid);ts=list(Tuition.objects.filter(course=c,residency='INTL'))
                    if len(ts)!=1:raise ValueError(cid+': expected exactly one international fee row.')
                    t=ts[0];src=TuitionSource.objects.filter(tuition=t).first();owned=bool(src and isinstance(src.raw_fees,dict) and src.raw_fees.get('importer')==C.OWNER)
                    if src and not owned:raise ValueError(cid+': provenance belongs to a different workflow.')
                    current={k:getattr(c,k) for k in B.FIELDS};wanted=s['expected_course'] if owned else s['baseline_course']
                    if current!=wanted:raise ValueError(cid+': course scope drift from baseline/import.')
                    if owned:
                        error=C.fee_error(t,src)
                        if error:
                            checked=date.fromisoformat(src.raw_fees['evidence']['checked_on'])
                            if error!='Exact application/fee evidence expired or has a future check date.' or checked>B.today_local() or C.evidence_error(s,src.raw_fees['evidence'],today=checked):raise ValueError(cid+': imported scope/receipt drift: '+error)
                    else:
                        old=s['baseline_tuition']
                        if t.pk!=old['id'] or any(B.money(getattr(t,k))!=B.money(old[k]) for k in ['tuition_fee','scholarship']) or t.currency!=old['currency'] or t.scholarship_source_id!=old['scholarship_source_id'] or (None if t.tuition_deposit is None else B.money(t.tuition_deposit))!=(None if old['tuition_deposit'] is None else B.money(old['tuition_deposit'])):raise ValueError(cid+': legacy fee/funding drift; refusing overwrite.')
                    defaults=C.source_defaults(s,evs[cid]);before=clean(dict(course=current,tuition_fee=B.money(t.tuition_fee),scholarship=B.money(t.scholarship),tuition_deposit=None if t.tuition_deposit is None else B.money(t.tuition_deposit),currency=t.currency,scholarship_source_id=t.scholarship_source_id,source={k:getattr(src,k) for k in defaults} if src else None));after=dict(course=s['expected_course'],tuition_fee=s['amount'],scholarship='0.00',tuition_deposit=None,currency='GBP',scholarship_source_id=None,source=defaults)
                    refresh=bool(owned and src.raw_fees['evidence']['checked_on']!=evs[cid]['checked_on']);item=dict(course_id=cid,changed=semantic(before)!=semantic(after) or refresh,before=before,after=after,application_scope=s['application_scope'],explicit_mode_selection_required=s['explicit_selection_required']);report['items'].append(item);todo.append((c,t,s,defaults,item))
                if o['apply']:
                    for c,t,s,defaults,item in todo:
                        if item['changed']:
                            fields=[k for k,v in s['expected_course'].items() if getattr(c,k)!=v]
                            for k in fields:setattr(c,k,s['expected_course'][k])
                            if fields:c.save(update_fields=[*fields,'updated_at'])
                            t.tuition_fee=s['amount'];t.scholarship=0;t.tuition_deposit=None;t.currency='GBP';t.scholarship_source_id=None;t.save(update_fields=['tuition_fee','scholarship','tuition_deposit','currency','scholarship_source']);src=TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)[0];TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.pk,residency='INTL',before=item['before'],after=clean(item['after']))
                        else:src=TuitionSource.objects.get(tuition=t)
                        t.refresh_from_db()
                        if C.fee_error(t,src):raise ValueError(c.pk+': post-import guard failed; rolling back selected transaction.')
                    original_guards()
                    if protected(ids)!=untouched:raise ValueError('Protected university, course, funding or audit records changed; rolling back.')
                    report['applied']=True;report['database_changes']=any(x['changed'] for x in report['items'])
                report['protected_record_hashes']=untouched
                report['changed_records']=sum(x['changed'] for x in report['items']);report['verified_birkbeck_fees_after_run']=70+sum(bool(TuitionSource.objects.filter(tuition__course_id=cid,raw_fees__importer=C.OWNER).exists()) for cid in allowed);report['pending_fee_reviews_after_run']=108-report['verified_birkbeck_fees_after_run'];output()
        except Exception as exc:report.update(error=str(exc),database_changes=False,applied=False);output();raise CommandError(str(exc)+' Report: '+str(target)) from exc
        self.stdout.write('Birkbeck corrections4 changed records: '+str(report['changed_records'])+'; exact source guards: '+str(len(evs))+'/'+str(len(specs))+'; original fee guards: 70/70.');self.stdout.write('Annual entry-year tuition only. Existing January and mode guards remain active; four new routes are exact October 2027 full-time campus scopes. No inherited scholarship or deposit quote.');self.stdout.write('Report: '+str(target));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database writes.')
