"""Pinned UK011 course/fee scopes. Unsupported or stale evidence is quote-free."""
import copy,hashlib,json,re
from datetime import date,timedelta
from decimal import Decimal,InvalidOperation
from functools import lru_cache
from pathlib import Path
from django.conf import settings
from django.utils import timezone

OWNER='birkbeck_taught65_v1'
MARKER='# Birkbeck guarded taught65 comparison v1'
PLAN_SHA='afe2623f6901e5d1e77895bdcd7f980b1a362c1335db76da7b82d84c962f275e'
FIELDS=['title','level','is_active','course_url','start_month','start_year','intake_months','duration','location','work_placement','ucas_cao_code']
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def money(v):
    n=Decimal(str(v))
    if not n.is_finite():raise ValueError('Non-finite amount.')
    return str(n.quantize(Decimal('.01')))
def today_local():return timezone.localdate()
@lru_cache(maxsize=8)
def _load(path,mtime,size):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def data(path):
    p=Path(settings.BASE_DIR)/path;s=p.stat();return _load(str(p),s.st_mtime_ns,s.st_size)
def plan():
    p=data('data/universities/uk/birkbeck/guarded65-plan.json')
    if digest(p)!=PLAN_SHA:raise ValueError('Birkbeck plan changed; review evidence and code together.')
    return p
def manifest():return {s['course_id']:s for s in plan()['specs']}
def funding():
    v=data('data/universities/uk/birkbeck/taught65-fees-funding/funding-review.json')
    if digest(v)!=plan()['funding_sha256']:raise ValueError('Birkbeck funding review changed.')
    return v
def source_defaults(s,evidence):
    raw={k:s[k] for k in ['course_id','qualification','amount','currency','academic_year','study_year','fee_basis','study_mode','delivery','comparison_period','intake_year','intake_month','duration_months','foundation_year','identity_status','funding_status']}
    raw.update(importer=OWNER,verified=True,source_fee_category='International',annual_tuition=s['amount'],proposal_sha256=digest(s),funding_sha256=plan()['funding_sha256'],funding_file='data/universities/uk/birkbeck/taught65-fees-funding/funding-review.json',applicant_award_verified=False,deposit_quote_verified=False,evidence=evidence,continuing_year_fees_guaranteed=False,course_total_verified=False)
    return dict(academic_year=s['academic_year'],source_url=s['course_url'],source_course_code='',source_course_name=s['title'],fee_basis='annual_tuition',student_contribution=None,published_total=None,raw_fees=raw)
def evidence_error(s,ev,today=None,*,public_catalogue=False):
    today=today or today_local()
    try:
        if not isinstance(ev,dict) or ev.get('url')!=s['course_url'] or ev.get('proposal_sha256')!=digest(s):return 'Exact course evidence receipt is missing or changed.'
        checked=date.fromisoformat(ev['checked_on']);expires=date.fromisoformat(ev['expires_on'])
        if not checked<=today<=expires or expires!=checked+timedelta(days=plan()['evidence_max_age_days']):return 'Application/fee evidence has expired or has a future assessment date; recheck this exact route.'
        if not re.fullmatch('[0-9a-f]{64}',ev.get('sha256','')):return 'Source evidence checksum is invalid.'
        if ev.get('method')=='reviewed_capture_after_http_failure':
            if checked.isoformat()!=plan()['assessment_date'] or ev['sha256']!=s['source_sha256']:return 'Reviewed source capture scope changed.'
        elif ev.get('method')!='live_http_validated':return 'Unsupported source evidence method.'
        month={'September':9,'October':10}[s['intake_month']]
        if today>=date(s['intake_year'],month,1):return 'The intake has reached its start month; continued applications have not been confirmed.'
    except (KeyError,ValueError,TypeError):return 'Invalid dated application/fee evidence.'
    return None
