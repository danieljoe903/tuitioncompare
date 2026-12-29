"""Bangor January 2027: fees and applicant-confirmed award only."""
from decimal import Decimal, InvalidOperation
from types import SimpleNamespace
from app.scholarship_calculation import calculate_scholarships
UG_IDS={'C_UK008_26','C_UK008_27'}
MBA_IDS={'C_UK008_38','C_UK008_39'}
PG_EXTRA_IDS={'C_UK008_41', 'C_UK008_24', 'C_UK008_50', 'C_UK008_37', 'C_UK008_40', 'C_UK008_48', 'C_UK008_23', 'C_UK008_46', 'C_UK008_13', 'C_UK008_62', 'C_UK008_25', 'C_UK008_36', 'C_UK008_49', 'C_UK008_66', 'C_UK008_18', 'C_UK008_67', 'C_UK008_45'}

IDS=UG_IDS|MBA_IDS|PG_EXTRA_IDS
OWNER='bangor_jan27_v1'
AWARD_SOURCE='https://www.bangor.ac.uk/international/future/international-scholarship'
PAYMENT_SOURCE='https://www.bangor.ac.uk/international/future/payment'
QUESTIONS=[{'key':'bangor_award_confirmed','type':'boolean','label':'Has Bangor confirmed your International Scholarship for this exact course and intake?'},{'key':'bangor_award_amount','type':'money','currency':'GBP','label':'What annual scholarship amount is stated in your Bangor award letter?'},{'key':'bangor_self_or_part_funded','type':'boolean','label':'Are you self-funded or partially funded?'},{'key':'bangor_overseas_fee_status','type':'boolean','label':'Has Bangor confirmed your international fee status?'}]
def fee_error(tuition,source):
 # Bangor Social Work INTL restriction v1
 # Bangor remaining bulk fee guard v1
 # Bangor course-specific Broadband flyer v1
 if tuition.course.course_id == 'C_UK008_41':
     from app.scraping.uk.bangor.next_batch import flyer_fee_error
     return flyer_fee_error(tuition, source)
 if tuition.course.course_id in {'C_UK008_23','C_UK008_40'}:
     c=tuition.course
     r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
     expected='22500.00' if c.course_id=='C_UK008_23' else '19000.00'
     expected_title='MSc Electronic Engineering' if c.course_id=='C_UK008_23' else 'MSc Public Health and Health Promotion'
     expected_url='https://www.bangor.ac.uk/courses/postgraduate-taught/'+('electronic-engineering-msc' if c.course_id=='C_UK008_23' else 'public-health-and-health-promotion-msc')
     if not (r.get('remaining_bulk_review') is True and r.get('importer')==OWNER and r.get('verified') is True and source.academic_year=='2026/27' and source.fee_basis=='annual_tuition' and tuition.currency=='GBP' and tuition.residency=='INTL' and Decimal(str(tuition.tuition_fee))==Decimal(expected) and r.get('fee_amount')==expected and c.title==expected_title and c.level in ('PG','PGT') and c.start_month=='January' and c.start_year==2027 and c.duration=='1 Year' and c.course_url==expected_url and r.get('course_url')==expected_url and c.location==r.get('location')):
         return 'Bangor bulk-reviewed route, intake or fee requires verification.'
     return None
 if tuition.course.course_id=='C_UK008_69' and tuition.residency=='INTL':
  raw=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
  restriction=raw.get('bangor_social_work_international_restriction_v1')
  if isinstance(restriction,dict) and restriction.get('restricted') is True and restriction.get('fee_status')=='INTL' and restriction.get('source_url')=='https://www.bangor.ac.uk/courses/postgraduate-taught/social-work-ma':
   return 'Bangor states that MA Social Work does not accept applications from international students. No international tuition comparison, scholarship deduction or deposit estimate is available for this course.'
 c=tuition.course;r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
 if c.course_id not in IDS or r.get('importer')!=OWNER or r.get('verified') is not True:return 'Bangor international fee for this course and intake awaits review.'
 if (c.start_month!='January' or c.start_year!=2027 or c.duration!=('3 Years' if c.course_id in UG_IDS else ('1 to 3 Years' if c.course_id == 'C_UK008_45' else '1 Year')) or c.course_url!=r.get('course_url') or c.location!=r.get('location') or tuition.currency!='GBP' or tuition.residency!='INTL' or Decimal(str(tuition.tuition_fee))!=Decimal('19000' if c.course_id in UG_IDS or c.course_id in {'C_UK008_18','C_UK008_46','C_UK008_48','C_UK008_49','C_UK008_50','C_UK008_62'} else '20500') or source.academic_year!='2026/27' or source.fee_basis!='annual_tuition' or r.get('fee_amount')!=('19000.00' if c.course_id in UG_IDS or c.course_id in {'C_UK008_18','C_UK008_46','C_UK008_48','C_UK008_49','C_UK008_50','C_UK008_62'} else '20500.00')):
  return 'Bangor course, intake or fee differs from the reviewed evidence.'
 return None

