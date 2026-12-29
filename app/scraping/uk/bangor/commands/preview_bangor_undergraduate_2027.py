"""Read-only comparison of Bangor undergraduate records with reviewed catalogue leads."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from app.models import Course, Tuition

# Catalogue evidence reviewed on 2026-10-27. URLs are retained as references;
# the command does not fetch pages or independently reconfirm their contents.
ROUTES = {
 'C_UK008_01': ('BSc (Hons) Accounting and Finance','NN4H',3,'https://www.bangor.ac.uk/courses?term=accounting+and+finance'),
 'C_UK008_02': ('BSc (Hons) Business Management','N200',3,'https://www.bangor.ac.uk/courses?term=Business+Management'),
 'C_UK008_03': ('BSc (Hons) Computer Science','G400',3,'https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=computer'),
 'C_UK008_04': ('LLB (Hons) Law','M100',3,'https://www.bangor.ac.uk/courses?level_of_study=All&term=law'),
 'C_UK008_05': ('BSc (Hons) Psychology','C800',3,'https://www.bangor.ac.uk/courses?level_of_study=All&term=psychology'),
 'C_UK008_06': ('BSc (Hons) Marine Biology','C160',3,'https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=marine+biology'),
 'C_UK008_07': ('BSc (Hons) Zoology with Herpetology','C304',3,'https://www.bangor.ac.uk/courses?term=zoology'),
 'C_UK008_08': ('BSc (Hons) Environmental Science','F900',3,'https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=environmental'),
 'C_UK008_09': ('BSc (Hons) Marketing','N501',3,'https://www.bangor.ac.uk/courses?term=marketing'),
 'C_UK008_28': ('BSc (Hons) Business Management (with Foundation Year)','N20F',4,'https://www.bangor.ac.uk/courses?term=Business+Management'),
 'C_UK008_29': ('BSc (Hons) Computer Science (with Foundation Year)','G40F',4,'https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=computer'),
 'C_UK008_30': ('BSc (Hons) Marine Biology & Oceanography','CF17',3,'https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=biology'),
 'C_UK008_31': ('BSc (Hons) Zoology with Animal Behaviour','C3D3',3,'https://www.bangor.ac.uk/courses?term=zoology'),
 'C_UK008_32': ('BSc (Hons) Sport and Exercise Science','C616',3,'https://www.bangor.ac.uk/courses?term=sport'),
 'C_UK008_35': ('BSc (Hons) Forestry','D500',3,'https://www.bangor.ac.uk/courses?term=forestry'),
}
PENDING = {
 'C_UK008_10':'Criminology and Criminal Justice: confirm exact September 2027 intake.',
 'C_UK008_11':'English Literature: 2027 prospectus lists award; confirm exact start date.',
 'C_UK008_12':'History: confirm exact September 2027 intake.',
 'C_UK008_53':'Drama, Theatre and Performance: confirm exact route and intake.',
 'C_UK008_54':'Politics: confirm exact route and intake.',
 'C_UK008_55':'Sociology: confirm exact route and intake.',
}

def normal(s):
 return ' '.join(str(s).casefold().replace('&','and').split())

class Command(BaseCommand):
 help = 'Preview Bangor undergraduate 2027 catalogue leads against the live database; no database writes.'
 def handle(self,*args,**options):
  report={'university_id':'UK008','database_changes':False,'mappings_approved':False,'evidence_review_date':'2026-10-27','source_revalidated_at_runtime':False,'fee_status':'September 2027 international fee not verified by this preview','items':[],'pending_routes':PENDING}
  for cid,(title,code,years,url) in ROUTES.items():
   matches=list(Course.objects.filter(university_id='UK008',course_id=cid))
   item={'course_id':cid,'reviewed_source':url,'proposed':{'title':title,'start_month':'September','start_year':2027,'duration':f'{years} Years','ucas_cao_code':code},'fee_proposal':None,'scholarship_scope':'not reconciled for 2027/28','deposit_scope':'not reconciled for 2027/28','blockers':[]}
   if len(matches)!=1:
    item['blockers'].append('Expected exactly one course in UK008; found '+str(len(matches)))
   else:
    c=matches[0]; fields=('title','level','is_active','start_month','start_year','duration','location','course_url','ucas_cao_code','intake_months')
    item['before']={k:getattr(c,k) for k in fields}
    if not c.is_active:item['blockers'].append('Course is inactive.')
    if c.level!='UG':item['blockers'].append('Stored level is not UG.')
    if normal(c.title)!=normal(title):item['blockers'].append('Stored title differs from the reviewed title; inspect identity before mapping.')
    ts=list(Tuition.objects.filter(course=c,residency='INTL'))
    item['international_tuition_rows']=[{'fee':str(t.tuition_fee),'currency':t.currency,'scholarship':str(t.scholarship),'deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None} for t in ts]
    if len(ts)!=1:item['blockers'].append('Expected one international tuition row; found '+str(len(ts))+'.')
    else:item['stored_fee_note']='Stored numeric value is shown for comparison only; this preview does not verify it for September 2027.'
    item['changes']={k:{'before':getattr(c,k),'proposed':v} for k,v in item['proposed'].items() if getattr(c,k)!=v}
   item['status']='blocked_for_identity_review' if item['blockers'] else 'candidate_only'
   report['items'].append(item)
   self.stdout.write(f"{cid}: {item['status']}; {code}; September 2027; {years} years; fee unconfirmed")
   if item.get('changes'):
    for k,v in item['changes'].items():self.stdout.write('  '+k+': '+str(v['before'])+' -> '+str(v['proposed']))
   for reason in item['blockers']:self.stdout.write('  BLOCKED: '+reason)
  folder=Path(settings.BASE_DIR)/'logs'/'bangor'/('undergraduate-2027-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'))
  folder.mkdir(parents=True,exist_ok=True)
  target=folder/'preview.json';target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  n=sum(not x['blockers'] for x in report['items'])
  self.stdout.write(f'Candidate routes: {n}; blocked: {15-n}; additional pending routes: 6.')
  self.stdout.write('Source references were reviewed previously; this command does not fetch or revalidate them.')
  self.stdout.write('Fee, scholarship and deposit for 2027/28 remain unconfirmed. No database records changed.')
  self.stdout.write('Report: '+str(target))