def fee_error(t,source,*,public_catalogue=False):
    try:
        from . import corrections4 as C4
        if str(t.course.pk) in C4.manifest():return C4.fee_error(t,source,public_catalogue=public_catalogue)
        from . import corrections5 as C5
        if str(t.course.pk) in C5.manifest():return C5.fee_error(t,source,public_catalogue=public_catalogue)
        c=t.course;s=manifest().get(str(c.pk))
        if not s:return 'Birkbeck exact award, mode, intake or international fee remains under review. No legacy quote is verified.'
        if str(c.university_id)!='UK011' or any(getattr(c,k,None)!=v for k,v in s['expected_course'].items()):return 'Birkbeck course scope differs from the reviewed intake, duration or delivery route.'
        if t.residency!='INTL' or t.currency!='GBP' or money(t.tuition_fee)!=s['amount'] or money(t.scholarship)!='0.00' or t.tuition_deposit is not None or t.scholarship_source_id is not None or source is None:return 'Birkbeck tuition or legacy funding values differ from the reviewed proposal.'
        wanted=source_defaults(s,{})
        if any(getattr(source,k,None)!=v for k,v in wanted.items() if k!='raw_fees'):return 'Birkbeck tuition provenance scope changed.'
        raw=source.raw_fees
        if not isinstance(raw,dict) or any(raw.get(k)!=v for k,v in wanted['raw_fees'].items() if k!='evidence'):return 'Birkbeck fee/funding receipt differs from its pinned proposal.'
        funding()
        return evidence_error(s,raw.get('evidence'),public_catalogue=public_catalogue)
    except (OSError,KeyError,ValueError,TypeError,AttributeError,InvalidOperation):return 'Birkbeck reviewed evidence is unavailable or needs review.'
def selection_error(request,cid):
    try:
        from . import corrections4 as C4
        if cid in C4.manifest():return C4.selection_error(request,C4.manifest()[cid])
        from . import corrections5 as C5
        if cid in C5.manifest():return C5.selection_error(request,C5.manifest()[cid])
        s=manifest().get(cid)
    except (OSError,ValueError,KeyError):return 'Birkbeck reviewed plan requires review.'
    if not s:return 'Birkbeck exact route is under review.'
    expected={'academic_year':s['academic_year'],'intake_year':str(s['intake_year']),'start_year':str(s['intake_year']),'intake_month':s['intake_month'],'start_month':s['intake_month'],'study_mode':'full_time','study_year':'1','comparison_basis':'annual'}
    for k,v in expected.items():
        if k in request.GET and request.GET[k].strip().casefold()!=v.casefold():return 'Select the exact Birkbeck '+k.replace('_',' ')+': '+v+'.'
    return None
def validate_source(s,html):
    from .source_parser import parse,section
    from .fee_scope import select_fee
    old_file=Path(settings.BASE_DIR)/'data/universities/uk/birkbeck/taught65-fees-funding'/s['source_file']
    def heading(text):
        m=re.search(r'<h1\b[^>]*>(.*?)</h1>',text,re.I|re.S)
        return parse(m.group(1)).text() if m else ''
    if not heading(html) or heading(html)!=heading(old_file.read_text(encoding='utf-8')):raise ValueError('Official course heading changed.')
    page=parse(html)
    if not any(x['label']==s['application_route']['label'] and x['url']==s['application_route']['url'] for x in page.links):raise ValueError('Exact dated application route changed or disappeared.')
    fees=section(html,'fees');starts=list(re.finditer(r'<h3\b[^>]*>.*?</h3>',fees,re.I|re.S));blocks=[]
    for i,m in enumerate(starts):blocks.append({'heading':parse(m.group()).text(),'text':parse(fees[m.start():starts[i+1].start() if i+1<len(starts) else len(fees)]).text()})
    row={'stored_title':s['title'],'course_url':s['course_url'],'candidate_routes':[s['application_route']]}
    fee=select_fee(row,dict(fee_blocks=blocks,error=None,url=s['course_url'],sha256='0'*64,html_file=''))
    if fee.get('status')!='supported_fee_proposal' or fee.get('amount')!=s['amount'] or fee.get('source_heading')!=s['fee_heading']:raise ValueError('Exact award/year/mode/international annual fee changed.')
    if s['identity_status']=='documented_pathway' and 'MRes Politics and International Relations' not in page.text():raise ValueError('Exact MRes pathway evidence disappeared.')
    return True

# Birkbeck guarded corrections5 v1
def comparison_manifest():
    from .corrections5 import manifest as corrected_manifest
    original=manifest();extra=corrected_manifest()
    if set(original)&set(extra):raise ValueError("Birkbeck correction identity overlaps original 65.")
    from .corrections4 import manifest as four_manifest
    corrections=four_manifest()
    if (set(original)|set(extra))&set(corrections):raise ValueError("Birkbeck correction identity overlap.")
    return {**original,**extra,**corrections}

# Birkbeck guarded corrections4 v1
