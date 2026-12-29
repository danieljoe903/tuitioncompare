"""Five exact-scope corrections. January application eligibility is separately confirmed."""
import hashlib,json,re
from datetime import date,timedelta
from pathlib import Path
from decimal import InvalidOperation
from django.conf import settings
from . import core as B
from .source_parser import parse,section
OWNER='birkbeck_corrections5_v1'
PLAN_SHA='f8161b3762b428c7387250d01205cc5c2992db62bee1ec99a1a6aa877004294b'
REL='data/universities/uk/birkbeck/corrections5'
MARKER='# Birkbeck guarded corrections5 v1'
def plan():
    p=B.data(REL+'/plan.json')
    if B.digest(p)!=PLAN_SHA:raise ValueError('Birkbeck corrections5 plan changed.')
    return p
def manifest():return {s['course_id']:s for s in plan()['specs']}
def capture(s):
    p=Path(settings.BASE_DIR)/REL/s['source_file'];blob=p.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=s['source_sha256']:raise ValueError('Pinned exact source capture changed.')
    return blob

def deadline_section(html):
    text=parse(html).text();start=text.index('January 2027 intake: application deadlines');end=text.index('Academic entry requirements',start)
    return text[start:end].strip()
def validate_deadlines(blob):
    s=plan()['sources']['international--entry-requirements'];p=Path(settings.BASE_DIR)/REL/s['html_file'];old=p.read_bytes()
    if hashlib.sha256(old).hexdigest()!=s['sha256']:raise ValueError('Pinned deadline capture changed.')
    if deadline_section(blob.decode('utf-8'))!=deadline_section(old.decode('utf-8')):raise ValueError('January deadline/category guidance changed; re-review required.')
    return True
def validate_identity(blob):
    if hashlib.sha256(blob).hexdigest()!=plan()['sources']['spec-1']['sha256']:raise ValueError('Documented former-title specification changed; re-review required.')
    return True
def validate_source(s,blob):
    html=blob.decode('utf-8');h=re.search(r'<h1\b[^>]*>(.*?)</h1>',html,re.I|re.S)
    if not h or parse(h.group(1)).text()!=s['source_heading']:raise ValueError('Official course identity heading changed.')
    if s['application_route'] not in parse(html).links:raise ValueError('Exact qualification/mode/intake application route disappeared.')
    fees=section(html,'fees');heads=list(re.finditer(r'<h3\b[^>]*>.*?</h3>',fees,re.I|re.S));matches=[]
    for i,m in enumerate(heads):
        if parse(m.group()).text()==s['fee_heading']:matches.append(parse(fees[m.start():heads[i+1].start() if i+1<len(heads) else len(fees)]).text())
    if len(matches)!=1:raise ValueError('Exact fee block is missing or duplicated.')
    text=matches[0];year=s['academic_year'].replace('/','-');label=('Full-time' if s['study_mode']=='full_time' else 'Part-time')+' international students: £'+format(int(float(s['amount'])),',')+' per year'
    if 'Academic year '+year not in text or text.count(label)!=1:raise ValueError('Exact international annual fee/year/mode changed.')
    # A second international value for the selected study mode must not be silently accepted.
    prefix=('Full-time' if s['study_mode']=='full_time' else 'Part-time')+' international students:'
    if text.count(prefix)!=1:raise ValueError('Ambiguous international fee value.')
    return True

def source_defaults(s,evidence):
    keys=['course_id','qualification','amount','currency','academic_year','study_year','fee_basis','study_mode','delivery','comparison_period','intake_year','intake_month','duration_months','foundation_year','identity_status','funding_status','application_scope']
    raw={k:s[k] for k in keys};raw.update(importer=OWNER,verified=True,source_fee_category='International',annual_tuition=s['amount'],proposal_sha256=B.digest(s),funding_sha256=B.digest(plan()['funding_review']),funding_file=REL+'/plan.json',applicant_award_verified=False,deposit_quote_verified=False,evidence=evidence,continuing_year_fees_guaranteed=False,course_total_verified=False,application_route=s['application_route'])
    return dict(academic_year=s['academic_year'],source_url=s['course_url'],source_course_code='',source_course_name=s['title'],fee_basis='annual_tuition',student_contribution=None,published_total=None,raw_fees=raw)
