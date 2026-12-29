"""Remaining-47 scopes, country routing and two separate EUR fee proposals."""
import copy,hashlib,json,re,time
from datetime import date,datetime,timezone
from decimal import Decimal,InvalidOperation
from pathlib import Path
from urllib.parse import urlparse
import requests
from functools import lru_cache
OWNER='bimm_remaining47_v1'
KEY='bimm_remaining47_review'
PINS={'remaining47_scholarship_questions.json': 'b41d76e933fadc2d688a87100c24e8429583daa86f28fe7dd2eb53e39810ce85', 'remaining47_funding_review.json': '0b38283ceefa28a7e64b47d5392b545b09b0a8f61d77eaca1daa5b597e50f3ad', 'remaining47_plan.json': 'c4886aeb7bb99548c34f2ddb6fcebc630b65ffe78a44b8e25c1f57543975b08b'}
FIELDS=('title','level','is_active','course_url','start_month','start_year','intake_months','duration','location','work_placement','ucas_cao_code')
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def data(name):
    from django.conf import settings
    path=Path(settings.BASE_DIR)/'data/universities/uk/bimm'/name
    st=path.stat()
    return _read_data(str(path),st.st_mtime_ns,st.st_size,name)
@lru_cache(maxsize=12)
def _read_data(path,mtime,size,name):
    value=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if digest(value)!=PINS.get(name):raise ValueError('Remaining-47 evidence/data changed: '+name)
    return value

def plan():return data('remaining47_plan.json')
def fee_specs():return {s['course_id']:s for s in plan()['proposals'] if s['kind']=='fee'}
def expected(s):
    original=next(c for c in plan()['pending_snapshot'] if c['course_id']==s['course_id'])
    return {**{k:original[k] for k in FIELDS},**s['course_changes']}
def source_defaults(s,evidence):
    raw={k:s[k] for k in ['course_id','official_award','qualification','school','campus','delivery_country','study_mode','duration_months','intake_year','academic_year','comparison_period','fee_basis','currency','funding_scope','fee_note','published_provisional']}
    raw.update(importer=OWNER,verified=True,proposal_sha256=digest(s),fee_amount=s['amount'],funding_policy_sha256=digest(data('remaining47_funding_review.json')),funding_policy_file='data/universities/uk/bimm/remaining47_funding_review.json',eligibility_file='data/universities/uk/bimm/remaining47_scholarship_questions.json',applicant_award_verified=False,historical_intake=True,source_year_binding=s['source_year_binding'],evidence={u:evidence[u] for u in s['required_urls']})
    return {'academic_year':s['academic_year'],'source_url':s['fee_url'],'source_course_code':'','source_course_name':s['official_award'],'fee_basis':s['fee_basis'],'student_contribution':None,'published_total':None,'raw_fees':raw}
def fee_error(t,source):
    s=fee_specs().get(t.course.pk);raw=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    try:
        valid=bool(s and t.course.university_id=='UK010' and all(getattr(t.course,k)==v for k,v in expected(s).items()) and t.residency=='INTL' and t.currency=='EUR' and Decimal(str(t.tuition_fee))==Decimal(s['amount']) and Decimal(str(t.scholarship))==0 and t.tuition_deposit is None and t.scholarship_source_id is None and source and all(getattr(source,k)==v for k,v in source_defaults(s,{u:{} for u in s['required_urls']}).items() if k!='raw_fees'))
    except (TypeError,ValueError,InvalidOperation,KeyError):valid=False
    # source_defaults needs complete evidence only when constructing a receipt.
    if s and source:
        expected_raw={k:v for k,v in source_defaults(s,{u:{} for u in s['required_urls']})['raw_fees'].items() if k!='evidence'}
        valid=valid and all(raw.get(k)==v for k,v in expected_raw.items())
        ev=raw.get('evidence',{});valid=valid and isinstance(ev,dict) and all(isinstance(ev.get(u),dict) and isinstance(ev[u].get('sha256'),str) and len(ev[u]['sha256'])==64 and ev[u].get('method') in ['live_http_validated','reviewed_web_observations_after_http403'] for u in s['required_urls'])
    return None if valid else 'BIMM Berlin exact full-time 2026 fee, course or funding evidence remains unverified or has drifted.'
