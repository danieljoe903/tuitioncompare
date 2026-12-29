"""Read-only live-record comparison with previously reviewed Bangor research guidance."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from app.models import Course, Tuition

FEE_URL='https://www.bangor.ac.uk/international/fees'
START_URL='https://www.bangor.ac.uk/international/applying'
ROUTES={
 'C_BAN008_RES_05':dict(title='MRes Sport and Exercise Science',award='MRes',url='https://www.bangor.ac.uk/courses/postgraduate-research/sport-and-exercise-sciences-mres',published_duration='1–3 years; Full Time',band='Sport, Health & Exercise Science',amount='21000.00',bench_fee_included=None,note='Research-band applicability to this exact MRes requires confirmation. Do not replace the individual course duration with a generic one-year research duration.'),
 'C_UK008_64':dict(title='PhD Ocean Sciences',award='PhD',url='https://www.bangor.ac.uk/courses/postgraduate-research/ocean-sciences-phd',published_duration='2–3 years; Full Time',band='Ocean Sciences',amount='24500.00',bench_fee_included='2000.00',note='Published band includes the stated bench fee; do not add it a second time. Confirm exact mode and start.'),
 'C_UK008_65':dict(title='PhD Law',award='PhD',url='https://www.bangor.ac.uk/courses/postgraduate-research/law-phd',published_duration='Variable; course text says usually 3 years full-time or 4–5 years part-time',band='Law',amount='18500.00',bench_fee_included=None,note='Individual course page lists variable start and duration; retain both the variable wording and typical full-time duration.'),
}

def norm(value):
 return ' '.join(str(value).casefold().split())

class Command(BaseCommand):
 help='Record variable-start guidance and both research fee bands in a report only; do not select an intake or award.'
 def handle(self,*args,**options):
  report=dict(university_id='UK008',generated_at=now().isoformat(),database_changes=False,mappings_approved=False,source_review_date='2026-10-27',source_revalidated_at_runtime=False,
   evidence_note='References and reviewed facts are carried forward from the prior review. This command reads current database records, but does not fetch or revalidate source pages.',
   variable_start_guidance=dict(source_url=START_URL,note='Bangor accepts research applications throughout the year. Most academic Schools may agree a PhD start at different times of year, subject to supervisor agreement. This is general guidance, not proof of a particular intake for these three records. Exact MRes start arrangements require separate confirmation.'),
   proposed_fixed_intake=None,selected_fee_year=None,scholarship_amount=None,scholarship_deduction=None,deposit_amount=None,
   scholarship_review=dict(status='cohort_and_applicant_confirmation_required',note='Dean’s 20% and Head of School 10% published research terms reviewed cover 2026/27. No 2027/28 applicability or granted award is inferred. Vice-Chancellor 2026/27 application window has ended; that does not invalidate an award already granted.',source_urls=['https://www.bangor.ac.uk/international/future/deans-research-scholarship','https://www.bangor.ac.uk/international/future/heads-of-school-research-scholarship','https://www.bangor.ac.uk/international/future/vice-chancellor-research-scholarship']),
   deposit_review=dict(status='research_cohort_policy_confirmation_required',note='Check the applicant’s offer and exact research-cohort policy. No numeric deposit or waived deposit is inferred.',source_url='https://www.bangor.ac.uk/international/future/payment'),items=[])
  for cid,spec in ROUTES.items():
   item=dict(course_id=cid,reviewed_route=spec,record_issues=[],required_confirmation=['Exact agreed research start date','Full-time on-campus study mode and applicable fee classification','Exact MRes fee-band applicability' if spec['award']=='MRes' else 'Research subject-band match for this route'],selected_fee_year=None,proposed_fixed_intake=None)
   item['fee_year_candidates']=[dict(academic_year=year,source_entry_label=label,start_date_range=dict(from_date=start,to_date=end),currency='GBP',amount=spec['amount'],fee_basis='annual_tuition',mode='full_time_on_campus',subject_band=spec['band'],bench_fee_included=spec['bench_fee_included'],source_url=FEE_URL,status='unselected_subject_band_candidate') for year,label,start,end in [('2026/27','2026 entry','2026-09-01','2027-08-31'),('2027/28','2027 entry','2027-09-01','2028-08-31')]]
   matches=list(Course.objects.filter(university_id='UK008',course_id=cid))
   if len(matches)!=1:item['record_issues'].append(f'Expected one course; found {len(matches)}.')
   else:
    c=matches[0];item['stored_course']={k:getattr(c,k) for k in ('title','level','is_active','start_month','start_year','duration','location','course_url')}
    if not c.is_active:item['record_issues'].append('Course is inactive.')
    if norm(c.title)!=norm(spec['title']):item['record_issues'].append('Stored title differs from reviewed title; exact award mapping needs review.')
    if c.start_month=='September' and c.start_year==2026:item['stored_start_note']='Stored September 2026 date is in the past; retained for inspection only, not presented as an upcoming intake.'
    ts=list(Tuition.objects.filter(course=c,residency='INTL'))
    item['stored_international_tuitions']=[dict(tuition_fee=str(t.tuition_fee),scholarship=str(t.scholarship),tuition_deposit=str(t.tuition_deposit) if t.tuition_deposit is not None else None,currency=t.currency) for t in ts]
    if len(ts)!=1:item['record_issues'].append(f'Expected one international tuition row; found {len(ts)}.')
   report['items'].append(item)
   self.stdout.write(cid+': '+spec['title'])
   if item.get('stored_course'):
    c=item['stored_course'];self.stdout.write(f"  Stored intake retained: {c['start_month']} {c['start_year']}; duration: {c['duration']}")
   for band in item['fee_year_candidates']:self.stdout.write(f"  {band['academic_year']}: GBP {band['amount']} per year; {band['start_date_range']['from_date']} to {band['start_date_range']['to_date']}; candidate only")
   self.stdout.write('  No fixed new intake or fee year selected. '+spec['note'])
   for reason in item['record_issues']:self.stdout.write('  REVIEW: '+reason)
  folder=Path(settings.BASE_DIR)/'logs'/'bangor'/('research-fee-years-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  path=folder/'preview.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
  self.stdout.write('Courses: 3; fee-year candidates: 6; selected intakes: 0; scholarship amounts assigned: 0.')
  self.stdout.write('Report only; no database records or frontend files changed. Report: '+str(path))
