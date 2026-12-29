"""Exact BIMM UK010 reviewed scopes. No cross-campus or cross-year inference."""
import hashlib,json,re
from decimal import Decimal,InvalidOperation
from pathlib import Path
OWNER='bimm_bulk_v1'
MARKER='# BIMM guarded bulk comparison v1'
EXPECTED_DATA_SHA256={'bulk_import_plan.json': '4d1b6bac9a04cd015a4b22a51f43725e2149492b57a3a5a92ba32e52cf4b69d6', 'scholarship_eligibility_drafts.json': 'a2306f25ad588f4ed982ffac2fef4df56ad5ac06f9877e2fc8b1bfa6a07cb3ae', 'reviewed_sources.json': 'e8a8dc36f9ba69bb1fc2efd5862fa8753572d01e8d643c57e25c3a27adb56dce', 'funding_policy_review.json': '3d3119b3be24e168d45e4fcd716f15a31341a32b9308014b8a6fc02410e90cf0'}
FIELDS=['title','level','is_active','course_url','start_month','start_year','intake_months','duration','location','work_placement','ucas_cao_code']
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def money(value):
    n=Decimal(str(value))
    if not n.is_finite():raise ValueError('Non-finite amount.')
    return str(n.quantize(Decimal('.01')))
def normal(text):return re.sub(r'[^a-z0-9]+',' ',str(text).casefold().replace('&',' and ')).strip()
def data(name):
    from django.conf import settings
    raw=(Path(settings.BASE_DIR)/'data/universities/uk/bimm'/name).read_bytes()
    value=json.loads(raw.decode('utf-8-sig'))
    if name in EXPECTED_DATA_SHA256 and digest(value)!=EXPECTED_DATA_SHA256[name]:raise ValueError('BIMM reviewed data changed: '+name+'. Refresh the evidence and importer together.')
    return value
def plan():return data('bulk_import_plan.json')
def manifest():return {s['course_id']:s for s in plan()['proposals']}
def comparison_manifest():
    from .extension16 import manifest as extra
    from .remaining47 import fee_specs
    # BIMM W410 guarded year-one v1
    from .w410 import CID,spec
    # BIMM three advertised routes v1
    from .documentary2027 import CID as doc_id,spec as doc_spec
    return {**manifest(),**extra(),**fee_specs(),CID:spec(),doc_id:doc_spec()}
def expected_course(spec):
    from .documentary2027 import CID as doc_id,plan as doc_plan
    if spec["course_id"]==doc_id:return doc_plan()["expected_course"]
    from .w410 import CID,plan as w410_plan
    if spec["course_id"]==CID:return w410_plan()["expected_course"]
    original=next(c for c in plan()['snapshot']['courses'] if c['course_id']==spec['course_id'])
    return {**{k:original[k] for k in FIELDS},**spec['course_changes']}
def raw_for(spec,evidence):
    return {'importer':OWNER,'verified':True,'course_id':spec['course_id'],'proposal_sha256':digest(spec),'fee_amount':spec['amount'],'study_mode':spec['study_mode'],'delivery_country':spec['delivery_country'],'school':spec['school'],'campus':spec['campus'],'qualification':spec['qualification'],'official_award':spec['official_award'],'intake_year':spec['intake_year'],'duration_months':spec['duration_months'],'funding_scope':spec['funding_scope'],'comparison_period':spec['comparison_period'],'academic_year':spec['academic_year'],'fee_basis':spec['fee_basis'],'evidence':evidence,'funding_policy_file':'data/universities/uk/bimm/funding_policy_review.json','eligibility_file':'data/universities/uk/bimm/scholarship_eligibility_drafts.json','funding_policy_sha256':digest(data('funding_policy_review.json')),'applicant_award_verified':False,'exact_start_date_followup':spec['intake_year']==2027,'fee_note':spec['fee_note']}
def source_defaults(spec,evidence):
    return dict(academic_year=spec['academic_year'],source_url=spec['fee_url'],source_course_code=spec['course_code'],source_course_name=spec['official_award'],fee_basis=spec['fee_basis'],student_contribution=None,published_total=None,raw_fees=raw_for(spec,evidence))
