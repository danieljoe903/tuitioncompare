"""Evidence-backed non-September, part-time and distance comparison routes."""
import json,re
from pathlib import Path
from functools import lru_cache
from decimal import Decimal,InvalidOperation
from types import SimpleNamespace
from bs4 import BeautifulSoup
from django.conf import settings
from app.tuition_scope import validate_scope,metadata as scope_metadata,confirmed_net,money
from app.scraping.uk.bath_spa.evidence import facts,normal,digest
OWNER='bath_spa_study_scopes_v1'
LONDON='C_UK009_17';ONLINE='C_UK009_50'
NAME='MBA London February 2027 — confirmed international tuition waiver'
PAYMENT='https://www.bathspa.ac.uk/students/student-finance/how-to-pay/'
FINANCE='https://www.bathspa.ac.uk/students/student-finance/international-finance/'
TRUE_KEYS=['bath_spa_london_offer_confirmed','bath_spa_london_international_confirmed','bath_spa_london_full_time_confirmed','bath_spa_london_february_2027_confirmed','bath_spa_london_tuition_waiver_confirmed']
QUESTIONS=[{'key':k,'type':'boolean','label':label,'answer_effects':{'true':'Continue; all other conditions are still required.','false_or_missing':'No deduction.'}} for k,label in zip(TRUE_KEYS,[
 'Do you hold a confirmed offer for this exact MBA at BSU London (Hackney)?',
 'Has Bath Spa confirmed international fee status for this offer?',
 'Is your confirmed offer for one year of full-time study?',
 'Does your offer confirm the 15 February 2027 intake, priced for 2026/27?',
 'Has Bath Spa confirmed this international scholarship as a tuition-fee waiver for that exact course, intake and comparison year?'])]
QUESTIONS.append({'key':'bath_spa_london_award_amount','type':'money','currency':'GBP','label':'What international tuition waiver has Bath Spa confirmed? This reviewed course/intake publishes GBP 4,000.','answer_effects':{'4000.00':'Deduct only if every confirmation condition is true.','other_or_missing':'No deduction under this reviewed rule.'}})
@lru_cache(maxsize=1)
def plan():return json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bath_spa/study_scope_plan.json').read_text(encoding='utf-8'))
def manifest():return {s['course_id']:s for s in plan()['proposals']}
def validate(spec,course_html,application_html):
    scope=validate_scope(spec['comparison_scope']);soup=BeautifulSoup(course_html,'html.parser');f=facts(course_html)
    if [h.get_text(' ',strip=True) for h in soup.find_all('h1')]!=[spec['heading']]:raise ValueError('Course heading changed.')
    if f.get('award')!=spec['award'] or f.get('course length')!=spec['published_duration'] or f.get('campus or location')!=spec['location']:raise ValueError('Award, delivery location or published duration changed.')
    if not soup.find('a',href=spec['application_url']):raise ValueError('Exact linked application connector missing.')
    labels=[a.get_text(' ',strip=True) for a in BeautifulSoup(application_html,'html.parser').select('#courseDates a')]
    if labels.count(spec['start_option'])!=1:raise ValueError('Exact dated study-mode option missing or ambiguous.')
    if (scope['study_mode']=='part_time')!=('Part time' in spec['start_option']):raise ValueError('Application option study mode differs.')
    from datetime import datetime
    label=spec['start_option'].replace(' (Part time)','')
    if datetime.strptime(label,'%d %B %Y').date().isoformat()!=scope['intake_date']:raise ValueError('Application date differs from comparison scope.')
    tables=[]
    for table in soup.find_all('table'):
        if 'Annual tuition fee' not in [h.get_text(' ',strip=True) for h in table.find_all('th')]:continue
        heading=None;block=None
        for a in table.parents:
            buttons=a.find_all('button',recursive=False)
            if buttons:
                texts=[b.get_text(' ',strip=True) for b in buttons]
                if any(re.search(r'20\d\d\s+entry',x) for x in texts):heading=texts;block=a;break
        if heading and spec['fee_heading'] in heading:tables.append((table,block))
    if len(tables)!=1:raise ValueError('Exact month/year fee table missing or ambiguous.')
    table,block=tables[0];wanted='international '+scope['study_mode'].replace('_',' ');amounts=[]
    for row in table.find_all('tr'):
        cells=[c.get_text(' ',strip=True) for c in row.find_all(['td','th'],recursive=False)]
        if len(cells)==2 and normal(cells[0])==wanted:amounts+=re.findall(r'£\s*([\d,]+(?:\.\d{1,2})?)',cells[1])
    if len(amounts)!=1 or money(amounts[0].replace(',',''))!=money(spec['amount']):raise ValueError('Exact international mode-specific annual amount changed.')
    text=normal(block.get_text(' ',strip=True))
    if spec['course_id']==LONDON:
        required=['Students enrolling in February 2027','2026/27 academic year','scholarship of £4,000','International students','tuition fee waiver','£16,505']
        if not all(normal(x) in text for x in required):raise ValueError('February academic-year or tuition-waiver terms changed.')
    elif 'tuition fees payable in both years of study' not in text:raise ValueError('Part-time annual fee recurrence wording changed.')
    return True