def fee_metadata(source,raw):
 # Bangor social pair evidence note v1
 # Bangor LLM January 2027 metadata v1
 # Bangor remaining bulk metadata v1
 # Bangor course-specific Broadband flyer v1
 if isinstance(raw, dict) and raw.get('broadband_flyer_review') is True:
     from app.scraping.uk.bangor.next_batch import flyer_metadata
     return flyer_metadata()
 if raw.get('remaining_bulk_review') is True:
     return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note=raw.get('source_discrepancy','')+' Annual subject-band proposal reviewed for January 2027; actual scholarship award requires offer-letter confirmation.',duration_verified=True,published_duration='1 year full-time; other modes/options require separate confirmation')
 if isinstance(raw,dict) and raw.get('law_next_review') is True:
     return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='January 2027 annual Law subject-band fee, not an individual course quotation. Older individual heading retained; exact course is named in the January 2027 intake evidence. Offer-letter award confirmation required.',duration_verified=True,published_duration='1 year full-time (individual LLM course page)')
 if isinstance(raw, dict) and raw.get('social_pair_review') is True:
     return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='January 2027 annual international fee matched to the published Arts/Humanities band, not an individual course quotation. Individual course heading retains an older January year; the January intake list names this course. Scholarship amount requires offer-letter confirmation.',duration_verified=True,published_duration='1 year full-time; 2 years part-time (course text)')
 if raw.get('duration_evidence')=='published_range_with_general_january_note':
  return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='January 2027 MBA subject-band annual fee. Course page gives 1–3 years across full-time and part-time; the general January page says one year. Confirm the exact full-time duration with Bangor.',duration_verified=False,published_duration='1–3 years across study modes; January full-time duration to be confirmed')
 return dict(fee_label='Annual tuition fee',academic_year='2026/27',fee_basis='annual_tuition',comparison_period='annual',fee_note='January 2027 international annual tuition; later years may change.' + (' One-year duration is from the general January intake statement; confirm with Bangor.' if raw.get('duration_evidence')=='general_january_statement' else ''),duration_verified=raw.get('duration_evidence')!='general_january_statement',published_duration=('1 year (general January intake statement)' if raw.get('duration_evidence')=='general_january_statement' else ('3 years' if raw.get('course_kind')=='undergraduate_taught' else '1 year full-time')))

def saved_profile(request,course_id,academic_year):
 s=getattr(request,'session',{}).get('scholarship_eligibility',{});u=s.get('UK008',{}) if isinstance(s,dict) else {};r=u.get(str(course_id),{}) if isinstance(u,dict) else {};a=r.get('answers',{}) if isinstance(r,dict) and r.get('academic_year')==academic_year else {}
 return {k:a.get(k) for k in ['bangor_award_confirmed','bangor_award_amount','bangor_self_or_part_funded','bangor_overseas_fee_status']} if isinstance(a,dict) else {}

def calculate(tuition,awards,profile,*,academic_year,study_year,allow_unverified_legacy=False):
 valid=academic_year=='2026/27' and study_year==1 and tuition.course.course_id in IDS and all(profile.get(k) is True for k in ['bangor_award_confirmed','bangor_self_or_part_funded','bangor_overseas_fee_status'])
 try:
  amount=Decimal(str(profile.get('bangor_award_amount')))
  if not amount.is_finite() or amount<=0 or amount>Decimal(str(tuition.tuition_fee)) or amount!=amount.quantize(Decimal('.01')):valid=False
 except (InvalidOperation,ValueError,TypeError):amount=Decimal('0');valid=False
 prepared=[]
 for award in awards:
  try:rule=award.calculation_rule
  except AttributeError:continue
  r=rule.rules
  if not (rule.verified and rule.source_url==AWARD_SOURCE and isinstance(r,dict) and r.get('importer')==OWNER and r.get('academic_year')=='2026/27' and tuition.course.course_id in r.get('conditions',{}).get('course_id',[])):continue
  if valid:
   r={**r,'kind':'fixed','value':str(amount),'conditions':{'course_id':[tuition.course.course_id],'fee_status':['INTL']}}
   prepared.append(SimpleNamespace(pk=award.pk,name=award.name,deadline=None,calculation_rule=SimpleNamespace(verified=True,source_url=rule.source_url,rules=r)))
 result=calculate_scholarships(tuition,prepared,profile,academic_year=academic_year,study_year=study_year,allow_unverified_legacy=False)
 result.setdefault('notes',[]).append('Bangor decides the award and states the amount in the offer letter. Visit the scholarship page to confirm the exact award. Published minimums are not automatically deducted.')
 result['eligibility_location']='scholarship_page';return result

def deposit(*,tuition,academic_year):
 from app.models import DepositPolicy
 p=DepositPolicy.objects.filter(university_id='UK008',academic_year=academic_year,currency='GBP',verified=True).first()
 ok=bool(p and isinstance(p.rules,dict) and p.rules.get('importer')==OWNER and tuition.course.course_id in p.rules.get('course_ids',[]))
 return dict(available=False,amount=None,currency='GBP',academic_year=academic_year,source_url=PAYMENT_SOURCE if ok else None,policy_checked_at=p.checked_at.isoformat() if ok and p.checked_at else None,rule='offer_letter' if ok else None,is_estimate=False,included_in_tuition=True,label='Confirm deposit in your Bangor offer',note='Deposit amount and deadline are specified in the offer letter. The deposit is credited against first-year tuition; government sponsorship or other funding may affect the requirement.',missing_facts=[])
