"""Read-only comparison of three stored Bangor research records and reviewed routes."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from app.models import Course, Tuition

ROUTES={
 'C_BAN008_RES_07':{
  'expected_title':'MRes Biological Sciences',
  'reviewed_award':'MScRes',
  'reviewed_title':'MScRes Biological Sciences',
  'source_url':'https://www.bangor.ac.uk/courses/postgraduate-research/biological-sciences-mscres',
  'published_duration':'1–2 years across full-time and part-time; course text specifies one year full-time',
  'proposal_kind':'explicit_award_correction_proposal',
  'note':'Change from MRes to MScRes is an explicit award correction proposal, not a verified same-award mapping. Supervisor/project discussion and exact start are required.',
 },
 'C_BAN008_RES_06':{
  'expected_title':'MPhil (Research) Business',
  'reviewed_award':'MPhil',
  'reviewed_title':None,
  'source_url':'https://www.bangor.ac.uk/study/postgraduate-research/business-management-and-marketing',
  'published_duration':'Usually 2 years full-time or 3 years part-time',
  'proposal_kind':'subject_area_support_exact_programme_pending',
  'note':'Business subject page supports MPhil study; exact programme title, route URL, agreed start and mode still require confirmation. No title replacement proposed.',
 },
 'C_UK008_63':{
  'expected_title':'PhD Agriculture',
  'reviewed_award':'PhD',
  'reviewed_title':'PhD Agriculture',
  'source_url':'https://www.bangor.ac.uk/courses/postgraduate-research/agriculture-phd',
  'published_duration':'Course details: 2–5 years; programme-length text: 3 years full-time or 5 years part-time',
  'proposal_kind':'exact_award_route_lead',
  'note':'Exact PhD route identified. Preserve the published duration range and mode-specific wording; do not select a mode or new start automatically.',
 },
}

def normal(value):
 return ' '.join(str(value).casefold().split())

class Command(BaseCommand):
 help='Preview Biological Sciences award correction plus Business MPhil and Agriculture PhD; no database updates.'
 def handle(self,*args,**options):
  result={
   'university_id':'UK008','generated_at':now().isoformat(),
   'database_changes':False,'mappings_approved':False,
   'source_review_date':'2026-10-28','source_revalidated_at_runtime':False,
   'evidence_note':'References carry forward the earlier official-page review. This command checks live database records but does not fetch source pages. Current route evidence must be captured and revalidated before an import.',
   'selected_intake':None,'selected_academic_year':None,
   'tuition_fee_proposal':None,'scholarship_amount':None,'scholarship_deduction':None,'net_tuition':None,'deposit_amount':None,
   'items':[],
  }
  for cid,spec in ROUTES.items():
   item={'course_id':cid,'reviewed_route':spec,'record_issues':[],
    'proposed_course_changes':{},'proposal_accepted':False,
    'intake_status':'pending_exact_start_confirmation',
    'fee_status':'pending_exact_route_mode_and_fee_year',
    'scholarship_status':'pending_cohort_and_applicant_confirmation',
    'deposit_status':'pending_research_cohort_policy_and_offer',
    'selected_intake':None,'selected_academic_year':None,'verified_tuition_amount':None,
    'scholarship_deduction':None,'net_tuition':None,'deposit_amount':None,
   }
   records=list(Course.objects.filter(university_id='UK008',course_id=cid))
   if len(records)!=1:item['record_issues'].append('Expected exactly one UK008 course; found '+str(len(records))+'.')
   else:
    c=records[0]
    item['stored_course']={k:getattr(c,k) for k in ('title','level','is_active','start_month','start_year','duration','location','course_url','ucas_cao_code','intake_months')}
    if not c.is_active:item['record_issues'].append('Stored course is inactive.')
    if normal(c.title)!=normal(spec['expected_title']):item['record_issues'].append('Stored title differs from the expected reviewed record; inspect before using any proposal.')
    if cid=='C_BAN008_RES_07':
     if not item['record_issues']:
      item['proposed_course_changes']={'title':{'before':c.title,'proposed':spec['reviewed_title']},'course_url':{'before':c.course_url,'proposed':spec['source_url']}}
     item['award_correction']={'before_award':'MRes','proposed_award':'MScRes','requires_explicit_acceptance':True,'reason':'Official individual page identifies MScRes Biological Sciences, not MRes.'}
    item['level_field_note']='Stored level is shown unchanged. A programme grouping code such as MRES does not by itself establish the exact award. No new level choice or schema change is proposed.'
    tuitions=list(Tuition.objects.filter(course=c,residency='INTL'))
    item['stored_international_tuitions']=[{'tuition_fee':str(t.tuition_fee),'scholarship':str(t.scholarship),'tuition_deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None,'currency':t.currency,'scholarship_source_id':t.scholarship_source_id} for t in tuitions]
    if len(tuitions)!=1:item['record_issues'].append('Expected one international tuition row; found '+str(len(tuitions))+'.')
    item['stored_amounts_note']='Existing amounts are inspection values only; this preview does not verify, apply, clear or deduct them.'
   item['status']='record_review_required' if item['record_issues'] else spec['proposal_kind']
   result['items'].append(item)
   self.stdout.write(cid+': '+item['status'])
   if item.get('stored_course'):
    c=item['stored_course'];self.stdout.write(f"  Stored: {c['title']}; level {c['level']}; {c['start_month']} {c['start_year']}; {c['duration']}")
   for field,change in item['proposed_course_changes'].items():self.stdout.write('  PROPOSED '+field+': '+str(change['before'])+' -> '+str(change['proposed']))
   self.stdout.write('  Duration evidence: '+spec['published_duration'])
   self.stdout.write('  '+spec['note'])
   for issue in item['record_issues']:self.stdout.write('  REVIEW: '+issue)
  folder=Path(settings.BASE_DIR)/'logs'/'bangor'/('biology-business-agriculture-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  target=folder/'preview.json';target.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
  proposals=sum(bool(i['proposed_course_changes']) for i in result['items'])
  self.stdout.write(f'Records reviewed: 3; explicit award correction proposals: {proposals}.')
  self.stdout.write('Intake, fee year, tuition, scholarship deduction and deposit remain pending; no amount assigned.')
  self.stdout.write('Report only. No database records or frontend files changed. Report: '+str(target))