def evidence_error(s,ev,today=None,*,public_catalogue=False):
    today=today or B.today_local()
    try:
        checked=date.fromisoformat(ev['checked_on']);expires=date.fromisoformat(ev['expires_on'])
        if not checked<=today<=expires or expires!=checked+timedelta(days=plan()['evidence_max_age_days']):return 'Exact application/fee evidence expired or has a future check date.'
        expected={'course':{'url':s['course_url'],'sha256':s['source_sha256']}}
        if s['intake_month']=='January':expected['deadlines']=plan()['sources']['international--entry-requirements']
        if s['identity_status']=='documented_former_title':expected['identity']=plan()['sources']['spec-1']
        if ev.get('proposal_sha256')!=B.digest(s) or set(ev.get('sources',{}))!=set(expected):return 'Exact evidence receipt/dependencies changed.'
        for key,source in expected.items():
            v=ev['sources'][key]
            if v.get('url')!=source['url'] or not re.fullmatch('[0-9a-f]{64}',v.get('sha256','')):return 'Invalid source receipt.'
            if v.get('method')=='reviewed_capture_after_http_failure':
                if checked.isoformat()!=plan()['assessment_date'] or v['sha256']!=source['sha256']:return 'Reviewed capture date/scope changed.'
            elif v.get('method')!='live_http_validated':return 'Unsupported evidence method.'
        if today>=date(s['intake_year'],{'January':1,'October':10}[s['intake_month']],1):return 'Intake start month reached; continued applications unconfirmed.'
        if s['intake_month']=='January' and today>date.fromisoformat(plan()['january_latest_application_deadline']):return 'January differential-evidence application deadline has passed; other categories are not confirmed open.'
    except (KeyError,ValueError,TypeError,AttributeError):return 'Invalid exact evidence receipt.'
    return None

def fee_error(t,source,*,public_catalogue=False):
    try:
        s=manifest().get(str(t.course.pk))
        if not s or str(t.course.university_id)!='UK011' or any(getattr(t.course,k,None)!=v for k,v in s['expected_course'].items()):return 'Birkbeck corrected course scope differs from reviewed identity, mode, duration or intake.'
        if source is None or t.residency!='INTL' or t.currency!='GBP' or B.money(t.tuition_fee)!=s['amount'] or B.money(t.scholarship)!='0.00' or t.scholarship_source_id is not None or t.tuition_deposit is not None:return 'Corrected tuition or legacy funding does not match its guarded receipt.'
        wanted=source_defaults(s,{})
        if any(getattr(source,k,None)!=v for k,v in wanted.items() if k!='raw_fees'):return 'Corrected tuition provenance changed.'
        raw=source.raw_fees
        if not isinstance(raw,dict) or any(raw.get(k)!=v for k,v in wanted['raw_fees'].items() if k!='evidence'):return 'Corrected fee/funding scope changed.'
        return evidence_error(s,raw.get('evidence'),public_catalogue=public_catalogue)
    except (OSError,KeyError,ValueError,TypeError,AttributeError,InvalidOperation):return 'Birkbeck corrected fee requires evidence review.'

def application_confirmation_error(request,s):
    root=getattr(request,'session',{}).get('application_eligibility',{});uni=root.get('UK011',{}) if isinstance(root,dict) else {};a=uni.get(s['course_id'],{}) if isinstance(uni,dict) else {}
    scope={k:s[k] for k in ['course_id','academic_year','intake_year','intake_month','qualification','study_mode','delivery']}
    if not isinstance(a,dict) or any(a.get(k)!=v for k,v in scope.items()):return 'Confirm the exact January application deadline category before quoting this intake.'
    if a.get('deadline_category')!='student_visa_differential_evidence' or a.get('category_confirmed') is not True or a.get('confirmation_source_url')!='https://www.bbk.ac.uk/international/entry-requirements':return 'This January quote requires confirmed differential-evidence application scope; other categories are not confirmed open.'
    try:
        checked=date.fromisoformat(a['checked_on']);expires=date.fromisoformat(a['valid_until']);today=B.today_local()
        if not checked<=today<=expires or not 0<=(expires-checked).days<=14 or expires>date.fromisoformat(plan()['january_latest_application_deadline']):return 'January application-category confirmation is expired or invalid.'
    except (KeyError,ValueError,TypeError):return 'January application-category confirmation is missing or invalid.'
    return None

def selection_error(request,s):
    expected={'academic_year':s['academic_year'],'intake_year':str(s['intake_year']),'start_year':str(s['intake_year']),'intake_month':s['intake_month'],'start_month':s['intake_month'],'study_mode':s['study_mode'],'delivery':s['delivery'],'study_year':'1','comparison_basis':'annual','qualification':s['qualification']}
    for k,v in expected.items():
        if k in request.GET and request.GET[k].strip().casefold()!=v.casefold():return 'Select the exact corrected Birkbeck '+k.replace('_',' ')+': '+v+'.'
    if s['explicit_selection_required'] and any(request.GET.get(k,'').strip().casefold()!=s[k] for k in ['study_mode','delivery']):return 'Select the published '+s['study_mode'].replace('_',' ')+' / '+s['delivery'].replace('_',' ')+' scope explicitly; no campus full-time substitution.'
    if s['intake_month']=='January':return application_confirmation_error(request,s)
    return None
