"""Pinned preparation and source checks. Never imports or activates comparison quotes."""
import copy,hashlib,json,re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
from app.scraping.uk.brunel import review106 as Initial
REL='data/universities/uk/brunel/september41'
QUESTIONS_SHA='414ba7ca51e7da058e13718a03743424f912dc4866d19c78884cee897ba63fff'
PLAN_SHA='16daf8fbd75ec814683c1bfed0697a97b75e371f4853f8f9549697985c3a522f'
IDS=frozenset({'C_UK015_38', 'C_UK015_67', 'C_UK015_33', 'C_UK015_60', 'C_UK015_58', 'C_UK015_29', 'C_UK015_45', 'C_UK015_02', 'C_UK015_10', 'C_UK015_05', 'C_UK015_08', 'C_UK015_06', 'C_UK015_12', 'C_UK015_09', 'C_UK015_31', 'C_UK015_61', 'C_UK015_68', 'C_UK015_25', 'C_UK015_65', 'C_UK015_69', 'C_UK015_17', 'C_UK015_23', 'C_UK015_13', 'C_UK015_07', 'C_UK015_15', 'C_UK015_20', 'C_UK015_88', 'C_UK015_32', 'C_UK015_66', 'C_UK015_89', 'C_UK015_16', 'C_UK015_34', 'C_UK015_24', 'C_UK015_30', 'C_UK015_35', 'C_UK015_01', 'C_UK015_14', 'C_UK015_28', 'C_UK015_54', 'C_UK015_57', 'C_UK015_19'})

def require(ok,message):
    if not ok:raise ValueError(message)
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def clean(value):
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items() if k not in {'sys','entryTitle'}}
    if isinstance(value,list):return [clean(v) for v in value]
    return value
