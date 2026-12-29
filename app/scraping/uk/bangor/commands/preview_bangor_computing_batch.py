"""Evidence-only review of Bangor computing January 2027 candidates."""
import hashlib
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now
from app.models import Course, Tuition

BASE='https://www.bangor.ac.uk'
INTAKE=BASE+'/international/courses/january-start'
FEE=BASE+'/international/fees'
AWARD=BASE+'/international/future/international-scholarship'
PAYMENT=BASE+'/international/future/payment'
ROUTES={
 'C_UK008_36':('MSc Advanced Computer Science','advanced-computer-science-msc','Advanced Computer Science MSc','MSc Advanced Computer Science','computer'),
 'C_UK008_37':('MSc Advanced Data Science','advanced-data-science-msc','Advanced Data Science MSc','MSc Advanced Data Science','computer'),
 'C_UK008_41':('MSc Broadband and Optical Communications','broadband-and-optical-communications-msc','Broadband and Optical Communications MSc','MSc Broadband and Optical Communications','broadband'),
 'C_UK008_66':('MSc Computing','computing-msc','Computing MSc','MSc Computing','computer'),
 'C_UK008_67':('MSc Computing for Data Science','computing-for-data-science-msc','Computing for Data Science MSc','MSc Computing for Data Science','computer'),
 'C_UK008_70':('MSc Nanotechnology and Microfabrication','nanotechnology-and-microfabrication-msc','Nanotechnology and Microfabrication MSc','MSc Nanotechnology and Microfabrication','nano'),
}

def load(path):
 try:return json.loads(path.read_text(encoding='utf-8-sig'))
 except (OSError,ValueError) as exc:raise CommandError('Cannot read evidence: '+str(path)) from exc

def get_page(data,url):
 pages=[p for p in data.get('pages',[]) if p.get('source_url')==url]
 if len(pages)!=1:raise CommandError('Expected exactly one source page: '+url)
 return pages[0]

def read_capture(page,folder):
 name=page.get('file','')
 if not name or Path(name).name!=name or page.get('http_status')!=200:raise CommandError('Invalid capture details.')
 try:raw=(folder/name).read_bytes()
 except OSError as exc:raise CommandError('Missing captured file: '+name) from exc
 if hashlib.sha256(raw).hexdigest()!=page.get('sha256'):raise CommandError('Source hash mismatch: '+name)
 return BeautifulSoup(raw,'html.parser')

def norm(soup):return ' '.join(soup.stripped_strings)

def fee_rows(soup):
 result={}
 for table in soup.find_all('table'):
  rows=[[' '.join(c.stripped_strings) for c in tr.find_all(['th','td'])] for tr in table.find_all('tr')]
  if not rows or 'Postgraduate Taught' not in ' '.join(rows[0]):continue
  columns=[i for i,c in enumerate(rows[0]) if re.search(r'January\s+2027',c,re.I)]
  if len(columns)!=1:continue
  col=columns[0]
  for row in rows:
   if len(row)<=col:continue
   for target in ('Computer Science','Electronic Engineering','Nanotechnology'):
    if row[0].strip().rstrip('*')==target:
     if target in result:raise CommandError('Duplicate January fee row: '+target)
     result[target]=row[col].replace(',','').replace(' ','')
 if result!={'Computer Science':'£20500','Electronic Engineering':'£22500','Nanotechnology':'N/A'}:
  raise CommandError('January 2027 fee table changed or is incomplete; review sources.')
 return result

