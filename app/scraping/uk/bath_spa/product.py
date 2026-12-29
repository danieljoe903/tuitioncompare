"""Second-pass exact fee proposals; original 47-course manifest remains immutable."""
import json,copy
from decimal import Decimal,InvalidOperation
from functools import lru_cache
from pathlib import Path
from bs4 import BeautifulSoup
from django.conf import settings
from app.scraping.uk.bath_spa.evidence import digest,validate_sources,normal,facts
OWNER='bath_spa_product_v1'
@lru_cache(maxsize=1)
def plan():return json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bath_spa/product_plan.json').read_text(encoding='utf-8'))
def manifest():return {s['course_id']:s for s in plan()['proposals']}
def fee_error(tuition,source):
    c=tuition.course;s=manifest().get(c.course_id)
    if s is None:return 'No second-pass proposal for this route.'
    r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    try:valid=Decimal(str(tuition.tuition_fee)).is_finite() and Decimal(str(tuition.tuition_fee))==Decimal(s['amount']) and Decimal(str(tuition.scholarship))==0
    except (InvalidOperation,ValueError,TypeError):valid=False
    if not(valid and c.is_active and c.title==s['expected_title'] and c.level==s['expected_level'] and c.work_placement is False and all(getattr(c,k,None)==v for k,v in s['course_changes'].items()) and tuition.residency=='INTL' and tuition.currency=='GBP' and tuition.scholarship_source_id is None and source and source.source_url==s['course_url'] and source.academic_year==s['academic_year'] and source.fee_basis=='annual_tuition' and r.get('importer')==OWNER and r.get('verified') is True and r.get('proposal_sha256')==digest(s) and r.get('fee_amount')==s['amount'] and r.get('study_mode')==s['study_mode']):
        return 'Bath Spa second-pass course, intake, fee or provenance differs from reviewed evidence.'
    return None

def validate(spec,course_html,application_html):
    """Cross-check university annual table against the selected UCAS option."""
    import re
    from app.scraping.uk.bath_spa.evidence import facts,normal
    f=facts(course_html)
    if any(f.get(k)!=spec[v] for k,v in [('award','award'),('course length','published_duration'),('campus or location','location')]):raise ValueError('Product Design award, duration or campus changed.')
    soup=BeautifulSoup(course_html,'html.parser');amounts=[]
    if 'TT18' not in soup.get_text(' ',strip=True):raise ValueError('University standard route code TT18 missing.')
    for table in soup.find_all('table'):
        if 'Annual tuition fee' not in [a.get_text(' ',strip=True) for a in table.find_all('th')]:continue
        year=None
        for ancestor in table.parents:
            labels=[a.get_text(' ',strip=True) for a in ancestor.find_all('button',recursive=False)]
            if any(re.search(r'20\d\d\s+entry',a) for a in labels):year=labels;break
        if year!=['2027 entry']:continue
        for row in table.find_all('tr'):
            cells=[a.get_text(' ',strip=True) for a in row.find_all(['th','td'],recursive=False)]
            if len(cells)==2 and cells[0]=='International full time':amounts+=re.findall(r'£\s*([\d,]+(?:\.\d+)?)',cells[1])
    if len(amounts)!=1 or Decimal(amounts[0].replace(',',''))!=Decimal(spec['amount']):raise ValueError('University 2027 annual international fee changed or ambiguous.')
    app=BeautifulSoup(application_html,'html.parser');h=app.find('h1')
    if not h or h.get_text(' ',strip=True)!='Product Design':raise ValueError('UCAS course heading changed.')
    header=h.parent.get_text(' ',strip=True)
    for token in ['Bath Spa University','Bachelor of Arts (with Honours)','3 Years','Full-Time','14 September 2027','Main Site']:
        if token not in header:raise ValueError('Selected UCAS option changed: '+token)
    text=app.get_text(' ',strip=True)
    if not re.search(r'Course code:\s*TT18\b',text) or not re.search(r'Institution code:\s*B20\b',text):raise ValueError('Selected UCAS route/institution changed.')
    amounts=[]
    for table in app.find_all('table'):
        if not all(x in table.get_text(' ',strip=True) for x in ['Location','Fee','Year']):continue
        for row in table.find_all('tr'):
            cells=[a.get_text(' ',strip=True) for a in row.find_all(['th','td'],recursive=False)]
            if len(cells)>=2 and cells[0]=='EU & International':amounts+=re.findall(r'£\s*([\d,]+(?:\.\d+)?)',cells[1])
    if len(amounts)!=1 or Decimal(amounts[0].replace(',',''))!=Decimal(spec['amount']):raise ValueError('UCAS selected option annual fee disagrees with university.')
    if '2027-2028' not in text or 'Per year tuition fees' not in text:raise ValueError('UCAS year or annual fee basis missing.')
    return True