class PolicyText(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.stack=[];self.parts=[];self.main=False;self.in_main=0
    def handle_starttag(self,tag,attrs):
        self.stack.append(tag)
        if tag=='main':
            if not self.main:self.parts=[];self.main=True
            self.in_main+=1
    def handle_startendtag(self,tag,attrs):pass
    def handle_endtag(self,tag):
        if tag=='main':self.in_main=max(0,self.in_main-1)
        if tag in self.stack:self.stack=self.stack[:len(self.stack)-1-self.stack[::-1].index(tag)]
    def handle_data(self,data):
        if any(x in self.stack for x in ('script','style','nav','header','footer','head')):return
        if self.main and not self.in_main:return
        self.parts.append(data)
def projection(raw,kind):
    structured=clean(Initial.parse_course(raw)) if kind=='course' else None
    parser=PolicyText();parser.feed(raw.decode('utf-8-sig'));text=' '.join(' '.join(parser.parts).split())
    require(len(text)>100,'Policy text missing/too short.')
    return dict(structured=structured,visible_text=text) if kind=='course' else text

def validate_plan(plan):
    rows=plan['records'];require(len(rows)==41 and {r['course_id'] for r in rows}==IDS,'Exact41 IDs changed.')
    require(Counter(r['before_course']['level'] for r in rows)=={'UG':23,'PG':18},'Exact23UG/18PG partition changed.')
    require(not any(plan[k] for k in ('actionable_import_proposals','database_changes','api_changes','combined_register_changed','retained_brunel_fee_receipts')),'Preparation cannot import or activate quotes.')
    for row in rows:
        c=row['proposed_course'];require(c['university_id']=='UK015' and c['start_year']==2027 and c['start_month']==c['intake_months']=='September','Exact intake changed.')
        require(row['academic_year']=='2027/28' and row['fee_basis']=='annual_tuition' and row['study_year']==1,'Fee-year/period changed.')
        require(row['study_mode']=='full_time' and row['delivery']=='on_campus' and not row['work_placement'],'Exact mode/delivery changed.')
        require(row['requires_separate_intake_approval'] and not any(row[k] for k in ('scholarship_quote_approved','deposit_quote','import_authorized','legacy_scholarship_inheritance','legacy_deposit_inheritance')),'Preparation cannot activate funding/imports.')
        url=row['exact_application_link']['url'];q=parse_qs(urlparse(url).query)
        require(urlparse(url).hostname=='evision.brunel.ac.uk' and q.get('process')==['siw_ipp_app'] and len(q.get('code1',[]))==1 and q.get('code2')==['0001'],'Exact application link changed.')
        for sample in row['conditional_net_previews']:
            require(sample['scheme'] in plan['schemes'] and sample['not_additive'] and not sample['applicant_award_confirmed'],'Invalid award preview.')
    return plan

def load_plan(root):
    base=Path(root)/REL;p=base/'plan.json';require(not p.is_symlink(),'Symlink plan rejected.');raw=p.read_bytes();require(hashlib.sha256(raw).hexdigest()==PLAN_SHA,'Brunel41 preparation plan changed.')
    questions=base/'scholarship_questions.json';require(not questions.is_symlink() and hashlib.sha256(questions.read_bytes()).hexdigest()==QUESTIONS_SHA,'Saved scholarship questions changed.')
    plan=validate_plan(json.loads(raw.decode('utf-8')))
    for key,source in plan['sources'].items():
        path=base/source['file'];require(path.resolve().is_relative_to(base.resolve()) and not path.is_symlink(),'Unsafe evidence path.')
        body=path.read_bytes();require(hashlib.sha256(body).hexdigest()==source['sha256'],'Captured evidence changed: '+key)
        require(source['status']==200 and source['url']==source['final_url'],'Unreviewed redirect/status: '+key)
        require(urlparse(source['url']).hostname=='www.brunel.ac.uk','Source host changed.')
        if key.startswith('captures/'):
            matches=[r for r in plan['records'] if r['source_key']==key]
            require(len(matches)==1 and Initial.parse_course(body)==matches[0]['pinned_facts'],'Course/source binding changed.')
    require(plan['prior_review_pin']==Initial.PINS['review.json'],'Initial review dependency changed.')
    return plan

def fresh(plan,today):return date.fromisoformat(plan['assessment_date'])<=today<=date.fromisoformat(plan['expires_on'])
def check_response(plan,key,response,root,today,allow_reviewed=False,error=None):
    src=plan['sources'][key];out=dict(key=key,url=src['url'],checked_on=plan['assessment_date'],expires_on=plan['expires_on'],evidence_date_renewed=False)
    def result(status,reason):return dict(out,status=status,reason=reason)
    if not fresh(plan,today):return result('blocked','Pinned evidence date outside validity period; new review required.')
    if error is not None:
        if not isinstance(error,(TimeoutError,ConnectionError)):return result('blocked','Unexpected source error; no fallback.')
        return result('reviewed_capture_after_network_failure' if allow_reviewed else 'blocked','Network unavailable; captured date retained.')
    if response is None:return result('blocked','No source response.')
    code=response.status_code
    if response.url!=src['url']:return result('blocked','Redirect or final URL changed; no fallback.')
    if code in (403,429):return result('reviewed_capture_after_http_'+str(code) if allow_reviewed else 'blocked','HTTP'+str(code)+'; no evidence-date renewal.')
    if code!=200:return result('blocked','HTTP'+str(code)+' cannot use reviewed fallback.')
    try:
        old=(Path(root)/REL/src['file']).read_bytes();kind='course' if key.startswith('captures/') else 'policy'
        require(projection(response.content,kind)==projection(old,kind),'Observed source facts changed; no reviewed fallback.')
    except Exception as exc:return result('blocked',str(exc))
    return result('live_projection_matched','Current source facts match pinned preparation; pinned expiry retained.')

def revalidate(plan,root,today,allow_reviewed=False,fetch=None):
    if not fresh(plan,today):return {k:check_response(plan,k,None,root,today) for k in plan['sources']}
    if fetch is None:
        from urllib.request import build_opener,HTTPRedirectHandler,Request
        from urllib.error import HTTPError,URLError
        from types import SimpleNamespace
        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        def fetch(url,**kwargs):
            try:
                with build_opener(NoRedirect).open(Request(url,headers=kwargs['headers']),timeout=20) as response:
                    return SimpleNamespace(status_code=response.status,url=response.url,content=response.read())
            except HTTPError as exc:return SimpleNamespace(status_code=exc.code,url=exc.url,content=exc.read())
            except (URLError,TimeoutError,OSError) as exc:raise ConnectionError(str(exc)) from exc
    def one(key):
        try:response=fetch(plan['sources'][key]['url'],timeout=(5,20),allow_redirects=False,headers={'User-Agent':'TuitionCompare documentary source check'})
        except (TimeoutError,ConnectionError) as exc:return key,check_response(plan,key,None,root,today,allow_reviewed,error=exc)
        except Exception as exc:return key,dict(key=key,status='blocked',reason=str(exc),evidence_date_renewed=False)
        return key,check_response(plan,key,response,root,today,allow_reviewed)
    with ThreadPoolExecutor(max_workers=6) as executor:return dict(executor.map(one,plan['sources']))

def report(plan,checks,today):
    out=copy.deepcopy(plan);out.update(run_date=today.isoformat(),evidence_recheck_required=not fresh(plan,today),source_checks=checks,sources_refreshed_by_command=any(v['status']=='live_projection_matched' for v in checks.values()),evidence_dates_renewed=False)
    for row in out['records']:
        app='policies/ug-applications' if row['before_course']['level']=='UG' else 'policies/pg-applications'
        row['source_blockers']=[k for k in [row['source_key'],app] if checks[k]['status']=='blocked']
        row['preparation_status']='source_recheck_required' if row['source_blockers'] or not fresh(plan,today) else 'documentary_preparation_supported_import_pending'
        for preview in row['conditional_net_previews']:
            key=plan['schemes'][preview['scheme']]['source'];preview['source_recheck_required']=checks[key]['status']=='blocked'
            if preview['source_recheck_required']:
                preview['captured_net_before_source_recheck']=preview['conditional_net_annual_tuition_gbp'];preview['conditional_net_annual_tuition_gbp']=None;preview['status']='source_recheck_required'
    out['supported_fee_preparation_count']=sum(not row['source_blockers'] and fresh(plan,today) for row in out['records'])
    out['source_status_counts']=dict(Counter(s['status'] for s in checks.values()))
    out['eu_ug_arithmetic_conflict_count']=sum(s['status']=='published_net_arithmetic_conflict_hold' for row in out['records'] for s in row['conditional_net_previews'])
    out['funding_source_blockers']=sorted({v['source'] for v in plan['schemes'].values() if checks[v['source']]['status']=='blocked'})
    out['deposit_source_blockers']=[k for k in ['policies/deposits','policies/payments'] if checks[k]['status']=='blocked']
    out['funding_preparation_status']='source_recheck_required' if out['funding_source_blockers'] else 'supported_with_documented_holds'
    out['status']='guarded_preparation_complete_import_pending' if out['supported_fee_preparation_count']==41 and not out['funding_source_blockers'] and not out['deposit_source_blockers'] else 'preparation_requires_source_recheck'
    return out