def detail_receipt(s,evidence):return {'owner':OWNER,'proposal_sha256':digest(s),'expected_course':expected(s),'details':s['metadata'],'fee_verified':False,'evidence':{u:evidence[u] for u in s['required_urls']}}
def valid_detail(c,source):
    s=next((s for s in plan()['proposals'] if s['course_id']==c.pk and s['kind']=='details'),None);raw=source.raw_fees if source and isinstance(source.raw_fees,dict) else {};v=raw.get(KEY,{})
    if not(s and isinstance(v,dict) and raw.get('verified') is False and v.get('owner')==OWNER and v.get('proposal_sha256')==digest(s) and v.get('details')==s['metadata'] and v.get('expected_course')==expected(s) and all(getattr(c,k)==val for k,val in expected(s).items())):return False
    ev=v.get('evidence',{})
    return isinstance(ev,dict) and all(isinstance(ev.get(u),dict) and isinstance(ev[u].get('sha256'),str) and len(ev[u]['sha256'])==64 and ev[u].get('method') in ['live_http_validated','reviewed_web_observations_after_http403'] for u in s['required_urls'])

def country_for(c):
    if str(c.university_id)!='UK010':return c.university.country
    p=plan()
    if c.pk not in p['all_course_ids']:return None
    countries=p['foreign_course_countries']
    if c.pk=='C_UK010_79':
        s=next(s for s in p['proposals'] if s['course_id']==c.pk)
        return 'DE' if all(getattr(c,k)==v for k,v in expected(s).items()) else None
    if c.pk in countries:
        wanted='Berlin' if countries[c.pk]=='DE' else 'Dublin'
        return countries[c.pk] if wanted.casefold() in c.location.casefold() else None
    if any(x in c.location.casefold() for x in ['berlin','dublin']):return None
    return 'UK'
def country_query(country):
    from django.db.models import Q
    p=plan();foreign=p['foreign_course_countries']
    if country=='UK':return Q(university__country='UK') & ~Q(university_id='UK010',pk__in=foreign)
    if country=='IE':return (Q(university__country='IE') & ~Q(university_id='UK010')) | Q(university_id='UK010',pk__in=[k for k,v in foreign.items() if v=='IE'])
    if country=='DE':return Q(university_id='UK010',pk__in=[k for k,v in foreign.items() if v=='DE'])
    return Q(pk__in=[])

def validate(url,html):
    from bs4 import BeautifulSoup
    spec=plan()['sources'][url];soup=BeautifulSoup(html,'html.parser')
    for tag in soup(['script','style','nav','footer','header']):tag.decompose()
    norm=lambda v:re.sub(r'[^a-z0-9]+',' ',v.casefold()).strip()
    text=norm(soup.get_text(' ',strip=True));h=soup.find('h1')
    if len(text)<180 or not h or norm(h.get_text(' ',strip=True))!=norm(spec['heading']):raise ValueError('Exact source heading missing.')
    for term in spec['required_terms']:
        if norm(term) not in text:raise ValueError('Required source fact missing: '+term)
    if 'applications from international learners are not accepted' in text:raise ValueError('International admissions restriction blocks this proposal.')
    if url=='https://www.bimm-university.de/fees-finance/':
        paragraphs=[norm(p.get_text(' ',strip=True)) for p in soup.find_all('p')]
        if not re.search(r'page.{0,70}2026.{0,40}only',text):raise ValueError('2026-only tariff scope changed.')
        if not any(all(w in p.split() for w in ['alumni','2026','discount']) and '1 000' in p for p in paragraphs):raise ValueError('Scoped alumni EUR1000 benefit missing.')
        if not any('50%' in p.get_text() and all(w in norm(p.get_text()).split() for w in ['film','media','games','graduates','completing','undergraduate']) for p in soup.find_all('p')):raise ValueError('Named 50-percent graduate/final-year award changed.')
        if not any(all(w in p.split() for w in ['scholarship','2026','intake','only']) for p in paragraphs):raise ValueError('Launch award must remain 2026-intake-only.')
        if not any(all(w in p.split() for w in ['outside','eu','eea','study']) and '2 000' in p and '06 august 2026' in p for p in paragraphs):raise ValueError('Scoped early acceptance EUR2000 benefit/deadline missing.')
        candidates=[]
        for row in soup.find_all('tr'):
            n=norm(row.get_text(' ',strip=True))
            if 'ma popular music practice full time' in n and 'ma music for film games and media full time' in n and '16 950' in n and '11 950' in n:candidates.append(row)
        if len(candidates)!=1:raise ValueError('Exact full-time international MA fee row missing or ambiguous.')
        cells=candidates[0].find_all(['td','th']);assert len(cells)>=3
        if 'deposit 4 000' not in norm(cells[-1].get_text(' ',strip=True)):raise ValueError('Exact international FT MA deposit column changed.')
        if not re.search(r'16[, ]?950',cells[-1].get_text(' ',strip=True)):raise ValueError('EUR16950 must be the international-column amount.')
        if not any('/courses/ma-music-film-media-and-games/' in a.get('href','') for a in soup.find_all('a')):raise ValueError('Named 2026 launch award/course link missing.')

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

