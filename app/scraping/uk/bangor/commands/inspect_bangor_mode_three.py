"""Read-only inspection of three Bangor course records with multiple route variants."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit

ROUTES={
 'C_UK008_17':{'expected_title':'MSc Environmental Forestry','variants':[{'mode':'campus full-time','duration':'1 year','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/environmental-forestry-msc'},{'mode':'campus part-time','duration':'2 or 3 years','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/environmental-forestry-msc'},{'mode':'distance learning part-time','duration':'2 or 3 years','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/environmental-forestry-distance-learning-msc'}]},
 'C_UK008_20':{'expected_title':'MA Education Studies','variants':[{'mode':'full-time, without placement','duration':'12 months','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/education-studies-full-time-ma'},{'mode':'full-time, with placement','duration':'15 months','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/education-studies-with-placement-full-time-ma'}]},
 'C_UK008_40':{'expected_title':'MSc Public Health and Health Promotion','variants':[{'mode':'full-time','duration':'1 year','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/public-health-and-health-promotion-msc'},{'mode':'two-year option, exact mode requires confirmation','duration':'2 years','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/public-health-and-health-promotion-msc'},{'mode':'part-time','duration':'3 years','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/public-health-and-health-promotion-3-years-part-time-msc'}]},
}
class Command(BaseCommand):
 help='Inspect mode, duration and evidence for Forestry, Education and Public Health; no route selection or database changes.'
 def handle(self,*args,**options):
  report={'university_id':'UK008','generated_at':now().isoformat(),'database_changes':False,'mappings_approved':False,'selected_modes':False,'evidence_review_date':'2026-10-28','source_revalidated_at_runtime':False,'items':[]}
  fields=('title','level','is_active','duration','location','start_month','start_year','intake_months','course_url','ucas_cao_code','work_placement','overview','modules','entry_requirements')
  for cid,reference in ROUTES.items():
   item={'course_id':cid,'reviewed_variants':reference,'issues':[]}
   found=list(Course.objects.filter(university_id='UK008',course_id=cid))
   if len(found)!=1:item['issues'].append('Expected one course; found '+str(len(found)))
   else:
    c=found[0];item['stored_course']={k:getattr(c,k) for k in fields}
    if c.title!=reference['expected_title']:item['issues'].append('Stored title differs from the expected record.')
    if not c.is_active:item['issues'].append('Course inactive.')
    item['tuitions']=[]
    for t in Tuition.objects.filter(course=c).order_by('residency','pk'):
     source=TuitionSource.objects.filter(tuition=t).first()
     item['tuitions'].append({'tuition_id':t.pk,'residency':t.residency,'currency':t.currency,'tuition_fee':str(t.tuition_fee),'scholarship':str(t.scholarship),'tuition_deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None,'scholarship_source_id':t.scholarship_source_id,'source_metadata':{k:getattr(source,k) for k in ('academic_year','source_url','source_course_code','source_course_name','fee_basis','raw_fees')} if source else None})
    item['tuition_audit_count']=TuitionUpdateAudit.objects.filter(course_identifier=cid).count()
    self.stdout.write(f"{cid}: {c.title}; {c.duration}; {c.location}; {c.start_month} {c.start_year}; placement={c.work_placement}")
    self.stdout.write('  URL: '+c.course_url+'; code: '+(c.ucas_cao_code or '(blank)'))
    for field in ('overview','modules','entry_requirements'):
     self.stdout.write('  '+field+': '+(getattr(c,field) or '(blank)'))
    for t in item['tuitions']:
     if t['residency']=='INTL':self.stdout.write(f"  INTL: {t['currency']} {t['tuition_fee']}; stored scholarship {t['scholarship']}; deposit {t['tuition_deposit']}; source={'yes' if t['source_metadata'] else 'no'}")
   report['items'].append(item)
   for issue in item['issues']:self.stdout.write('  REVIEW: '+issue)
  folder=Path(settings.BASE_DIR)/'logs'/'bangor'/('mode-three-inspection-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  path=folder/'inspection.json';path.write_text(json.dumps(report,indent=2,ensure_ascii=False,cls=DjangoJSONEncoder),encoding='utf-8')
  self.stdout.write('Stored descriptions and durations are leads, not proof of mode. No new intake, fee, award or deposit selected.')
  self.stdout.write('Source references carried forward from earlier review; not fetched again. Read-only inspection. Report: '+str(path))
