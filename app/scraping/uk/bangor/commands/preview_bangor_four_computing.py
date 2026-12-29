"""Preview four January 2027 computing routes and conditional rule scopes."""
import copy
import hashlib
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now
from app.models import Course, Tuition, ScholarshipRule, DepositPolicy

BASE='https://www.bangor.ac.uk'
INTAKE=BASE+'/international/courses/january-start'
FEE=BASE+'/international/fees'
AWARD=BASE+'/international/future/international-scholarship'
PAYMENT=BASE+'/international/future/payment'
OWNER='bangor_jan27_v1'
PG_NAME='Bangor International Scholarship — PG January 2027 — actual award'
ROUTES={
 'C_UK008_36':('MSc Advanced Computer Science','advanced-computer-science-msc','Advanced Computer Science MSc','MSc Advanced Computer Science'),
 'C_UK008_37':('MSc Advanced Data Science','advanced-data-science-msc','Advanced Data Science MSc','MSc Advanced Data Science'),
 'C_UK008_66':('MSc Computing','computing-msc','Computing MSc','MSc Computing'),
 'C_UK008_67':('MSc Computing for Data Science','computing-for-data-science-msc','Computing for Data Science MSc','MSc Computing for Data Science'),
}

def load(path):
 try:return json.loads(path.read_text(encoding='utf-8-sig'))
 except (OSError,ValueError) as exc:raise CommandError('Cannot read evidence: '+str(path)) from exc

def page(data,url):
 items=[p for p in data.get('pages',[]) if p.get('source_url')==url]
 if len(items)!=1:raise CommandError('Expected one captured source for '+url)
 return items[0]

def capture(p,folder):
 name=p.get('file','')
 if not name or Path(name).name!=name or p.get('http_status')!=200:raise CommandError('Invalid source file or HTTP status.')
 try:raw=(folder/name).read_bytes()
 except OSError as exc:raise CommandError('Missing captured source: '+name) from exc
 if hashlib.sha256(raw).hexdigest()!=p.get('sha256'):raise CommandError('Source hash mismatch: '+name)
 return BeautifulSoup(raw,'html.parser')

def text(soup):return ' '.join(soup.stripped_strings)

def fee_check(soup):
 found=[]
 for table in soup.find_all('table'):
  rows=[[' '.join(c.stripped_strings) for c in tr.find_all(['th','td'])] for tr in table.find_all('tr')]
  if not rows or 'Postgraduate Taught' not in ' '.join(rows[0]):continue
  cols=[i for i,h in enumerate(rows[0]) if re.search(r'January\s+2027',h,re.I)]
  for row in rows[1:]:
   if len(cols)==1 and row and row[0].strip()=='Computer Science' and len(row)>cols[0]:found.append(row[cols[0]].replace(',','').replace(' ',''))
 if found!=['£20500']:raise CommandError('January 2027 Computer Science fee band changed or is not unique.')

