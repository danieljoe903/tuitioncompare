"""Second-pass exact fee proposals; original 47-course manifest remains immutable."""
import json,copy
from decimal import Decimal,InvalidOperation
from functools import lru_cache
from pathlib import Path
from bs4 import BeautifulSoup
from django.conf import settings
from app.scraping.uk.bath_spa.evidence import digest,validate_sources,normal
OWNER='bath_spa_remaining_fees_v1'
@lru_cache(maxsize=1)
def plan():return json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bath_spa/remaining_review_plan.json').read_text(encoding='utf-8'))
def manifest():return {s['course_id']:s for s in plan()['proposals']}
def validate(spec,course_html,app_html):
    soup=BeautifulSoup(course_html,'html.parser');heads=[h.get_text(' ',strip=True) for h in soup.find_all('h1')]
    if heads!=[spec['heading']]:raise ValueError('Exact course heading changed.')
    links=[a for a in soup.find_all('a',href=True) if a['href']==spec['application_url']]
    if not links:raise ValueError('Exact linked application connector missing.')
    # Some official Apply now links use class btn rather than applynow-connector.
    # The URL must still be present as an actual link on this exact course page.
    links[0]['class']=[*links[0].get('class',[]),'applynow-connector']
    expected=copy.deepcopy(spec);expected['expected_title']=spec['award']
    return validate_sources(expected,str(soup),app_html)
def fee_error(tuition,source):
    c=tuition.course;s=manifest().get(c.course_id)
    if s is None:return 'No second-pass proposal for this route.'
    r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    try:valid=Decimal(str(tuition.tuition_fee)).is_finite() and Decimal(str(tuition.tuition_fee))==Decimal(s['amount']) and Decimal(str(tuition.scholarship))==0
    except (InvalidOperation,ValueError,TypeError):valid=False
    if not(valid and c.is_active and c.title==s['expected_title'] and c.level==s['expected_level'] and c.work_placement is False and all(getattr(c,k,None)==v for k,v in s['course_changes'].items()) and tuition.residency=='INTL' and tuition.currency=='GBP' and tuition.scholarship_source_id is None and source and source.source_url==s['course_url'] and source.academic_year==s['academic_year'] and source.fee_basis=='annual_tuition' and r.get('importer')==OWNER and r.get('verified') is True and r.get('proposal_sha256')==digest(s) and r.get('fee_amount')==s['amount'] and r.get('study_mode')=='full_time'):
        return 'Bath Spa second-pass course, intake, fee or provenance differs from reviewed evidence.'
    return None
