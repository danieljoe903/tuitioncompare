"""Factual projections for official course/options/policy and selected-course portal."""
import hashlib,json,re
from app.scraping.uk.bcu.january4 import Tree

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def text(value):return re.sub(r'\s+',' ',value).strip()
def parse(kind,raw):
    if kind=='mode':
        v=json.loads(raw.decode('utf-8-sig'))
        if set(v)!={'start-date','study-mode','course-mode','ucas-code','course-length','apply-link','open-day-link','apply-links'}:raise ValueError('Mode JSON schema changed.')
        return v
    html=raw.decode('utf-8-sig');root=Tree(html).root
    if kind=='portal':
        tables=[t for t in root.all('table') if t.attrs.get('title')=='Selected Programme Details']
        if len(tables)!=1:raise ValueError('Exact selected programme table unavailable.')
        fields={}
        for inp in tables[0].all('input'):
            key=inp.attrs.get('name')
            if key in fields:raise ValueError('Duplicate programme-selection field.')
            fields[key]=inp.attrs.get('value')
        keys={'title':'IPP_TITL.IPP.SRS.1','code':'IPP_CODE.IPP.SRS.1','sequence':'IPO_SEQN.IPO.SRS.1-1','start_date':'IPO_BEGD.IPO.SRS.1-1','study_mode':'MOA_SNAM.MOA.SRS.1-1','academic_year':'IPO_AYRC.IPO.SRS.1-1'}
        if any(not fields.get(k) for k in keys.values()):raise ValueError('Selected programme binding incomplete.')
        return {k:fields[v] for k,v in keys.items()}
    mains=root.all('main')
    if len(mains)!=1:raise ValueError('Expected one official main content section.')
    main=mains[0]
    if kind=='policy':return dict(main_text_sha256=hashlib.sha256(text(main.text()).encode()).hexdigest())
    if kind!='course':raise ValueError('Unknown official-source kind.')
    headings=main.all('h1');match=re.search(r'window\.conditionalBlockFields\s*=\s*',html)
    if len(headings)!=1 or not match:raise ValueError('Course identity or factual metadata missing.')
    fields=json.JSONDecoder().raw_decode(html[match.end():])[0]
    ids=[x.attrs['value'] for x in main.all('input') if x.attrs.get('name')=='course_mode']
    if not ids or len(ids)!=len(set(ids)):raise ValueError('Missing/duplicate course option IDs.')
    return dict(heading=text(headings[0].text()),mode_ids=ids,international_fee=fields.get('tuitionFeeInternational'),course_content_sha256=digest(fields.get('courseContent')),entry_requirements_sha256=digest(fields.get('entryRequirements')),why_study_sha256=digest(fields.get('whyStudyThisCourse')))
