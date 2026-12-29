"""Read-only preview of three exact Bangor award/title leads; intake and fees pending."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from app.models import Course, Tuition

ROUTES={
 'C_UK008_22':dict(expected_title='MSc Marine Biology',award='MSc',url='https://www.bangor.ac.uk/courses/postgraduate-taught/marine-biology-msc',published_duration='1 year full-time',published_starts='September; captured heading refers to September 2026',reviewed_code='C1AF',proposed_code=None,note='Exact MSc award/title found. The old September 2026 heading does not confirm a future recruiting intake.'),
 'C_UK008_23':dict(expected_title='MSc Electronic Engineering',award='MSc',url='https://www.bangor.ac.uk/courses/postgraduate-taught/electronic-engineering-msc',published_duration='1 year full-time; 2 years part-time',published_starts='January and September; captured heading refers to September 2026',reviewed_code=None,proposed_code=None,note='Exact MSc award/title found. Choose no study mode or fixed upcoming intake from the general start-month list alone.'),
 'C_UK008_52':dict(expected_title='BMus (Hons) Music',award='BMus (Hons)',url='https://www.bangor.ac.uk/courses/undergraduate/w302-music-bmus-hons',published_duration='3 years; full-time and part-time options listed on subject page',published_starts='Current exact BMus intake unconfirmed; do not use BA Music September 2027 as evidence for BMus',reviewed_code='W302',proposed_code='W302',note='Exact BMus award found. BA Music W300 is a different award. Exact duration for the chosen mode still requires confirmation.'),
}
def norm(value):return ' '.join(str(value).casefold().split())
class Command(BaseCommand):
 help='Read-only preview of Marine Biology MSc, Electronic Engineering MSc and BMus Music; no fee approval.'
 def handle(self,*args,**options):
  report=dict(university_id='UK008',generated_at=now().isoformat(),database_changes=False,mappings_approved=False,source_review_date='2026-10-28',source_revalidated_at_runtime=False,evidence_note='References from the earlier official-page review; command reads current database records but does not fetch or independently revalidate pages. Revalidate evidence before import.',items=[])
  for cid,spec in ROUTES.items():
   item=dict(course_id=cid,reviewed_evidence=spec,proposed_course_changes={},record_issues=[],selected_intake=None,selected_study_mode=None,selected_academic_year=None,verified_tuition=None,scholarship_deduction=None,net_tuition=None,deposit_amount=None,fee_status='pending_exact_intake_mode_and_fee',scholarship_status='pending_exact_cohort_and_eligibility',deposit_status='pending_exact_cohort_and_offer_policy')
   courses=list(Course.objects.filter(university_id='UK008',course_id=cid))
   if len(courses)!=1:item['record_issues'].append(f'Expected one course; found {len(courses)}.')
   else:
    c=courses[0];item['stored_course']={k:getattr(c,k) for k in ('title','level','is_active','duration','location','start_month','start_year','course_url','ucas_cao_code','intake_months')}
    if not c.is_active:item['record_issues'].append('Course inactive.')
    if norm(c.title)!=norm(spec['expected_title']):item['record_issues'].append('Stored title differs from expected exact record; inspect identity.')
    if (cid=='C_UK008_52' and c.level!='UG') or (cid!='C_UK008_52' and c.level not in ('PG','PGT')):item['record_issues'].append('Stored programme grouping differs from the reviewed award level.')
    if spec['proposed_code'] and c.ucas_cao_code not in ('',spec['proposed_code']):item['record_issues'].append('Existing UCAS code differs; inspect before proposing code correction.')
    ts=list(Tuition.objects.filter(course=c,residency='INTL'))
    item['stored_international_tuitions']=[dict(tuition_fee=str(t.tuition_fee),scholarship=str(t.scholarship),tuition_deposit=str(t.tuition_deposit) if t.tuition_deposit is not None else None,currency=t.currency) for t in ts]
    if len(ts)!=1:item['record_issues'].append(f'Expected one international tuition row; found {len(ts)}.')
    if not item['record_issues']:
     proposed={'course_url':spec['url']}
     if spec['proposed_code']:proposed['ucas_cao_code']=spec['proposed_code']
     item['proposed_course_changes']={k:dict(before=getattr(c,k),proposed=v) for k,v in proposed.items() if getattr(c,k)!=v}
    item['stored_amounts_note']='Existing amounts retained for inspection only; no verification, discount or net tuition inferred.'
   item['status']='record_review_required' if item['record_issues'] else 'exact_title_award_lead_intake_and_fee_pending'
   report['items'].append(item)
   self.stdout.write(cid+': '+spec['expected_title']+'; '+item['status'])
   if item.get('stored_course'):
    c=item['stored_course'];self.stdout.write(f"  Stored intake: {c['start_month']} {c['start_year']}; duration: {c['duration']}")
   for k,v in item['proposed_course_changes'].items():self.stdout.write('  PROPOSED '+k+': '+str(v['before'])+' -> '+str(v['proposed']))
   self.stdout.write('  Duration evidence: '+spec['published_duration'])
   self.stdout.write('  '+spec['note'])
   for reason in item['record_issues']:self.stdout.write('  REVIEW: '+reason)
  folder=Path(settings.BASE_DIR)/'logs'/'bangor'/('identity-three-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  target=folder/'preview.json';target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  n=sum(bool(x['proposed_course_changes']) for x in report['items']);blocked=sum(bool(x['record_issues']) for x in report['items'])
  self.stdout.write(f'Records: 3; courses with detail proposals: {n}; record-review cases: {blocked}.')
  self.stdout.write('No new intake, duration, fee year, fee or scholarship/deposit amount assigned.')
  self.stdout.write('Report only. No database records or frontend files changed. Report: '+str(target))
