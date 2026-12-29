import json,re
from functools import lru_cache
from pathlib import Path
from bs4 import BeautifulSoup
from django.conf import settings
from app.scraping.uk.bath_spa.evidence import facts,validate_sources
OWNER='bath_spa_routes_v1'
@lru_cache(maxsize=1)
def plan():return json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bath_spa/routes_plan.json').read_text(encoding='utf-8'))
def manifest():return {s['course_id']:s for s in plan()['proposals']}
def validate(spec,course_html,application_html):
    if spec['course_id']=='C_UK009_60':
        text=' '.join(BeautifulSoup(application_html,'html.parser').stripped_strings)
        for value in ['Bath Spa University Primary (X100)','5 to 11','1 year - full time','September 2027','QTS with PGCE','Visas cannot be sponsored','right to study in the UK','£18,170','2027 to 2028','Sion Hill']:
            if value not in text:raise ValueError('X100 source changed: '+value)
        s=BeautifulSoup(course_html,'html.parser')
        if facts(course_html).get('award')!='PGCE Primary':raise ValueError('University PGCE award changed.')
        values=[]
        for table in s.find_all('table'):
            if 'Annual tuition fee' not in [h.get_text(' ',strip=True) for h in table.find_all('th')]:continue
            year=None
            for parent in table.parents:
                labels=[b.get_text(' ',strip=True) for b in parent.find_all('button',recursive=False)]
                if any(re.search(r'20\d\d\s+entry',x) for x in labels):year=labels;break
            if year!=['2027 entry']:continue
            for tr in table.find_all('tr'):
                cells=[c.get_text(' ',strip=True) for c in tr.find_all(['td','th'],recursive=False)]
                if len(cells)==2 and cells[0]=='International full time':values+=re.findall(r'£\s*([\d,]+)',cells[1])
        if values!=['18,170']:raise ValueError('University and government PGCE fee evidence disagree or are ambiguous.')
        return True
    soup=BeautifulSoup(course_html,'html.parser');text=' '.join(soup.stripped_strings)
    if 'This course will run from September 2027 and will replace MA Education Leadership and Management' not in text:raise ValueError('Explicit online replacement evidence changed.')
    return validate_sources(spec,course_html,application_html)
def fee_error(tuition,source):
    # Reuse the exact field/provenance guard with this separate immutable plan/owner.
    from app.scraping.uk.bath_spa.evidence import digest
    from decimal import Decimal,InvalidOperation
    c=tuition.course;s=manifest().get(c.pk);r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    try:valid=Decimal(str(tuition.tuition_fee))==Decimal(s['amount']) and Decimal(str(tuition.scholarship))==0
    except (InvalidOperation,ValueError,TypeError):valid=False
    if not(valid and c.is_active and c.work_placement is False and c.level==s['expected_level'] and (c.pk!='C_UK009_60' or c.ucas_cao_code=='X100') and all(getattr(c,k,None)==v for k,v in s['course_changes'].items()) and tuition.residency=='INTL' and tuition.currency=='GBP' and tuition.scholarship_source_id is None and source and source.academic_year=='2027/28' and source.fee_basis=='annual_tuition' and source.source_url==s['course_url'] and r.get('importer')==OWNER and r.get('verified') is True and r.get('proposal_sha256')==digest(s) and r.get('fee_amount')==s['amount']):return 'Route, fee, intake or provenance differs from verified evidence.'
    return None

def metadata(source,raw,spec):
    pgce=spec['course_id']=='C_UK009_60'
    return {'comparison_scope':{'academic_year':'2027/28','study_mode':'full_time','intake_year':2027,'intake_month':'September','intake_date_precision':'month' if pgce else 'day','duration_min_months':12,'duration_max_months':12},'academic_year':'2027/28','fee_basis':'annual_tuition','comparison_period':'annual','fee_label':'Annual tuition fee','study_mode':'full_time','delivery_mode':'campus' if pgce else 'distance_learning','duration_verified':True,'duration_min_months':12,'duration_max_months':12,'published_duration':spec['published_duration'],'intake_year':2027,'intake_month':'September','intake_date':None if pgce else '2027-09-13','intake_date_precision':'month' if pgce else 'day','programme_total':None,'programme_total_verified':False,'visa_sponsorship_available':False if pgce else None,'existing_right_to_study_required':pgce,'admission_restriction':('This route cannot sponsor visas. Applicants need an existing right to study in the UK. Non-UK applicants are not universally excluded.' if pgce else 'Online replacement route; campus visa/CAS applicability is not inferred.'),'fee_note':'Exact published route fee; no scholarship deduction, numeric deposit or future-year recurrence inferred.'}
def calculate(tuition,awards,profile,*,academic_year,study_year,allow_unverified_legacy=False):
    from app.scholarship_calculation import calculate_scholarships
    return calculate_scholarships(tuition,[],{},academic_year=academic_year,study_year=study_year,allow_unverified_legacy=False)
def deposit(*,tuition,academic_year):
    return dict(available=False,amount=None,currency='GBP',academic_year=academic_year,source_url=None,rule=None,is_estimate=False,included_in_tuition=True,note='No numeric deposit or CAS requirement is verified for this restricted/online route. Confirm exact applicability with Bath Spa.',missing_facts=['Exact applicable deposit terms, if any.'])