def fee_error(tuition,source):
    c=tuition.course;s=manifest().get(c.course_id)
    if not s:return 'No study-scope proposal.'
    raw=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    try:
        validate_scope(s['comparison_scope']);valid=money(tuition.tuition_fee)==money(s['amount']) and money(tuition.scholarship)==0
    except ValueError:valid=False
    if not(valid and c.is_active and c.work_placement is False and c.title==s['expected_title'] and c.level==s['expected_level'] and all(getattr(c,k,None)==v for k,v in s['course_changes'].items()) and tuition.residency=='INTL' and tuition.currency=='GBP' and tuition.scholarship_source_id is None and source and source.source_url==s['course_url'] and source.academic_year==s['academic_year'] and source.fee_basis==s['fee_basis'] and raw.get('importer')==OWNER and raw.get('verified') is True and raw.get('proposal_sha256')==digest(s) and raw.get('comparison_scope')==s['comparison_scope'] and raw.get('fee_amount')==s['amount'] and raw.get('study_mode')==s['study_mode']):return 'Stored fee, route, intake, duration or comparison scope differs from reviewed evidence.'
    return None

def metadata(source,raw,spec):
    if 'comparison_scope' in spec:s=spec['comparison_scope']
    else:
        from datetime import datetime
        day=datetime.strptime(spec['start_option'],'%d %B %Y').date().isoformat();years=int(spec['course_changes']['duration'].split()[0])
        s={'academic_year':spec['academic_year'],'currency':'GBP','fee_status':'INTL','fee_basis':spec['fee_basis'],'comparison_period':'annual','study_year':1,'study_mode':'full_time','delivery_mode':'distance_learning' if spec['location']=='Distance learning' else 'campus','intake_date':day,'duration_min_months':years*12,'duration_max_months':years*12}
    result=scope_metadata(s,spec['published_duration']);result.update(programme_total=None,programme_total_verified=False);result['fee_note']='Verified annual international '+s['study_mode'].replace('_',' ')+' fee for this exact intake and source academic year. Annual fees are not programme totals; no later-year amount or scholarship recurrence is guaranteed. Net tuition subtracts only a matching confirmed tuition award. Deposits count towards tuition and are not subtracted again.'
    return result

def make_london_rule():
    s=manifest()[LONDON]
    return dict(importer=OWNER,benefit='tuition',kind='confirmed_amount',value='0',currency='GBP',academic_year='2026/27',study_years=[1],conditions={'course_id':[LONDON],'fee_status':['INTL']},award_status='conditional',stacking='exclusive',compatible_ids=[],percentage_basis='original_tuition',fee_basis_confirmed=True,fee_basis='annual_tuition',comparison_scope=s['comparison_scope'],published_amount='4000.00',eligibility_questions=QUESTIONS,questions_location='scholarship_page',recurrence_verified=False,note='Exact February 2027 London MBA publishes an international GBP 4,000 tuition waiver; deduct only with saved exact-offer, mode, intake, fee-status and waiver confirmation. Bath-campus GBP 2,000 and UK/alumni waivers do not stack.')
