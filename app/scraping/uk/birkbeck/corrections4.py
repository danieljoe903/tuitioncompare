"""Four accepted title/qualification mappings with exact autumn fee and source guards."""
import hashlib,json,re
from datetime import date,timedelta
from pathlib import Path
from decimal import InvalidOperation
from django.conf import settings
from . import core as B
from .source_parser import parse,section
OWNER='birkbeck_corrections4_v1'
PLAN_SHA='dcd2ed4a51b6828570415c50fb626372043d0cf2086d2810c9146c27bad07aa5'
REL='data/universities/uk/birkbeck/corrections4'
MARKER='# Birkbeck guarded corrections4 v1'
def plan():
    p=B.data(REL+'/plan.json')
    if B.digest(p)!=PLAN_SHA:raise ValueError('Birkbeck corrections4 plan changed.')
    return p
def manifest():return {s['course_id']:s for s in plan()['specs']}
def capture(s):
    p=Path(settings.BASE_DIR)/REL/s['source_file'];blob=p.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=s['source_sha256']:raise ValueError('Pinned exact source capture changed.')
    return blob

def validate_identity(s,blob):
    if hashlib.sha256(blob).hexdigest()!=plan()['sources'][s['identity_key']]['sha256']:raise ValueError('Exact qualification specification changed; re-review required.')
    return True

def guidance(blob,key):
    text=parse(blob.decode('utf-8')).text()
    if key=='autumn-applications':
        match=re.search(r'Applications for October 2027 undergraduate study are now open\.?',text)
        if not match:raise ValueError('October 2027 undergraduate application opening is no longer confirmed.')
        return match.group()
    start=text.index('You can start applying for Postgraduate courses')
    first=text[start:].split('\n')[0]
    if 'October 2027 entry:' not in text or 'Late September' not in text:raise ValueError('October 2027 postgraduate application guidance changed.')
    return first

def validate_admissions(s,blob):
    src=plan()['sources'][s['admissions_key']];p=Path(settings.BASE_DIR)/REL/src['html_file'];old=p.read_bytes()
    if hashlib.sha256(old).hexdigest()!=src['sha256']:raise ValueError('Pinned admissions capture changed.')
    if guidance(blob,s['admissions_key'])!=guidance(old,s['admissions_key']):raise ValueError('Autumn application guidance changed; re-review required.')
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
    keys=['course_id','qualification','amount','currency','academic_year','study_year','fee_basis','study_mode','delivery','comparison_period','intake_year','intake_month','duration_months','foundation_year','identity_status','funding_status','application_scope','mapping_evidence']
    raw={k:s[k] for k in keys};raw.update(importer=OWNER,verified=True,source_fee_category='International',annual_tuition=s['amount'],proposal_sha256=B.digest(s),funding_sha256=B.digest(plan()['funding_review']),funding_file=REL+'/plan.json',applicant_award_verified=False,deposit_quote_verified=False,evidence=evidence,continuing_year_fees_guaranteed=False,course_total_verified=False,application_route=s['application_route'])
    return dict(academic_year=s['academic_year'],source_url=s['course_url'],source_course_code='',source_course_name=s['title'],fee_basis='annual_tuition',student_contribution=None,published_total=None,raw_fees=raw)
def evidence_error(s,ev,today=None,*,public_catalogue=False):
    today=today or B.today_local()
    try:
        checked=date.fromisoformat(ev['checked_on']);expires=date.fromisoformat(ev['expires_on'])
        if not checked<=today<=expires or expires!=checked+timedelta(days=plan()['evidence_max_age_days']):return 'Exact application/fee evidence expired or has a future check date.'
        expected={'course':{'url':s['course_url'],'sha256':s['source_sha256']},'identity':plan()['sources'][s['identity_key']],'admissions':plan()['sources'][s['admissions_key']]}
        if s['redirect_key']:expected['redirect']=plan()['sources'][s['redirect_key']]
        if ev.get('proposal_sha256')!=B.digest(s) or set(ev.get('sources',{}))!=set(expected):return 'Exact evidence receipt/dependencies changed.'
        for key,source in expected.items():
            v=ev['sources'][key]
            if v.get('url')!=source['url'] or not re.fullmatch('[0-9a-f]{64}',v.get('sha256','')):return 'Invalid source receipt.'
            if key=='redirect' and v.get('final_url')!=s['course_url']:return 'Former-title redirect target changed.'
            if v.get('method')=='reviewed_capture_after_http_failure':
                if checked.isoformat()!=plan()['assessment_date'] or v['sha256']!=source['sha256']:return 'Reviewed capture date/scope changed.'
            elif v.get('method')!='live_http_validated':return 'Unsupported evidence method.'
        if today>=date(s['intake_year'],{'October':10}[s['intake_month']],1):return 'Intake start month reached; continued applications unconfirmed.'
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

def selection_error(request,s):
    expected={'academic_year':s['academic_year'],'intake_year':str(s['intake_year']),'start_year':str(s['intake_year']),'intake_month':s['intake_month'],'start_month':s['intake_month'],'study_mode':s['study_mode'],'delivery':s['delivery'],'study_year':'1','comparison_basis':'annual','qualification':s['qualification']}
    for k,v in expected.items():
        if k in request.GET and request.GET[k].strip().casefold()!=v.casefold():return 'Select the exact corrected Birkbeck '+k.replace('_',' ')+': '+v+'.'
    if s['explicit_selection_required'] and any(request.GET.get(k,'').strip().casefold()!=s[k] for k in ['study_mode','delivery']):return 'Select the published '+s['study_mode'].replace('_',' ')+' / '+s['delivery'].replace('_',' ')+' scope explicitly; no campus full-time substitution.'
    return None
