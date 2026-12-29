"""Second-pass exact fee proposals; original 47-course manifest remains immutable."""
import json,copy
from decimal import Decimal,InvalidOperation
from functools import lru_cache
from pathlib import Path
from bs4 import BeautifulSoup
from django.conf import settings
from app.scraping.uk.bath_spa.evidence import digest,validate_sources,normal,facts
OWNER='bath_spa_corrected_fees_v1'
@lru_cache(maxsize=1)
def plan():return json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bath_spa/corrected_import_plan.json').read_text(encoding='utf-8'))
def manifest():return {s['course_id']:s for s in plan()['proposals']}
def validate(spec,course_html,app_html):
    from app.management.commands.verify_bath_spa_corrected_fees import SPECS
    from app.scraping.uk.bath_spa.evidence import validate_sources
    soup=BeautifulSoup(course_html,'html.parser');expected=copy.deepcopy(spec)
    if spec['study_mode']=='part_time':
        if facts(course_html).get('course length')!=spec['published_duration']:raise ValueError('Part-time duration changed.')
        course_html=str(soup).replace('International part time','International full time')
        app_html=app_html.replace('13 September 2027 (Part time)','13 September 2027')
        expected['study_mode']='full_time';expected['start_option']='13 September 2027'
    return validate_sources(expected,course_html,app_html)
def fee_error(tuition,source):
    c=tuition.course;s=manifest().get(c.course_id)
    if s is None:return 'No second-pass proposal for this route.'
    r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    try:valid=Decimal(str(tuition.tuition_fee)).is_finite() and Decimal(str(tuition.tuition_fee))==Decimal(s['amount']) and Decimal(str(tuition.scholarship))==0
    except (InvalidOperation,ValueError,TypeError):valid=False
    if not(valid and c.is_active and c.title==s['expected_title'] and c.level==s['expected_level'] and c.work_placement is False and all(getattr(c,k,None)==v for k,v in s['course_changes'].items()) and tuition.residency=='INTL' and tuition.currency=='GBP' and tuition.scholarship_source_id is None and source and source.source_url==s['course_url'] and source.academic_year==s['academic_year'] and source.fee_basis=='annual_tuition' and r.get('importer')==OWNER and r.get('verified') is True and r.get('proposal_sha256')==digest(s) and r.get('fee_amount')==s['amount'] and r.get('study_mode')==s['study_mode']):
        return 'Bath Spa second-pass course, intake, fee or provenance differs from reviewed evidence.'
    return None
