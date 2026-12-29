"""Preview by default; atomic one-row import with original 53 scopes protected."""
import copy,json,hashlib
from datetime import date
from pathlib import Path
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.scraping.uk.bimm import w410 as W
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm.detail_corrections import read_review

def serial(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
def state(t,src):
    return serial({'tuition':{k:getattr(t,k) for k in ['id','course_id','residency','tuition_fee','scholarship','tuition_deposit','currency','scholarship_source_id']},'source':{k:getattr(src,k) for k in ['id','academic_year','source_url','source_course_code','source_course_name','fee_basis','student_contribution','published_total','raw_fees','checked_at']} if src else None})
def evidence(folder,reviewed):
    from app.scraping.uk.bimm.intake_availability import today_local
    p=W.plan();today=today_local();a=p['availability']
    if not date.fromisoformat(a['checked_on'])<=today<=date.fromisoformat(a['recheck_after']):raise CommandError('W410 availability evidence requires refresh; no import.')
    out={}
    for i,(url,r) in enumerate(p['sources'].items()):
        failure=None;response=None
        try:
            response=requests.get(url,timeout=(10,25),headers={'User-Agent':'TuitionCompare evidence review'},stream=True)
            response.raise_for_status();parts=[];size=0
            for chunk in response.iter_content(65536):
                size+=len(chunk)
                if size>6_000_000:raise ValueError('Oversize evidence response.')
                parts.append(chunk)
            blob=b''.join(parts)
        except (requests.RequestException,OSError) as exc:
            failure=type(exc).__name__+': '+str(exc)
            code=getattr(getattr(exc,'response',None),'status_code',None)
            if not (reviewed and (code in [403,429] or isinstance(exc,(requests.Timeout,requests.ConnectionError)))):raise CommandError('W410 source fetch blocked; no import. '+failure)
        finally:
            if response is not None:response.close()
        if failure:
            out[url]={'method':'reviewed_web_observations_after_http_failure','sha256':r['review_sha256'],'reviewed_on':r['reviewed_on'],'checked_at':now().isoformat(),'live_revalidation':False,'failure':failure}
        else:
            try:W.validate(url,blob)
            except ValueError as exc:raise CommandError(str(exc)) from exc
            filename='source-'+str(i)+'.html';(folder/filename).write_bytes(blob)
            out[url]={'method':'live_http_validated','sha256':hashlib.sha256(blob).hexdigest(),'file':filename,'checked_at':now().isoformat()}
    return out

class Command(BaseCommand):
    help='Guarded W410 provisional 2027/28 year-one fee; no scholarship/deposit inference.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true')
        p.add_argument('--use-reviewed-source-review',action='store_true',help='Allow the dated reviewed evidence only after HTTP 403/429 or a connection timeout; never after changed source content.')
    def handle(self,*args,**o):
        folder=Path(settings.BASE_DIR)/'logs/bimm'/('w410-import-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        ev=evidence(folder,o.get('use_reviewed_source_review',False));p=W.plan();s=p['spec']
        report={'course_id':W.CID,'source_evidence':ev,'database_changes':False,'combined_register_changed':False,'scholarship_status':'awaiting_confirmation','deposit_status':'awaiting_confirmation'}
        with transaction.atomic():
            courses=list(Course.objects.select_for_update().filter(university_id='UK010'))
            fees=list(Tuition.objects.select_for_update().filter(course__university_id='UK010'))
            list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK010'))
            if len(courses)!=102:raise CommandError('BIMM course inventory changed; refresh review.')
            specs=comparison_manifest();original={k:v for k,v in specs.items() if k!=W.CID}
            # BIMM three advertised routes v1
            protected_count=53+int('C_UK010_79' in specs)
            if len(original)!=protected_count or W.CID not in specs:raise CommandError('Install W410 connector first; reviewed original scopes plus W410 required.')
            for cid in original:
                rows=[t for t in fees if t.course_id==cid and t.residency=='INTL']
                src=TuitionSource.objects.filter(tuition=rows[0]).first() if len(rows)==1 else None
                if len(rows)!=1 or fee_error(rows[0],src):raise CommandError(cid+': original fee guard failed; no import.')
            rows=[t for t in fees if t.course_id==W.CID and t.residency=='INTL']
            if len(rows)!=1:raise CommandError('W410 INTL row missing or ambiguous.')
            t=rows[0];c=t.course;src=TuitionSource.objects.filter(tuition=t).first()
            before=state(t,src)
            if W.fee_error(t,src) is None:
                report.update(changed_records=0,before=before,after=before,original_fee_guards_passed=protected_count)
            else:
                if any(getattr(c,k)!=v for k,v in p['expected_course'].items()):raise CommandError('W410 course details drifted; refusing overwrite.')
                original_t=p['original_intl']
                for k,v in original_t.items():
                    actual=getattr(t,k)
                    if k in ['tuition_fee','scholarship','tuition_deposit']:
                        from decimal import Decimal
                        if (actual is None)!=(v is None) or (v is not None and Decimal(str(actual))!=Decimal(str(v))):raise CommandError('W410 original '+k+' changed; refusing overwrite.')
                    elif actual!=v:raise CommandError('W410 original '+k+' changed; refusing overwrite.')
                meta=read_review(c,src)
                if not meta or meta.get('fee_verified') is not False or src.raw_fees.get('verified') is not False:raise CommandError('W410 prior unverified detail receipt missing or changed.')
                defaults=W.source_defaults(ev)
                after={'tuition':{**before['tuition'],'tuition_fee':s['amount'],'scholarship':'0.00','tuition_deposit':None,'scholarship_source_id':None},'source':defaults}
                report.update(changed_records=1,before=before,after=after,original_fee_guards_passed=protected_count)
                if o.get('apply'):
                    t.tuition_fee=s['amount'];t.scholarship=0;t.tuition_deposit=None;t.scholarship_source_id=None;t.save(update_fields=['tuition_fee','scholarship','tuition_deposit','scholarship_source'])
                    for k,v in defaults.items():setattr(src,k,v)
                    src.save()
                    t.refresh_from_db();src.refresh_from_db()
                    if W.fee_error(t,src):raise CommandError('W410 post-import guard failed; transaction rolled back.')
                    TuitionUpdateAudit.objects.create(tuition=t,course_identifier=W.CID,residency='INTL',before=before,after=serial(state(t,src)))
                    report['database_changes']=True
            # Explicitly protect every original scope after writes.
            for cid in original:
                t0=Tuition.objects.get(course_id=cid,residency='INTL')
                if fee_error(t0,TuitionSource.objects.filter(tuition=t0).first()):raise CommandError('Original fee drift; transaction rolled back: '+cid)
            report['completed']=True
            path=folder/'reconciliation.json';path.write_text(json.dumps(serial(report),indent=2),encoding='utf-8')
        self.stdout.write('W410 changed records: '+str(report['changed_records'])+'; protected verified fee guards: '+str(protected_count)+'/'+str(protected_count)+'.')
        self.stdout.write('Provisional GBP23,950 annual tuition, year one only, September 2027. Scholarship and deposit applicability awaiting confirmation.')
        self.stdout.write('Report: '+str(path))
        self.stdout.write('Applied.' if o.get('apply') else 'Preview only; no database writes.')
