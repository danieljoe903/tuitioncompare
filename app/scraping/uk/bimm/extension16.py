"""New 16 UK fee scopes; original 35 are retained independently."""
import json,re,hashlib
from decimal import Decimal,InvalidOperation
from pathlib import Path
from .core import digest,normal,money,FIELDS,expected_course
OWNER='bimm_remaining16_v1'
PIN={'remaining67_scholarship_questions.json': '25654a3a61f47e142e4bc7e91b79949ec27efeecf063a863d5da332bde3f2495', 'remaining16_import_plan.json': '0b470405a65f4f2b290f2d3256fa04ace69e422091d148f98a0707aef7d248e5', 'remaining16_source_observations.json': 'c87fc0aa2fb8030a81670fe5cf43c37ecd0b179422f3f87782ba2a50384725f1', 'remaining67_funding_review.json': 'f967aff3d27a3cbe1cc1016409070ed65349150049c186f10f078b6557808674'}

def data(name):
    from django.conf import settings
    value=json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bimm'/name).read_text(encoding='utf-8-sig'))
    if name in PIN and digest(value)!=PIN[name]:raise ValueError('BIMM extension review changed: '+name)
    return value

def plan():return data('remaining16_import_plan.json')
def manifest():return {s['course_id']:s for s in plan()['proposals']}
def urls(s):return sorted({s['course_url'],s['cohort_url'],s['fee_url']}|({'https://www.metstudios.ac.uk/international/fees-finance/'} if s['funding_scope']=='metstudios_design_2026' else set()))
def defaults(s,evidence):
    raw={k:s[k] for k in ['course_id','school','campus','delivery_country','qualification','official_award','study_mode','intake_year','duration_months','funding_scope','comparison_period','academic_year','fee_basis','published_provisional','fee_note']}
    raw.update(importer=OWNER,verified=True,proposal_sha256=digest(s),fee_amount=s['amount'],evidence=evidence,funding_policy_file='data/universities/uk/bimm/remaining67_funding_review.json',funding_policy_sha256=digest(data('remaining67_funding_review.json')),eligibility_file='data/universities/uk/bimm/remaining67_scholarship_questions.json',applicant_award_verified=False)
    return dict(academic_year=s['academic_year'],source_url=s['fee_url'],source_course_name=s['official_award'],source_course_code=s['course_code'],fee_basis=s['fee_basis'],student_contribution=None,published_total=None,raw_fees=raw)
def fee_error(t,source):
    c=t.course;s=manifest().get(c.pk);raw=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    if s is None:return 'Course is outside the remaining-16 scope.'
    try:
        ok=(c.university_id=='UK010' and all(getattr(c,k,None)==v for k,v in expected_course(s).items()) and c.is_active and not c.work_placement and t.residency=='INTL' and t.currency=='GBP' and money(t.tuition_fee)==s['amount'] and money(t.scholarship)=='0.00' and t.tuition_deposit is None and t.scholarship_source_id is None and source and all(getattr(source,k)==v for k,v in defaults(s,{}).items() if k!='raw_fees') and raw.get('importer')==OWNER and raw.get('verified') is True and raw.get('proposal_sha256')==digest(s) and raw.get('fee_amount')==s['amount'] and raw.get('funding_policy_sha256')==digest(data('remaining67_funding_review.json')) and all(raw.get(k)==s[k] for k in ['course_id','school','campus','delivery_country','study_mode','intake_year','duration_months','funding_scope','comparison_period','academic_year','fee_basis','published_provisional']))
        evidence=raw.get('evidence',{});ok=ok and all(len(evidence.get(u,{}).get('sha256',''))==64 and evidence[u].get('method') in ['live_http_validated','reviewed_web_observations_after_http403','reviewed_web_observations_after_ucas_timeout'] for u in urls(s))
    except (AttributeError,ValueError,TypeError,InvalidOperation):ok=False
    return None if ok else 'BIMM extension fee/course/funding provenance differs from the reviewed exact scope.'
def validate_page(url,html,specs):
    from bs4 import BeautifulSoup
    soup=BeautifulSoup(html,'html.parser')
    for tag in soup(['script','style','nav','footer','header']):tag.decompose()
    text=soup.get_text(' ',strip=True);n=normal(text)
    if len(n)<200 or any(z in n[:350] for z in ['access denied','just a moment','verify you are human']):raise ValueError('Blocked or empty source response.')
    if 'applications from international learners are not accepted' in n:raise ValueError('Published international-admissions restriction; fee cannot be approved.')
    def need(*terms):
        for v in terms:
            if normal(v) not in n:raise ValueError('Required source fact missing: '+v+' at '+url)
    if url=='https://www.metstudios.ac.uk/international/fees-finance/':need('2026','4,000','1,000','government','personal loan','06 August 2026');return
    for s in specs:
        if url not in urls(s):continue
        title=s['official_award']
        if url==s['course_url']:
            h=soup.find('h1')
            if not h or normal(h.get_text(' ',strip=True))!=normal(title):raise ValueError('Exact award H1 changed: '+s['course_id'])
            need(s['campus'])
            if s['course_code']:need(s['course_code'])
        if url==s['cohort_url']:
            short=title
            for pre in ['BA (Hons) ','MA ']:short=short.removeprefix(pre)
            short=short.replace(' (Post Production)','')
            need(short,'full-time',str(s['intake_year']))
            if '/search/' in url:
                # Dynamic provider search results must show the route/mode/cohort together within the BIMM result.
                matches=list(re.finditer(re.escape(normal(short)),n));found=False
                for m in matches:
                    chunk=n[max(0,m.start()-300):m.end()+400]
                    if 'bimm' in chunk and 'full time' in chunk and str(s['intake_year']) in chunk:found=True
                if not found:raise ValueError('Exact BIMM mode/cohort result not reproduced: '+s['course_id'])
            else:need(s['campus'])
            if s['course_id']=='C_UK010_42':need('BDPP','BIMM University','3 Years','September 2027','provisional')
        if url==s['fee_url']:
            need('international',str(s['intake_year']))
            amount=int(Decimal(s['amount']));pattern=r'(?<!\d)'+str(amount//1000)+r'[, ]?'+str(amount%1000).zfill(3)+r'(?:\.00)?(?!\d)'
            if not re.search(pattern,text):raise ValueError('Reviewed fee missing: '+s['course_id'])
            if s['fee_basis']=='annual_tuition':need('per year')
            else:need('prices below cover the duration','20 September 2027')
            if s['published_provisional'] and s['course_id']!='C_UK010_42':need('provisional')
        if s['funding_scope']=='metfilm_pg_2027' and url==s['course_url']:need('Creative Futures','1,000','2027','cannot be used','undergraduate','postgraduate')
        if s['funding_scope']=='metstudios_design_2026' and url==s['course_url']:need('6,000','2,000','06 August 2026','per year')
