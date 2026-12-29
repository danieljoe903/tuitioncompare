"""Read-only review of three Bangor research courses against published evidence."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from app.models import Course, Tuition

FEE_URL='https://www.bangor.ac.uk/international/fees'
ROUTES={
 'C_BAN008_RES_05':{'expected_title':'MRes Sport and Exercise Science','qualification':'MRes','source_url':'https://www.bangor.ac.uk/courses/postgraduate-research/sport-and-exercise-sciences-mres','published_duration':'1–3 years; full-time','band':'Sport, Health & Exercise Science','annual_fee':'21000.00','notes':'Confirm exact mode, start date, and whether the listed research band covers this MRes.'},
 'C_UK008_64':{'expected_title':'PhD Ocean Sciences','qualification':'PhD','source_url':'https://www.bangor.ac.uk/courses/postgraduate-research/ocean-sciences-phd','published_duration':'2–3 years; full-time','band':'Ocean Sciences','annual_fee':'24500.00','notes':'Published subject band includes a £2,000 bench fee; confirm route, mode and start.'},
 'C_UK008_65':{'expected_title':'PhD Law','qualification':'PhD','source_url':'https://www.bangor.ac.uk/courses/postgraduate-research/law-phd','published_duration':'Variable; usually 3 years full-time','band':'Law','annual_fee':'18500.00','notes':'Course page describes variable start and duration; confirm exact route and mode.'},
}

def norm(s):return ' '.join(str(s).casefold().split())

class Command(BaseCommand):
 help='Preview three Bangor research routes and subject-band candidates; no database changes.'
 def handle(self,*args,**kwargs):
  output={'university_id':'UK008','database_changes':False,'mappings_approved':False,'reviewed_on':'2026-10-27','source_revalidated_at_runtime':False,'fee_source':FEE_URL,'fee_basis':'annual_tuition','fee_note':'2027 research rates apply to starts 1 Sep 2027–31 Aug 2028; full-time on-campus subject band. No course-specific fee is approved. Research subject band applicability to MRes requires confirmation.','scholarship_note':'Vice-Chancellor 2026/27 application deadline 7 July 2026 has passed; no 2027/28 cycle or applicant award inferred.','scholarship_source':'https://www.bangor.ac.uk/international/future/vice-chancellor-research-scholarship','deposit_note':'Offer-letter specific; research route and 2027/28 policy applicability must be confirmed.','items':[]}
  for cid,spec in ROUTES.items():
   row={'course_id':cid,'evidence':spec,'fee_candidate':{'amount':spec['annual_fee'],'currency':'GBP','academic_year':'2027/28','basis':'annual_tuition','status':'subject_band_candidate'},'blockers':[]}
   courses=list(Course.objects.filter(university_id='UK008',course_id=cid))
   if len(courses)!=1:row['blockers'].append(f'Expected one Bangor course; found {len(courses)}.')
   else:
    c=courses[0]
    row['before']={k:getattr(c,k) for k in ('title','level','is_active','start_month','start_year','duration','location','course_url','ucas_cao_code')}
    if not c.is_active:row['blockers'].append('Stored record inactive.')
    if norm(c.title)!=norm(spec['expected_title']):row['blockers'].append('Stored title differs from reviewed title; verify award and identity.')
    rows=list(Tuition.objects.filter(course=c,residency='INTL'))
    row['international_tuitions']=[{'tuition_fee':str(t.tuition_fee),'currency':t.currency,'scholarship':str(t.scholarship),'tuition_deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None} for t in rows]
    if len(rows)!=1:row['blockers'].append(f'Expected one international tuition record; found {len(rows)}.')
    row['additional_checks']=['Confirm the actual 2027/28 start date and study mode.','Verify exact course and fee-band applicability with current evidence.','Confirm scholarship and deposit applicability for the exact cohort.']
   row['status']='identity_or_record_review' if row['blockers'] else 'fee_and_intake_review_required'
   output['items'].append(row)
   self.stdout.write(f"{cid}: {row['status']}; {spec['qualification']}; candidate GBP {spec['annual_fee']} per year; 2027/28; {spec['band']}")
   if row.get('before'):self.stdout.write(f"  Stored: {row['before']['title']}; {row['before']['start_month']} {row['before']['start_year']}; {row['before']['duration']}")
   self.stdout.write('  '+spec['notes'])
   for reason in row['blockers']:self.stdout.write('  BLOCKED: '+reason)
  folder=Path(settings.BASE_DIR)/'logs'/'bangor'/('research-three-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  target=folder/'preview.json';target.write_text(json.dumps(output,indent=2,ensure_ascii=False),encoding='utf-8')
  self.stdout.write('2027 research fee candidates: full-time on-campus only; exact eligibility remains unconfirmed.')
  self.stdout.write('2026/27 research scholarship application cycle ended; a later cycle remains unconfirmed. Deposit is offer-specific.')
  self.stdout.write('Evidence references were reviewed previously; this command does not fetch or revalidate them.')
  self.stdout.write('Preview only. No database records changed. Report: '+str(target))