class Command(BaseCommand):
 help='Review Bangor computing candidates and conditional award/deposit evidence; no database writes.'
 def add_arguments(self,parser):parser.add_argument('--evidence',help='Path to missing-evidence JSON; newest by default.')
 def handle(self,*args,**options):
  root=Path(settings.BASE_DIR)
  if options.get('evidence'):
   path=Path(options['evidence']);path=path if path.is_absolute() else root/path
  else:
   files=sorted((root/'logs/bangor').glob('missing-evidence-*/evidence.json'))
   if not files:raise CommandError('Bangor missing-evidence report not found.')
   path=files[-1]
  gap=load(path)
  if gap.get('university_id')!='UK008' or gap.get('database_changes') is not False:raise CommandError('Expected read-only Bangor evidence.')
  if not gap.get('original_evidence_path'):raise CommandError('Original evidence path missing.')
  original_path=Path(gap['original_evidence_path']);original_path=original_path if original_path.is_absolute() else root/original_path
  original=load(original_path)
  if original.get('university_id')!='UK008':raise CommandError('Original evidence belongs to another university.')
  pages={}
  for url in (INTAKE,FEE,AWARD,PAYMENT):
   p=get_page(original,url);pages[url]=(p,read_capture(p,original_path.parent))
  intake=norm(pages[INTAKE][1]); rates=fee_rows(pages[FEE][1]);award=norm(pages[AWARD][1]);payment=norm(pages[PAYMENT][1])
  if not re.search(r'January\s+2027',intake,re.I):raise CommandError('January 2027 source label not found.')
  if not re.search(r'postgraduate taught courses',award,re.I) or not re.search(r'offer letter',award,re.I):raise CommandError('Scholarship source needs review.')
  if not re.search(r'deposit.{0,250}offer letter',payment,re.I):raise CommandError('Offer-letter deposit source needs review.')
  out=[]
  for cid,(title,slug,heading,label,kind) in ROUTES.items():
   url=BASE+'/courses/postgraduate-taught/'+slug
   candidates=[(p,original_path.parent) for p in original.get('pages',[]) if p.get('source_url')==url]+[(p,path.parent) for p in gap.get('pages',[]) if p.get('source_url')==url]
   if not candidates:raise CommandError(cid+': source page missing.')
   p,folder=candidates[-1];soup=read_capture(p,folder);h=soup.find('h1');h=norm(h) if h else '';text=norm(soup)
   if heading.casefold() not in h.casefold() or not re.search(r'Qualification\s+MSc\b',text,re.I):raise CommandError(cid+': exact MSc route not established.')
   if label not in intake:raise CommandError(cid+': not found in January intake list.')
   courses=list(Course.objects.filter(university_id='UK008',course_id=cid))
   if len(courses)!=1:raise CommandError(cid+': expected one database course.')
   c=courses[0];ts=list(Tuition.objects.filter(course=c,residency='INTL'))
   if c.title!=title or not c.is_active or c.level not in ('PG','PGT') or len(ts)!=1 or ts[0].currency!='GBP':raise CommandError(cid+': stored course or international tuition requires review.')
   if kind=='computer': fee_note='Computer Science January 2027 band is GBP 20,500; exact route intake must be confirmed before use.';candidate='20500.00'
   elif kind=='broadband':fee_note='January list groups the course with computing, while its course page is associated with Electronic Engineering. January bands are GBP 20,500 and GBP 22,500; confirm the applicable band.';candidate=None
   else:fee_note='January Nanotechnology band is N/A despite the January list naming the course; verify the actual fee.';candidate=None
   reason='January intake list names this course, but the course page heading does not explicitly confirm January 2027: '+h
   out.append({'course_id':cid,'title':title,'database_start':f'{c.start_month} {c.start_year}','database_duration':c.duration,'stored_international_fee':str(ts[0].tuition_fee),'status':'pending_intake_and_fee_review','course_heading':h,'course_source':{'url':url,'sha256':p['sha256'],'file':p['file']},'intake_conflict':reason,'fee_candidate':candidate,'fee_note':fee_note,'scholarship_status':'General international postgraduate taught scholarship may apply to an eligible applicant; confirmed award and exact cohort required. Scope not extended.','deposit_status':'Offer-letter deposit rules require exact cohort and applicant assessment. Scope not extended.'})
  sources={url:{'sha256':p['sha256'],'file':p['file']} for url,(p,_) in pages.items()}
  report={'university_id':'UK008','generated_at':now().isoformat(),'database_changes':False,'mappings_approved':False,'scholarship_scope_saved':False,'deposit_scope_saved':False,'fee_rows':rates,'sources':sources,'courses':out,'summary':{'courses':len(out),'verified_fee_proposals':0,'pending_intake_and_fee_review':len(out),'candidate_computing_band':4,'broadband_band_conflicts':1,'nanotechnology_fee_unavailable':1},'notes':['No fee, applicant award or deposit amount was inferred.','Scholarship and deposit applicability remain conditional; no policy or database records were changed.']}
  folder=root/'logs/bangor'/('computing-batch-review-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
  output=folder/'review.json';output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  for r in out:
   self.stdout.write(r['course_id']+': PENDING — '+r['intake_conflict'])
   self.stdout.write('  '+r['fee_note'])
  self.stdout.write('Verified fee proposals: 0; pending intake/fee: '+str(len(out)))
  self.stdout.write('Scholarship and deposit: conditional evidence reviewed; scopes not saved.')
  self.stdout.write('Report: '+str(output));self.stdout.write('Preview only. No database records changed.')
