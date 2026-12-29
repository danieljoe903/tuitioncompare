"""Exact course, full-time application option and fee-table source checks."""
import hashlib,json,re
from bs4 import BeautifulSoup
OWNER='bath_spa_bulk_fees_v1'
CLOSED_2027={'C_UK009_29','C_UK009_30','C_UK009_86'}
def normal(s):return ' '.join(re.sub(r'[^a-z0-9]+',' ',str(s).casefold().replace('&',' and ')).split())
def digest(spec):return hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def facts(source):
    soup=BeautifulSoup(source,'html.parser');result={}
    for dl in soup.find_all('dl'):
        for dt in dl.find_all('dt'):
            dd=dt.find_next_sibling('dd')
            if dd:result[normal(dt.get_text(' ',strip=True))]=dd.get_text(' ',strip=True)
    return result

def validate_notice(source):
    text=' '.join(BeautifulSoup(source,'html.parser').stripped_strings)
    needed=['closed to new applications for September 2027 entry','BA (Hons) Dance','Integrated Foundation Year for Art and Design courses','Integrated Foundation Year for Computer Science']
    if not all(normal(x) in normal(text) for x in needed):raise ValueError('September 2027 closure notice changed; review before importing.')

def validate_sources(spec,course_html,application_html):
    if spec['course_id'] in CLOSED_2027:raise ValueError('September 2027 application closure overrides a published fee.')
    if spec['academic_year']!='2027/28' or spec['fee_basis']!='annual_tuition' or spec['study_mode']!='full_time':raise ValueError('Unsupported comparison scope.')
    f=facts(course_html)
    if normal(f.get('award'))!=normal(spec['expected_title']) or f.get('award')!=spec['award']:raise ValueError('Exact course award changed.')
    for label,key in [('course length','published_duration'),('campus or location','location')]:
        if f.get(label)!=spec[key]:raise ValueError('Published '+label+' changed.')
    soup=BeautifulSoup(course_html,'html.parser')
    connectors=[a.get('href') for a in soup.select('a.applynow-connector[href]')]
    if spec['application_url'] not in connectors:raise ValueError('Course no longer links this exact application connector.')
    app=BeautifulSoup(application_html,'html.parser');labels=[a.get_text(' ',strip=True) for a in app.select('#courseDates a')]
    if labels.count(spec['start_option'])!=1 or not re.fullmatch(r'\d{1,2} September 2027',spec['start_option']):raise ValueError('Exact full-time non-placement September 2027 option missing/ambiguous.')
    amounts=[]
    for table in soup.find_all('table'):
        if 'Annual tuition fee' not in [x.get_text(' ',strip=True) for x in table.find_all('th')]:continue
        year=None
        for ancestor in table.parents:
            headings=ancestor.find_all(['button','h3','h4'],recursive=False)
            years={m.group(1) for x in headings if (m:=re.search(r'\b(202[5678])\s+entry\b',x.get_text(' ',strip=True),re.I))}
            if len(years)==1:year=years.pop();break
        if year!='2027':continue
        for tr in table.find_all('tr'):
            cells=[x.get_text(' ',strip=True) for x in tr.find_all(['td','th'],recursive=False)]
            if len(cells)==2 and normal(cells[0])=='international full time':amounts+=re.findall(r'£\s*([\d,]+(?:\.\d{1,2})?)',cells[1])
    from decimal import Decimal
    if len(amounts)!=1 or Decimal(amounts[0].replace(',',''))!=Decimal(spec['amount']):raise ValueError('2027 annual international full-time fee changed or is ambiguous.')
    return True
