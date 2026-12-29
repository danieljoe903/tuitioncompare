"""Read-only inspection of two possibly related Bangor LLM records."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q
from django.utils.timezone import now
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, ScholarshipRule, DepositPolicy

PAIR=('C_UK008_18','C_UK008_47')
URL='https://www.bangor.ac.uk/courses/postgraduate-taught/international-law-and-human-rights'

def references(value,cid):
 if isinstance(value,dict):return any(references(v,cid) for v in value.values())
 if isinstance(value,list):return any(references(v,cid) for v in value)
 return value==cid

class Command(BaseCommand):
 help='Inspect Bangor LLM International Law and Criminal Law/Human Rights records; no mapping or retirement.'
 def handle(self,*args,**options):
  rules=list(ScholarshipRule.objects.filter(Q(scholarship__university_id='UK008')|Q(scholarship__university__isnull=True)).select_related('scholarship'))
  policies=list(DepositPolicy.objects.filter(university_id='UK008'))
  report={'university_id':'UK008','generated_at':now().isoformat(),'database_changes':False,'mappings_approved':False,'duplicate_confirmed':False,'shared_candidate':{'title':'LLM International Law and Human Rights','source_url':URL,'source_review_date':'2026-10-28','source_revalidated_at_runtime':False,'note':'This advertised title differs from both stored titles. A common candidate does not prove duplicate records. Review exact intake, mode and award before any replacement or retirement.'},'courses':[],'issues':[]}
  for cid in PAIR:
   matches=list(Course.objects.filter(university_id='UK008',course_id=cid))
   if len(matches)!=1:
    report['issues'].append(f'{cid}: expected one course; found {len(matches)}.');continue
   c=matches[0]
   row={'course_id':cid,'course':{k:getattr(c,k) for k in ('title','level','is_active','start_month','start_year','duration','location','course_url','ucas_cao_code','intake_months','work_placement')},'international_tuitions':[],'other_tuitions':[],'related_counts':[]}
   for t in Tuition.objects.filter(course=c).order_by('residency','pk'):
    source=TuitionSource.objects.filter(tuition=t).first()
    info={'tuition_id':t.pk,'residency':t.residency,'currency':t.currency,'tuition_fee':str(t.tuition_fee),'scholarship':str(t.scholarship),'tuition_deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None,'scholarship_source_id':t.scholarship_source_id,'source_metadata':{k:getattr(source,k) for k in ('academic_year','source_url','source_course_code','source_course_name','fee_basis','raw_fees')} if source else None}
    row['international_tuitions' if t.residency=='INTL' else 'other_tuitions'].append(info)
   row['audit_count']=TuitionUpdateAudit.objects.filter(course_identifier=cid).count()
   row['explicit_scholarship_rule_links']=[{'scholarship_id':r.scholarship_id,'name':r.scholarship.name,'verified':r.verified,'source_url':r.source_url} for r in rules if references(r.rules,cid)]
   row['explicit_deposit_policy_links']=[{'policy_id':p.pk,'academic_year':p.academic_year,'verified':p.verified,'source_url':p.source_url} for p in policies if references(p.rules,cid)]
   for relation in c._meta.related_objects:
    if not (relation.one_to_many or relation.one_to_one or relation.many_to_many):continue
    accessor=relation.get_accessor_name()
    if not accessor or accessor.endswith('+'):continue
    try:
     linked=getattr(c,accessor)
     count=linked.count() if hasattr(linked,'count') else int(linked is not None)
     if count:row['related_counts'].append({'model':relation.related_model._meta.label,'accessor':accessor,'count':count})
    except Exception as exc:
     row['related_counts'].append({'accessor':accessor,'inspection_error':type(exc).__name__})
   report['courses'].append(row)
   self.stdout.write(f"{cid}: {c.title}; active={c.is_active}; {c.start_month} {c.start_year}; {c.duration}; {c.location}")
   self.stdout.write('  URL: '+c.course_url+'; code: '+(c.ucas_cao_code or '(blank)'))
   for t in row['international_tuitions']:self.stdout.write(f"  INTL: {t['currency']} {t['tuition_fee']}; stored scholarship {t['scholarship']}; stored deposit {t['tuition_deposit']}; source={'yes' if t['source_metadata'] else 'no'}")
   self.stdout.write(f"  Audits: {row['audit_count']}; explicit award links: {len(row['explicit_scholarship_rule_links'])}; explicit deposit links: {len(row['explicit_deposit_policy_links'])}")
   for rel in row['related_counts']:self.stdout.write('  Related: '+str(rel))
  if len(report['courses'])==2:
   a,b=report['courses'];keys=('level','start_month','start_year','duration','location','intake_months','work_placement')
   report['comparison']={'same_fields':[k for k in keys if a['course'][k]==b['course'][k]],'different_fields':{k:{a['course_id']:a['course'][k],b['course_id']:b['course'][k]} for k in keys if a['course'][k]!=b['course'][k]},'note':'Similar data are an inspection lead only. No canonical record has been selected. Zero explicit policy links does not establish absence of general award coverage.'}
  folder=Path(settings.BASE_DIR)/'logs'/'bangor'/('law-pair-inspection-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  path=folder/'inspection.json';path.write_text(json.dumps(report,indent=2,ensure_ascii=False,cls=DjangoJSONEncoder),encoding='utf-8')
  self.stdout.write('Shared advertised candidate: LLM International Law and Human Rights. No replacement or duplicate retirement approved.')
  self.stdout.write('Read-only inspection. No database records changed. Report: '+str(path))
