"""Exact Berlin 2027 whole-course fee and conditional alumni award scope."""
import copy,hashlib,json,re
from datetime import date
from pathlib import Path
from functools import lru_cache
from decimal import Decimal,InvalidOperation
from django.conf import settings
CID='C_UK010_79'
OWNER='bimm_documentary_2027_v1'
PLAN_SHA='466122e350583dfe748ef6412a363000828b60e3097538e97790116293a34daf'
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
@lru_cache(maxsize=4)
def _read(path,mtime,size):
    p=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if digest(p)!=PLAN_SHA:raise ValueError('Documentary plan changed; refresh importer and evidence together.')
    return p
def plan():
    path=Path(settings.BASE_DIR)/'data/universities/uk/bimm/three_routes_plan.json';st=path.stat()
    return copy.deepcopy(_read(str(path),st.st_mtime_ns,st.st_size))
def spec():return plan()['spec']
def availability():return plan()['availability']
def source_defaults(evidence):
    s=spec();raw={k:s[k] for k in ['course_id','official_award','qualification','school','campus','delivery_country','study_mode','duration_months','intake_year','academic_year','comparison_period','fee_basis','currency','funding_scope','published_provisional','fee_note']}
    raw.update(importer=OWNER,verified=True,proposal_sha256=digest(s),fee_amount=s['amount'],study_year=1,programme_total_verified=True,applicant_award_verified=False,scholarship_status='conditional_eligibility_and_award_confirmation_required',deposit_status='awaiting_confirmation',funding=plan()['funding'],evidence=evidence)
    return dict(academic_year=s['academic_year'],source_url=s['fee_url'],source_course_code='',source_course_name=s['official_award'],fee_basis=s['fee_basis'],student_contribution=None,published_total=None,raw_fees=raw)
def fee_error(t,source):
    s=spec()
    try:
        ok=(t.course.university_id=='UK010' and t.residency=='INTL' and all(getattr(t.course,k)==v for k,v in plan()['expected_course'].items()) and t.currency=='EUR' and Decimal(str(t.tuition_fee))==Decimal(s['amount']) and Decimal(str(t.scholarship))==0 and t.tuition_deposit is None and t.scholarship_source_id is None and source is not None)
        if not ok:return 'Documentary course or tuition scope differs from reviewed full-time programme proposal.'
        expected=source_defaults({})
        if any(getattr(source,k)!=v for k,v in expected.items() if k!='raw_fees'):return 'Documentary source scope changed.'
        raw=source.raw_fees
        if not isinstance(raw,dict) or any(raw.get(k)!=v for k,v in expected['raw_fees'].items() if k!='evidence'):return 'Documentary fee/funding receipt changed.'
        ev=raw.get('evidence',{})
        for url,review in plan()['sources'].items():
            e=ev.get(url,{})
            if not isinstance(e,dict) or not re.fullmatch('[0-9a-f]{64}',e.get('sha256','')):return 'Documentary evidence missing.'
            if e.get('method')=='reviewed_web_observations_after_http_failure':
                if e.get('sha256')!=review['review_sha256'] or e.get('reviewed_on')!=review['reviewed_on']:return 'Documentary reviewed evidence changed.'
            elif e.get('method')!='live_http_validated':return 'Documentary unsupported evidence method.'
        return None
    except (ValueError,TypeError,InvalidOperation,AttributeError):return 'Documentary fee guard failed.'
def validate(url,html):
    from bs4 import BeautifulSoup
    rule=plan()['sources'][url];soup=BeautifulSoup(html,'html.parser')
    for tag in soup(['script','style','nav','footer','header']):tag.decompose()
    norm=lambda v:re.sub(r'[^a-z0-9]+',' ',v.casefold().replace('&',' and ')).strip()
    h=soup.find('h1');text=norm(soup.get_text(' ',strip=True))
    if not h or norm(h.get_text(' ',strip=True))!=norm(rule['heading']):raise ValueError('Exact Documentary course heading changed.')
    if any(t in text[:400] for t in ['access denied','just a moment','verify you are human']):raise ValueError('Blocked source response.')
    for term in rule['required_terms']:
        if norm(term) not in text:raise ValueError('Documentary source fact missing: '+term)
    if 'metfilmschool.ac.uk' in url:
        at=text.find('dates and prices')
        if at<0:at=text.find('dates prices')
        if at<0:raise ValueError('Exact dated programme price section missing.')
        price=text[at:text.find('creative futures discount',at)]
        if not all(norm(t) in price for t in ['Berlin','20 September 2027','22 September 2028','20,500','International Students','cover the duration']):raise ValueError('Exact Berlin September 2027 programme price missing.')
        # Require international EUR20500, excluding a nearby home fee/currency.
        if not re.search(r'€\s*20,?500\s*[–—-]\s*International Students',soup.get_text(' ',strip=True),re.I):raise ValueError('Exact EUR international fee changed.')
    return True

def award_amount(s,answers):
    required=['offer_scope_confirmed','international_fee_status_confirmed','offer_accepted','award_confirmed','tuition_reduction_confirmed','comparison_period_confirmed','qualifying_bimm_or_metfilm_award_completed']
    if not isinstance(answers,dict) or not all(answers.get(k) is True for k in required) or answers.get('other_discount_or_scholarship') is not False or answers.get('award_key')!='creative_futures':return None
    try:
        v=Decimal(str(answers.get('confirmed_award_amount')))
        return v if v.is_finite() and v==Decimal('1000') and s['currency']=='EUR' and s['academic_year']=='2027/28' else None
    except (ValueError,TypeError,InvalidOperation):return None

def deposit(s,academic_year):
    return dict(available=False,amount=None,currency='EUR',academic_year=academic_year,source_url=None,policy_checked_at=None,rule='individual_confirmation',is_estimate=False,included_in_tuition=True,label='Deposit applicability awaiting confirmation',note='Confirm deposit applicability, amount and deadline for Berlin September 2027 with MetFilm School. Historical 2026 deposits do not establish this offer requirement. A tuition deposit is credited toward tuition, not an extra deduction.',deadline=None,missing_facts=['Exact offer deposit requirement and deadline'])