def award_amount(spec,a):
    required=['offer_scope_confirmed','international_fee_status_confirmed','offer_accepted','award_confirmed','tuition_reduction_confirmed','comparison_period_confirmed']
    if not isinstance(a,dict) or not all(a.get(k) is True for k in required) or a.get('other_discount_or_scholarship') is not False:return None
    key=a.get('award_key');value=None
    if key=='creative_futures' and a.get('qualifying_bimm_award_completed') is True:value=Decimal('1000')
    elif key=='early_acceptance' and all(a.get(k) is True for k in ['outside_eu_eea_confirmed','not_deferred','deposit_requirement_satisfied']):
        try:
            accepted=date.fromisoformat(a.get('offer_accepted_on',''));paid=date.fromisoformat(a.get('deposit_requirement_satisfied_on',''))
            if accepted.year==paid.year==2026 and accepted<=date(2026,8,6) and paid<=date(2026,8,6):value=Decimal('2000')
        except (ValueError,TypeError):pass
    elif key=='launch_2026' and spec['course_id']=='C_UK010_88' and (a.get('qualifying_bimm_award_completed') is True or a.get('current_final_year_bimm_student_confirmed') is True):
        try:
            percent=Decimal(str(a.get('confirmed_award_percentage')))
            if percent.is_finite() and percent==50:value=Decimal(spec['amount'])/2
        except (InvalidOperation,ValueError,TypeError):pass
    try:
        confirmed=Decimal(str(a.get('confirmed_award_amount')))
        if value is None or not confirmed.is_finite() or confirmed!=value or not 0<confirmed<=Decimal(spec['amount']):return None
    except (InvalidOperation,TypeError,ValueError):return None
    return value

def deposit(spec,academic_year,a):
    amount=None;deadline=None
    if academic_year==spec['academic_year'] and all(a.get(k) is True for k in ['offer_scope_confirmed','international_fee_status_confirmed','deposit_confirmed_for_offer','deposit_deadline_confirmed']):
        try:
            value=Decimal(str(a.get('confirmed_deposit_amount')));d=date.fromisoformat(a.get('confirmed_deposit_deadline',''))
            if value.is_finite() and value==4000 and d.year==2026:amount=value;deadline=d.isoformat()
        except (InvalidOperation,ValueError,TypeError):pass
    return dict(available=amount is not None,amount=amount,currency='EUR',academic_year=academic_year,source_url=spec['fee_url'],policy_checked_at=None,rule='confirmed_exact_berlin_2026_offer' if amount is not None else 'individual_confirmation',is_estimate=False,included_in_tuition=True,label='Confirmed tuition deposit' if amount is not None else 'Confirm deposit amount and deadline',note='Published international Berlin 2026 deposit is EUR4000. Confirm your own offer and deadline. It is credited against tuition, not deducted from net tuition again. No 2027 deposit inferred.',deadline=deadline,missing_facts=[] if amount is not None else ['Exact deposit amount and individual deadline'])