def fee_error(tuition,source):
    from .documentary2027 import CID as doc_id,fee_error as doc_error
    if tuition.course.pk==doc_id:return doc_error(tuition,source)
    from .w410 import CID,fee_error as w410_error
    if tuition.course.pk==CID:return w410_error(tuition,source)
    from .remaining47 import fee_specs,fee_error as overseas_error
    if tuition.course.pk in fee_specs():return overseas_error(tuition,source)
    from .extension16 import manifest as extra,fee_error as extra_error
    if tuition.course.pk in extra():return extra_error(tuition,source)
    c=tuition.course;s=manifest().get(c.pk)
    if s is None:return 'BIMM exact award, route, campus, mode, intake or fee remains under review. No legacy amount is verified.'
    r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    try:
        ok=(str(c.university_id)=='UK010' and all(getattr(c,k,None)==v for k,v in expected_course(s).items()) and tuition.residency=='INTL' and tuition.currency==s['currency'] and money(tuition.tuition_fee)==s['amount'] and money(tuition.scholarship)=='0.00' and tuition.tuition_deposit is None and tuition.scholarship_source_id is None and source and source.source_url==s['fee_url'] and source.academic_year==s['academic_year'] and source.fee_basis==s['fee_basis'] and source.source_course_name==s['official_award'] and source.source_course_code==s['course_code'] and r.get('importer')==OWNER and r.get('verified') is True and r.get('proposal_sha256')==digest(s) and r.get('course_id')==c.pk and r.get('fee_amount')==s['amount'] and r.get('funding_policy_sha256')==digest(data('funding_policy_review.json')) and all(r.get(k)==s[k] for k in ['study_mode','intake_year','school','campus','delivery_country','duration_months','funding_scope','comparison_period','academic_year','fee_basis']))
        ev=r.get('evidence',{});ok=ok and all(isinstance(ev.get(u),dict) and len(ev[u].get('sha256',''))==64 and ev[u].get('method') in ['live_http_validated','reviewed_web_observations_after_http403','reviewed_web_observations_after_ucas_timeout'] for u in required_urls(s))
        if any(ev.get(u,{}).get('method')=='reviewed_web_observations_after_ucas_timeout' for u in required_urls(s)):
            from .network import UCAS_TIMEOUT_URLS
            ok=ok and all(ev.get(u,{}).get('method')!='reviewed_web_observations_after_ucas_timeout' or u in UCAS_TIMEOUT_URLS for u in required_urls(s))
    except (InvalidOperation,ValueError,TypeError,AttributeError):ok=False
    return None if ok else 'BIMM course, fee or provenance differs from its exact reviewed scope.'
def required_urls(s):
    urls={s['course_url'],s['cohort_url'],s['fee_url']}
    if s['funding_scope']=='music_2026':urls.add('https://www.bimm.ac.uk/fees-finance/')
    if s['funding_scope']=='metstudios_2026':urls.add('https://www.metstudios.ac.uk/international/fees-finance/')
    return sorted(urls)
def validate_page(url,html,specs):
    from bs4 import BeautifulSoup
    soup=BeautifulSoup(html,'html.parser')
    for tag in soup(['script','style','nav','footer','header']):tag.decompose()
    text=soup.get_text(' ',strip=True);n=normal(text)
    if len(n)<250 or any(z in n[:400] for z in ['access denied','just a moment','verify you are human']):raise ValueError('Blocked/empty source response.')
    def need(terms):
        for t in terms:
            if normal(t) not in n:raise ValueError('Required source fact missing: '+t+' at '+url)
    if url=='https://www.bimm.ac.uk/international/fees-finance/':
        need(['International tuition fees 2026/27','15,950','per year','full-time','4,000','1,000','government','personal loan','06 August 2026','2,000','6,000','cannot be combined']);return
    if url=='https://www.bimm.ac.uk/fees-finance/':
        need(['Creative Futures','1,000','2026','postgraduate','cannot be used']);return
    if url=='https://www.metstudios.ac.uk/international/fees-finance/':
        need(['2026','4,000','1,000','06 August 2026','2,000']);return
    used=[s for s in specs if url in [s['course_url'],s['cohort_url'],s['fee_url']]]
    for s in used:
        if 'ucas.com' in url:
            need(['BIMM','full-time',s['campus']])
            # Cohort list entries must carry title, mode, duration and intake together, not in navigation.
            if 'search/courses' in url or '/unis/' in url:
                title=s['official_award']
                for prefix in ['BA (Hons) ','BMus (Hons) ','MA ','CertHE ']:title=title.removeprefix(prefix)
                title=title.replace('&','and')
                nn=n.replace(' and ',' and ');nt=normal(title)
                found=False
                # & in listings normalises to space; tolerate conjunction punctuation only.
                alternatives=[nt,nt.replace(' and ',' ')]
                for at in alternatives:
                    for m in re.finditer(re.escape(at),nn):
                        chunk=nn[m.start():m.start()+420]
                        if 'september 2026' in chunk and ('full time' in chunk or s['official_award']=='MA Popular Music Practice'):found=True
                if not found:raise ValueError('No matching 2026 full-time cohort listing: '+s['course_id'])
            else:
                need([s['official_award'].replace('BA (Hons) ','').replace('BMus (Hons) ','').replace('MA ','').replace('CertHE ','').replace('&','and')])
                if s['intake_year']==2026:need(['September 2026'])
            continue
        if url==s['course_url']:
            h=soup.find('h1');heading=normal(h.get_text(' ',strip=True) if h else '')
            allowed_headings={normal(s['official_award'])}
            if s['course_id']=='C_UK010_27' and url=='https://www.bimm.ac.uk/courses/cert-he-music-production/':
                allowed_headings.add(normal('Certificate of Higher Education Music Production'))
                need(['W322','1 year','full-time','London'])
            if heading not in allowed_headings:raise ValueError('Course H1/qualification changed: '+s['course_id'])
            # Campus is verified against this route's published delivery list, not parent university country.
            need([s['campus']])
            if s['school_key']=='music':need(['full-time'])
        if url==s['fee_url']:
            need(['International','15,950' if s['amount']=='15950.00' else '16,500',str(s['intake_year'])])
            if s['fee_basis']=='annual_tuition':need(['per year'])
            else:need(['one-year full-time','Manchester','20 September 2027','4 September 2028','Creative Futures','1,000','cannot be used'])
    return True