def make_deposit_policy():
    return {'importer':OWNER,'kind':'individual_confirmation','academic_year':'2026/27','currency':'GBP','course_ids':[LONDON],'comparison_scope':manifest()[LONDON]['comparison_scope'],'amount':None,'included_in_tuition':True,'published_minimum_information_gbp':'3000.00','amount_verified_for_applicant':False,'deadline':None,'note':'Published minimum GBP 3,000 is information, not every applicant’s required deposit. Confirm exact February 2027 London MBA amount, deadline, CAS applicability and waivers with Bath Spa. The deposit is credited towards tuition and is not an additional fee.'}
def saved_profile(request,cid,year):
    root=getattr(request,'session',{}).get('scholarship_eligibility',{});u=root.get('UK009',{}) if isinstance(root,dict) else {};entry=u.get(str(cid),{}) if isinstance(u,dict) else {};a=entry.get('answers',{}) if isinstance(entry,dict) and entry.get('academic_year')==year else {}
    return {k:a.get(k) for k in [*TRUE_KEYS,'bath_spa_london_award_amount']} if isinstance(a,dict) and a else {}
def calculate(tuition,awards,profile,*,academic_year,study_year,allow_unverified_legacy=False):
    from app.scholarship_calculation import calculate_scholarships
    cid=tuition.course.course_id;s=manifest()[cid];prepared=[]
    try:amount=money(profile.get('bath_spa_london_award_amount'))
    except ValueError:amount=None
    if cid==LONDON and academic_year==s['academic_year'] and study_year==1 and amount==Decimal('4000') and all(profile.get(k) is True for k in TRUE_KEYS):
        for award in awards:
            try:rule=award.calculation_rule
            except AttributeError:continue
            if rule.verified and rule.source_url==s['course_url'] and rule.rules==make_london_rule():
                confirmed_net(tuition.tuition_fee,amount,s['comparison_scope'],rule.rules['comparison_scope'])
                prepared.append(SimpleNamespace(pk=award.pk,name=award.name,deadline=None,calculation_rule=SimpleNamespace(verified=True,source_url=rule.source_url,rules={**rule.rules,'kind':'fixed','value':str(amount)})))
    result=calculate_scholarships(tuition,prepared,profile,academic_year=academic_year,study_year=study_year,allow_unverified_legacy=False);result['eligibility_location']='scholarship_page';result.setdefault('notes',[]).append('Only the exact confirmed London waiver is supported here; part-time distance learning does not inherit the full-time campus IRO rule.');return result

def deposit(*,tuition,academic_year):
    from app.models import DepositPolicy
    ok=False;p=None
    if tuition.course.course_id==LONDON and academic_year=='2026/27':
        ps=list(DepositPolicy.objects.filter(university_id='UK009',academic_year=academic_year,currency='GBP',verified=True));p=ps[0] if len(ps)==1 else None;ok=bool(p and p.source_url==PAYMENT and p.rules==make_deposit_policy())
    return dict(available=False,amount=None,currency='GBP',academic_year=academic_year,source_url=PAYMENT if ok else None,policy_checked_at=p.checked_at.isoformat() if ok and p.checked_at else None,rule='individual_confirmation' if ok else None,is_estimate=False,included_in_tuition=True,label='Confirm Bath Spa deposit',note=make_deposit_policy()['note'] if ok else 'Distance learning has no reviewed campus/CAS deposit requirement. No legacy numeric deposit inferred.',missing_facts=['Exact applicant amount, deadline and applicability.'] if ok else [])
