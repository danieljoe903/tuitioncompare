"""Course-detail evidence and pending-only metadata. Does not approve fees."""
import copy,hashlib,json,re,time
from datetime import date,datetime,timezone
from pathlib import Path
from urllib.parse import urlparse
import requests
OWNER='bimm_detail_corrections_v1'
KEY='bimm_course_review'
PLAN_SHA256='351c242e78d96e842d9cbd6a0b1087ccd151319f63a4e558cb11222302399c13'
FIELDS=('title','level','is_active','course_url','start_month','start_year','intake_months','duration','location','work_placement','ucas_cao_code')
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def plan():
    from django.conf import settings
    blob=(Path(settings.BASE_DIR)/'data/universities/uk/bimm/detail_corrections_plan.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=PLAN_SHA256:raise ValueError('BIMM correction plan changed; refresh evidence and command together.')
    return json.loads(blob.decode('utf-8-sig'))
def expected(spec):
    original=next(x for x in plan()['pending_snapshot'] if x['course_id']==spec['course_id'])
    return {**{k:original[k] for k in FIELDS},**spec['changes']}
def metadata(spec,evidence):return {'owner':OWNER,'proposal_sha256':digest(spec),'course_id':spec['course_id'],'expected_course':expected(spec),'details':spec['metadata'],'fee_verified':False,'evidence':{u:evidence[u] for u in spec['required_urls']}}
def read_review(course,source):
    if source is None or not isinstance(source.raw_fees,dict) or source.raw_fees.get('verified') is not False:return None
    value=source.raw_fees.get(KEY)
    if not isinstance(value,dict) or value.get('owner')!=OWNER:return None
    spec=next((s for s in plan()['items'] if s['course_id']==course.pk),None)
    if not spec or value.get('proposal_sha256')!=digest(spec) or value.get('fee_verified') is not False or value.get('details')!=spec['metadata'] or value.get('course_id')!=course.pk or value.get('expected_course')!=expected(spec):return None
    compared_course=course
    if not course.is_active:
        from .duplicate_retirement import read_retirement
        if read_retirement(course,source) is None:return None
        compared_course=copy.copy(course);compared_course.is_active=True
    if any(getattr(compared_course,k)!=v for k,v in expected(spec).items()):return None
    ev=value.get('evidence',{})
    if any(len(ev.get(u,{}).get('sha256',''))!=64 or ev[u].get('method') not in ['live_http_validated','reviewed_web_observations_after_http403','reviewed_web_observations_after_ucas_timeout'] for u in spec['required_urls']):return None
    return value

def validate(url,html):
    from bs4 import BeautifulSoup
    spec=plan()['sources'][url];soup=BeautifulSoup(html,'html.parser')
    for t in soup(['script','style','nav','header','footer']):t.decompose()
    norm=lambda v:re.sub(r'[^a-z0-9]+',' ',v.casefold()).strip()
    text=norm(soup.get_text(' ',strip=True));h=soup.find('h1')
    if len(text)<180 or not h or norm(h.get_text(' ',strip=True))!=norm(spec['heading']):raise ValueError('Expected exact correction-source course heading missing.')
    for term in spec['required_terms']:
        if norm(term) not in text:raise ValueError('Required correction fact missing: '+term)
    if 'Applications from international learners are not accepted' not in spec['required_terms'] and 'applications from international learners are not accepted' in text:raise ValueError('Unexpected international restriction; reassess this correction.')
    if urlparse(url).hostname=='www.ucas.com':
        intro=norm(' '.join(str(v) for v in h.find_all_next(string=True)))[:1000]
        for term in ['BIMM University','Full-Time','September 2027',('London' if 'W410' in spec['required_terms'] else 'Birmingham'),('2 Years' if 'W410' in spec['required_terms'] else '1 Years')]:
            if norm(term) not in intro:raise ValueError('Selected UCAS route/cohort fact missing near course heading: '+term)

def fetch(i,url,folder,*,allow_403=False,allow_timeout=False,today=None):
    today=today or date.today();failures=[]
    for attempt in range(1,4):
        status=None
        try:
            with requests.get(url,timeout=(30,60),stream=True,headers={'User-Agent':'TuitionCompare course evidence review/1.0'}) as r:
                status=r.status_code
                if (urlparse(r.url).hostname,urlparse(r.url).path.rstrip('/'))!=(urlparse(url).hostname,urlparse(url).path.rstrip('/')):status=None;raise ValueError('Source redirected away from the exact reviewed route.')
                r.raise_for_status();blob=bytearray()
                for part in r.iter_content(65536):
                    blob.extend(part)
                    if len(blob)>6000000:raise ValueError('Source exceeds size limit.')
            validate(url,bytes(blob).decode('utf-8','replace'));name='source-%02d.html'%i;(folder/name).write_bytes(blob)
            return url,{'method':'live_http_validated','sha256':hashlib.sha256(blob).hexdigest(),'file':name,'attempts':attempt,'checked_at':datetime.now(timezone.utc).isoformat(),'prior_failures':failures}
        except Exception as exc:
            timeout=isinstance(exc,requests.exceptions.Timeout);disconnected=isinstance(exc,requests.exceptions.ConnectionError) and not isinstance(exc,requests.exceptions.SSLError)
            if timeout:status=None
            failures.append({'attempt':attempt,'error':type(exc).__name__+': '+str(exc),'http_status':status,'is_timeout':timeout})
            if (timeout or disconnected) and attempt<3:time.sleep((2,5)[attempt-1]);continue
            reviewed=plan()['sources'][url]
            ok403=status==403 and allow_403
            oktimeout=timeout and allow_timeout and urlparse(url).hostname=='www.ucas.com' and len(failures)==3 and all(f['is_timeout'] for f in failures)
            if (ok403 or oktimeout) and 0<=(today-date.fromisoformat(reviewed['reviewed_on'])).days<=14 and digest({k:v for k,v in reviewed.items() if k!='review_sha256'})==reviewed['review_sha256']:
                return url,{'method':'reviewed_web_observations_after_http403' if ok403 else 'reviewed_web_observations_after_ucas_timeout','sha256':reviewed['review_sha256'],'reviewed_on':reviewed['reviewed_on'],'live_revalidation':False,'attempts':attempt,'failures':failures,'note':'Dated reviewer paraphrases, not original HTML; explicit fallback only.'}
            return url,{'error':failures[-1]['error'],'attempts':attempt,'failures':failures}

def relation_audit(course):
    from django.apps import apps
    from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
    found=[];unknown=[]
    for model in apps.get_models(include_auto_created=True):
        for f in model._meta.get_fields(include_hidden=True):
            if not getattr(f,'concrete',False) or not getattr(f,'is_relation',False) or getattr(f,'related_model',None) is not Course:continue
            try:
                q=model._base_manager.filter(**{f.attname:course.pk});count=q.count()
                if count:found.append({'model':model._meta.label,'field':f.name,'count':count,'sample_ids':list(q.values_list('pk',flat=True)[:5]),'fee_relation':model is Tuition})
            except Exception as exc:unknown.append({'model':model._meta.label,'field':f.name,'error':type(exc).__name__+': '+str(exc)})
        for f in model._meta.private_fields:
            if hasattr(f,'ct_field') and hasattr(f,'fk_field'):unknown.append({'model':model._meta.label,'field':f.name,'reason':'Generic relationship needs a separate content-type audit.'})
    fees=Tuition.objects.filter(course=course)
    return {'course_id':course.pk,'direct_orm_references':found,'tuition_rows':fees.count(),'tuition_sources':TuitionSource.objects.filter(tuition__in=fees).count(),'tuition_audit_rows':TuitionUpdateAudit.objects.filter(tuition__in=fees).count(),'unresolved_relationships':unknown,'external_reference_count':sum(x['count'] for x in found if not x['fee_relation']),'coverage':'Registered ORM foreign keys and auto-created M2M through tables. Generic relations flagged. Plain-text/JSON/external references require separate review.'}

def duplicate_audit(courses):
    output=[]
    for a,b in plan()['duplicate_pairs']:
        left=relation_audit(courses[a]);right=relation_audit(courses[b]);exact_named_pair=a in ['C_UK010_46','C_UK010_50']
        clear=exact_named_pair and not left['unresolved_relationships'] and not right['unresolved_relationships'] and left['external_reference_count']==right['external_reference_count']==0
        output.append({'pair':[a,b],'relation_audit':[left,right],'suggested_canonical':a if clear else None,'suggested_duplicate':b if clear else None,'selection_status':'candidate_only_no_retirement' if clear else 'identity_or_reference_review_required','reason':'Prefer stable earlier ID only when named-route evidence matches and no external ORM references are found; inspect report before retirement. Online degree identity remains unproven.','retirement_applied':False,'references_repointed':False})
    return output
