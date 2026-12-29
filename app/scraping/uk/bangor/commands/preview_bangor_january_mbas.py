import hashlib,json,re
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.timezone import now
from app.models import Course,Tuition

FEE='https://www.bangor.ac.uk/international/fees'

ROUTES={'C_UK008_38':('MBA Banking and Finance','banking-and-finance-mba','Banking and Finance MBA'),'C_UK008_39':('MBA International Business','international-business-mba','International Business MBA')}

def verify(page,folder):
 name=page.get('file','')
 if not name or Path(name).name!=name:raise CommandError('Unsafe captured filename.')
 try:raw=(folder/name).read_bytes()
 except OSError as exc:raise CommandError('Captured file missing: '+name) from exc
 if hashlib.sha256(raw).hexdigest()!=page.get('sha256') or page.get('http_status')!=200:raise CommandError('Source failed hash or HTTP validation: '+name)
 return page

class Command(BaseCommand):
 help='Preview two Bangor January 2027 MBA routes; no database writes.'
 
 def add_arguments(self,p):p.add_argument('--evidence')
 
 def handle(self,*args,**o):
  root=Path(settings.BASE_DIR)
  if o.get('evidence'):
   path=Path(o['evidence']);path=path if path.is_absolute() else root/path
  else:
   matches=sorted((root/'logs/bangor').glob('missing-evidence-*/evidence.json'))
   if not matches:raise CommandError('Run inspect_bangor_missing_evidence first.')
   path=matches[-1]
  data=json.loads(path.read_text(encoding='utf-8-sig'))
  if data.get('university_id')!='UK008' or data.get('database_changes') is not False:raise CommandError('Expected read-only Bangor evidence.')
  old=Path(data['original_evidence_path']);old=old if old.is_absolute() else root/old
  original=json.loads(old.read_text(encoding='utf-8-sig'))
  if original.get('university_id')!='UK008':raise CommandError('Original evidence is not Bangor.')
  fee=next((p for p in original['pages'] if p['source_url']==FEE),None)
  if not fee:raise CommandError('International fee table missing.')
  verify(fee,old.parent)
  tables=[t for t in fee.get('tables',[]) if t and 'Postgraduate Taught' in ' '.join(t[0]) and 'January 2027' in ' '.join(t[0])]
  if len(tables)!=1:raise CommandError('Cannot identify one January 2027 fee table.')
  col=next(i for i,v in enumerate(tables[0][0]) if 'January 2027' in v)
  rows=[r for r in tables[0] if r and r[0].strip()=='MBA']
  if len(rows)!=1 or len(rows[0])<=col or rows[0][col].replace(',','').strip()!='£20500':raise CommandError('MBA fee amount requires review.')
  pages={p['source_url']:p for p in data['pages']};proposals=[];blocked=[]
  for cid,(title,slug,heading) in ROUTES.items():
   try:
    url='https://www.bangor.ac.uk/courses/postgraduate-taught/'+slug;p=verify(pages[url],path.parent)
    text=' '.join(p.get('text','').split());h=' '.join(p.get('heading','').split())
    if heading.casefold() not in h.casefold() or 'January 2027' not in h:raise ValueError('MBA award/intake not confirmed.')
    if not re.search(r'Qualification\s+MBA\b',text,re.I) or not re.search(r'Duration\s+1\s+year',text,re.I) or not re.search(r'Study Mode\s+Full Time',text,re.I):raise ValueError('Full-time one-year MBA details not confirmed.')
    c=Course.objects.get(university_id='UK008',course_id=cid);ts=list(Tuition.objects.filter(course=c,residency='INTL'))
    if len(ts)!=1:raise ValueError('Expected one international tuition row.')
    t=ts[0]
    if c.title!=title or c.level!='PG' or c.start_month!='January' or not c.is_active or t.currency!='GBP':raise ValueError('Current course identity/intake needs review.')
    before=dict(title=c.title,level=c.level,start_month=c.start_month,start_year=c.start_year,duration=c.duration,location=c.location,course_url=c.course_url,tuition_fee=str(t.tuition_fee),stored_scholarship=str(t.scholarship),stored_deposit=str(t.tuition_deposit) if t.tuition_deposit is not None else None)
    proposals.append(dict(course_id=cid,before=before,proposed=dict(start_month='January',start_year=2027,duration='1 Year',course_url=url,tuition_fee='20500.00',currency='GBP',academic_year='2026/27',fee_basis='annual_tuition',study_mode='full_time'),source_url=url,source_sha256=p['sha256'],source_file=p['file'],fee_source=FEE,fee_source_sha256=fee['sha256'],scholarship='Exact awarded amount requires offer-letter confirmation.',deposit='Amount and deadline are specified in the offer letter; credited against tuition.'))
   except (KeyError,ValueError,Course.DoesNotExist) as exc:blocked.append(dict(course_id=cid,reason=str(exc)))
  report=dict(university_id='UK008',generated_at=now().isoformat(),database_changes=False,mappings_approved=False,evidence_path=str(path.resolve()),original_evidence_path=str(old.resolve()),proposals=proposals,blocked=blocked,notes=['Separate September MBA record C_UK008_14 unchanged.','No applicant award or deposit amount inferred.'])
  folder=root/'logs/bangor'/('january-mba-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
  output=folder/'preview.json';output.write_text(json.dumps(report,cls=DjangoJSONEncoder,indent=2,ensure_ascii=False),encoding='utf-8')
  for r in proposals:self.stdout.write(r['course_id']+': GBP '+r['before']['tuition_fee']+' -> 20500.00; January 2027; 1 Year full-time — proposal')
  for r in blocked:self.stdout.write(r['course_id']+': BLOCKED — '+r['reason'])
  self.stdout.write('Proposals: '+str(len(proposals))+'; blocked: '+str(len(blocked)));self.stdout.write('Report: '+str(output));self.stdout.write('Preview only. No database records changed. Scholarship and deposit scopes require reconciliation.')
  if blocked:raise CommandError('Blocked proposals require review; report saved.')