class Command(BaseCommand):
 help='Preview four Bangor computing routes and conditional scholarship/deposit scopes; no database writes.'
 def add_arguments(self,parser):parser.add_argument('--evidence',help='Path to missing-evidence JSON; newest by default.')
 def handle(self,*args,**o):
  root=Path(settings.BASE_DIR)
  if o.get('evidence'):
   path=Path(o['evidence']);path=path if path.is_absolute() else root/path
  else:
   files=sorted((root/'logs/bangor').glob('missing-evidence-*/evidence.json'))
   if not files:raise CommandError('Bangor missing-evidence report not found.')
   path=files[-1]
  gap=load(path)
  if gap.get('university_id')!='UK008' or gap.get('database_changes') is not False or not gap.get('original_evidence_path'):raise CommandError('Expected read-only Bangor evidence.')
  old=Path(gap['original_evidence_path']);old=old if old.is_absolute() else root/old
  original=load(old)
  if original.get('university_id')!='UK008':raise CommandError('Original evidence belongs to another university.')
  sources={}
  for url in (INTAKE,FEE,AWARD,PAYMENT):
   p=page(original,url);sources[url]=(p,capture(p,old.parent))
  intake=text(sources[INTAKE][1]);award=text(sources[AWARD][1]);payment=text(sources[PAYMENT][1]);fee_check(sources[FEE][1])
  if not re.search(r'January\s+2027',intake,re.I):raise CommandError('January 2027 not found in intake source.')
  match=re.search(r'Computer Science\s*&\s*Engineering\s+Computer Science Programmes(.{0,1600}?)Electronic Engineering Programmes',intake,re.I)
  if not match:raise CommandError('Cannot isolate January Computer Science course group.')
  group=match.group(1)
  if not re.search(r'postgraduate taught courses',award,re.I) or not re.search(r'offer letter',award,re.I) or not re.search(r'self.fund',award,re.I):raise CommandError('Scholarship evidence requires review.')
  if not re.search(r'deposit.{0,250}offer letter',payment,re.I):raise CommandError('Deposit evidence requires review.')
  rows=[];blocked=[]
  for cid,(title,slug,heading,label) in ROUTES.items():
   try:
    if not re.search(r'(?<!\w)'+re.escape(label)+r'(?=\s+MSc\b|\s*$)',group,re.I):raise ValueError('Exact programme not established in January intake group.')
    url=BASE+'/courses/postgraduate-taught/'+slug
    candidates=[(p,old.parent) for p in original.get('pages',[]) if p.get('source_url')==url]+[(p,path.parent) for p in gap.get('pages',[]) if p.get('source_url')==url]
    if not candidates:raise ValueError('Exact course capture missing.')
    p,folder=candidates[-1];soup=capture(p,folder);h=soup.find('h1');h=text(h) if h else '';body=text(soup)
    if heading.casefold() not in h.casefold() or not re.search(r'Qualification\s+MSc\b',body,re.I):raise ValueError('Exact MSc award not established.')
    if not re.search(r'Start Month\s+January\s*&\s*September',body,re.I) or not re.search(r'Duration\s+1\s+year\s+full.time',body,re.I) or not re.search(r'Study Mode\s+Full\s+Time',body,re.I):raise ValueError('January start month or one-year full-time route not established.')
    c=Course.objects.get(university_id='UK008',course_id=cid,is_active=True);ts=list(Tuition.objects.filter(course=c,residency='INTL'))
    if c.title!=title or c.level not in ('PG','PGT') or c.start_month!='January' or c.start_year not in (2026,2027):raise ValueError('Stored course identity or intake differs from reviewed record.')
    if len(ts)!=1 or ts[0].currency!='GBP':raise ValueError('Expected one international GBP tuition row.')
    t=ts[0]
    rows.append({'course_id':cid,'before':{'title':c.title,'start_month':c.start_month,'start_year':c.start_year,'duration':c.duration,'location':c.location,'course_url':c.course_url,'tuition_fee':str(t.tuition_fee),'stored_scholarship':str(t.scholarship),'stored_deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None},'proposed':{'start_month':'January','start_year':2027,'academic_year':'2026/27','duration':'1 Year','study_mode':'full_time','course_url':url,'tuition_fee':'20500.00','currency':'GBP','fee_basis':'annual_tuition'},'course_source':{'url':url,'sha256':p['sha256'],'file':p['file'],'heading':h},'intake_note':'January 2027 list names the course; its individual heading is older and does not separately state January 2027. Application portal choices were not inspected because sign-in is required.','fee_note':'GBP 20,500 is a Computer Science subject-band match, not an individually quoted fee.'})
   except (Course.DoesNotExist,ValueError,CommandError) as exc:blocked.append({'course_id':cid,'reason':str(exc)})
  rules=list(ScholarshipRule.objects.filter(scholarship__university_id='UK008',scholarship__name=PG_NAME).select_related('scholarship'))
  policies=list(DepositPolicy.objects.filter(university_id='UK008',academic_year='2026/27'))
  scope_blocked=[];award_scope=deposit_scope=None
  if len(rules)!=1 or not rules[0].verified or rules[0].source_url!=AWARD or not isinstance(rules[0].rules,dict) or rules[0].rules.get('importer')!=OWNER:
   scope_blocked.append('Existing reviewed postgraduate scholarship rule missing or changed.')
  else:
   old_rule=rules[0].rules; conditions=old_rule.get('conditions',{});existing=conditions.get('course_id') if isinstance(conditions,dict) else None
   if not isinstance(existing,list) or not all(isinstance(i,str) for i in existing):scope_blocked.append('Scholarship course scope requires review.')
   else:
    proposed=copy.deepcopy(old_rule);proposed['conditions']['course_id']=sorted(set(existing)|{r['course_id'] for r in rows})
    award_scope={'before':existing,'proposed':proposed['conditions']['course_id'],'additional':sorted(set(proposed['conditions']['course_id'])-set(existing)),'note':'Conditional rule: applicant-specific confirmed award only; no award is automatically assumed.'}
  if len(policies)!=1 or not policies[0].verified or policies[0].currency!='GBP' or policies[0].source_url!=PAYMENT or not isinstance(policies[0].rules,dict) or policies[0].rules.get('importer')!=OWNER:
   scope_blocked.append('Existing reviewed 2026/27 deposit policy missing or changed.')
  else:
   existing=policies[0].rules.get('course_ids')
   if not isinstance(existing,list) or not all(isinstance(i,str) for i in existing):scope_blocked.append('Deposit course scope requires review.')
   else:
    proposed=sorted(set(existing)|{r['course_id'] for r in rows})
    deposit_scope={'before':existing,'proposed':proposed,'additional':sorted(set(proposed)-set(existing)),'note':'Deposit amount and exceptions require the offer letter and applicant assessment.'}
  report={'university_id':'UK008','generated_at':now().isoformat(),'database_changes':False,'mappings_approved':False,'evidence_path':str(path.resolve()),'original_evidence_path':str(old.resolve()),'proposals':rows,'blocked':blocked,'scope_blocked':scope_blocked,'scholarship_scope':award_scope,'deposit_scope':deposit_scope,'sources':{url:{'sha256':p['sha256'],'file':p['file']} for url,(p,_) in sources.items()},'other_routes_pending':['C_UK008_41','C_UK008_70'],'notes':['Fees are subject-band proposals; older individual page headings are retained.', 'No actual applicant award or numeric deposit is inferred.', 'Broadband fee band and Nanotechnology fee remain unresolved.']}
  folder=root/'logs/bangor'/('four-computing-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
  output=folder/'preview.json';output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  for r in rows:self.stdout.write(f"{r['course_id']}: GBP {r['before']['tuition_fee']} -> 20500.00; January 2027 / 2026/27; 1 year full-time — subject-band proposal\n  Individual heading: {r['course_source']['heading']}")
  for r in blocked:self.stdout.write(r['course_id']+': BLOCKED — '+r['reason'])
  for reason in scope_blocked:self.stdout.write('SCOPE BLOCKED — '+reason)
  self.stdout.write(f'Proposals: {len(rows)}; course blocked: {len(blocked)}; scope blocked: {len(scope_blocked)}')
  self.stdout.write('Scholarship: conditional offer-letter amount. Deposit: offer-letter amount, subject to applicant assessment.')
  self.stdout.write('Broadband and Nanotechnology remain pending. Report: '+str(output))
  self.stdout.write('Preview only. No database records or scopes changed.')
  if blocked or scope_blocked:raise CommandError('Some proposals require review; report saved.')
