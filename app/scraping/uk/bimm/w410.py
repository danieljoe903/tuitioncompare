"""Exact W410 year-one scope; funding and second-year amounts remain unverified."""
import copy,hashlib,json,re
from datetime import date
from pathlib import Path
from functools import lru_cache
from decimal import Decimal,InvalidOperation
from django.conf import settings
CID='C_UK010_29'
OWNER='bimm_w410_2027_v1'
PLAN_SHA='154471040ff994877e694811bc139ce7c91e10e6151c67bfb9604f3bf38ba402'
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
@lru_cache(maxsize=4)
def _read(path,mtime,size):
    p=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if digest(p)!=PLAN_SHA:raise ValueError('W410 plan changed; refresh importer and evidence together.')
    return p
def plan():
    path=Path(settings.BASE_DIR)/'data/universities/uk/bimm/w410_import_plan.json';st=path.stat()
    return copy.deepcopy(_read(str(path),st.st_mtime_ns,st.st_size))
def spec():return plan()['spec']
def availability():return plan()['availability']
def source_defaults(evidence):
    s=spec();raw={k:s[k] for k in ['course_id','official_award','qualification','school','campus','delivery_country','study_mode','duration_months','intake_year','academic_year','comparison_period','fee_basis','currency','funding_scope','published_provisional','fee_note']}
    raw.update(importer=OWNER,verified=True,proposal_sha256=digest(s),fee_amount=s['amount'],study_year=1,second_year_fee_verified=False,programme_total_verified=False,applicant_award_verified=False,scholarship_status='awaiting_confirmation',deposit_status='awaiting_confirmation',funding=plan()['funding'],evidence=evidence)
    return dict(academic_year=s['academic_year'],source_url=s['fee_url'],source_course_code='W410',source_course_name=s['official_award'],fee_basis=s['fee_basis'],student_contribution=None,published_total=None,raw_fees=raw)
def fee_error(t,source):
    s=spec()
    try:
        ok=(t.course.university_id=='UK010' and t.residency=='INTL' and all(getattr(t.course,k)==v for k,v in plan()['expected_course'].items()) and t.currency=='GBP' and Decimal(str(t.tuition_fee))==Decimal(s['amount']) and Decimal(str(t.scholarship))==0 and t.tuition_deposit is None and t.scholarship_source_id is None and source is not None)
        if not ok:return 'W410 course or tuition scope differs from reviewed year-one proposal.'
        expected=source_defaults({})
        if any(getattr(source,k)!=v for k,v in expected.items() if k!='raw_fees'):return 'W410 source scope changed.'
        raw=source.raw_fees
        if not isinstance(raw,dict) or any(raw.get(k)!=v for k,v in expected['raw_fees'].items() if k!='evidence'):return 'W410 fee/funding receipt changed.'
        ev=raw.get('evidence',{})
        for url,review in plan()['sources'].items():
            e=ev.get(url,{})
            if not isinstance(e,dict) or not re.fullmatch('[0-9a-f]{64}',e.get('sha256','')):return 'W410 evidence missing.'
            if e.get('method')=='reviewed_web_observations_after_http_failure':
                if e.get('sha256')!=review['review_sha256'] or e.get('reviewed_on')!=review['reviewed_on']:return 'W410 reviewed evidence changed.'
            elif e.get('method')!='live_http_validated':return 'W410 unsupported evidence method.'
        return None
    except (ValueError,TypeError,InvalidOperation,AttributeError):return 'W410 fee guard failed.'
def validate(url,html):
    from bs4 import BeautifulSoup
    p=plan();rule=p['sources'][url];soup=BeautifulSoup(html,'html.parser')
    for tag in soup(['script','style','nav','footer','header']):tag.decompose()
    norm=lambda v:re.sub(r'[^a-z0-9]+',' ',v.casefold().replace('&',' and ')).strip()
    h=soup.find('h1');text=norm(soup.get_text(' ',strip=True))
    if not h or norm(h.get_text(' ',strip=True))!=norm(rule['heading']):raise ValueError('W410 exact heading changed.')
    if any(x in text[:400] for x in ['access denied','just a moment','verify you are human']):raise ValueError('Blocked source response.')
    for term in rule['required_terms']:
        if norm(term) not in text:raise ValueError('W410 source fact missing: '+term)
    if 'ucas.com' in url:
        matches=[row for row in soup.find_all('tr') if 'eu and international' in norm(row.get_text(' ',strip=True))]
        if len(matches)!=1 or not re.search(r'(?:£|GBP\s*)23,?950(?![0-9])',matches[0].get_text(' ',strip=True)):raise ValueError('W410 exact international fee row changed.')
    return True
