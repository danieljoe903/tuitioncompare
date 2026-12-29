"""Save an evidence-backed international restriction, preserving course and money."""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
import requests
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from app.scraping.uk.bangor.calculation import fee_error

CID='C_UK008_69'
URL='https://www.bangor.ac.uk/courses/postgraduate-taught/social-work-ma'
KEY='bangor_social_work_international_restriction_v1'
NOTE='Bangor states that MA Social Work does not accept applications from international students. No international tuition comparison, scholarship deduction or deposit estimate is available for this course.'

def clean(value):return json.loads(json.dumps(value,cls=DjangoJSONEncoder))
class Command(BaseCommand):
 help='Preview/apply the Social Work international restriction with source evidence and audit; leave the course active.'
 def add_arguments(self,parser):
  parser.add_argument('--apply',action='store_true')
  parser.add_argument('--source-html',help='Optional locally saved exact Bangor Social Work HTML; otherwise fetch the official page.')
 def handle(self,*args,**o):
  root=Path(settings.BASE_DIR)
  if o.get('source_html'):
   source_path=Path(o['source_html']);source_path=source_path if source_path.is_absolute() else root/source_path
   try:html=source_path.read_bytes()
   except OSError as exc:raise CommandError('Cannot read supplied source HTML.') from exc
   access={'kind':'supplied_saved_html','path':str(source_path),'live_revalidated':False}
  else:
   try:
    response=requests.get(URL,timeout=35,headers={'User-Agent':'Mozilla/5.0 (compatible; UniversityTuitionEvidenceReview/1.0)'})
    response.raise_for_status()
   except requests.RequestException as exc:raise CommandError('Official source fetch failed; no records changed. Use --source-html only with a saved exact Social Work page. '+str(exc)) from exc
   parsed=urlsplit(response.url)
   if parsed.hostname!='www.bangor.ac.uk' or parsed.path.rstrip('/')!='/courses/postgraduate-taught/social-work-ma':raise CommandError('Source redirected away from the exact course page.')
   html=response.content;access={'kind':'official_page','final_url':response.url,'live_revalidated':True}
  soup=BeautifulSoup(html,'html.parser');text=' '.join(soup.stripped_strings)
  h=soup.find('h1');heading=' '.join(h.stripped_strings) if h else ''
  if 'Social Work MA' not in heading:raise CommandError('Exact Social Work MA heading not found; review source.')
  match=re.search(r'We regret that we are unable to accept applications from international students for this course\.',text,re.I)
  if not match:raise CommandError('Explicit international restriction no longer found; no changes applied.')
  statement=' '.join(match.group(0).split());statement_hash=hashlib.sha256(statement.encode('utf-8')).hexdigest()
  folder=root/'logs'/'bangor'/('social-work-restriction-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  (folder/'source.html').write_bytes(html)
  restriction={'restricted':True,'fee_status':'INTL','reason':NOTE,'source_url':URL,'source_statement':statement,'source_statement_sha256':statement_hash}
  report={'university_id':'UK008','course_id':CID,'database_changes':False,'source_access':access,'source_url':URL,'source_html_sha256':hashlib.sha256(html).hexdigest(),'restriction':restriction}
  path=folder/'reconciliation.json'
  with transaction.atomic():
   try:c=Course.objects.select_for_update().get(university_id='UK008',course_id=CID,is_active=True)
   except Course.DoesNotExist as exc:raise CommandError('Expected active Bangor Social Work course.') from exc
   if c.title!='MA Social Work' or c.level not in ('PG','PGT'):raise CommandError('Stored course title/level differs from reviewed Social Work record.')
   ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
   if len(ts)!=1:raise CommandError('Expected one international tuition row.')
   t=ts[0];source=TuitionSource.objects.select_for_update().filter(tuition=t).first()
   raw=dict(source.raw_fees) if source and isinstance(source.raw_fees,dict) else {}
   if source and not isinstance(source.raw_fees,dict):raise CommandError('Saved source metadata is not a dictionary; review first.')
   raw[KEY]=restriction
   fields=('academic_year','source_url','source_course_code','source_course_name','fee_basis','student_contribution','published_total','raw_fees')
   desired={k:getattr(source,k) for k in fields} if source else {'academic_year':f'{c.start_year}/{str(c.start_year+1)[-2:]}','source_url':URL,'source_course_code':c.ucas_cao_code or '', 'source_course_name':c.title,'fee_basis':'unavailable','student_contribution':None,'published_total':None,'raw_fees':{}}
   desired['raw_fees']=raw
   before={'course':{'title':c.title,'course_url':c.course_url,'start_month':c.start_month,'start_year':c.start_year,'duration':c.duration,'level':c.level,'is_active':c.is_active},'tuition':{'amount':str(t.tuition_fee),'scholarship':str(t.scholarship),'deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None,'currency':t.currency},'source':{k:getattr(source,k) for k in fields} if source else None}
   after={**before,'source':desired}
   changed=clean(before)!=clean(after)
   if o['apply']:
    from types import SimpleNamespace
    candidate=SimpleNamespace(**desired);t.course=c
    if fee_error(t,candidate)!=NOTE:raise CommandError('Run the comparison integration before applying the restriction.')
   report.update(changed=changed,before=clean(before),after=clean(after));path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
   if o['apply'] and changed:
    TuitionSource.objects.update_or_create(tuition=t,defaults=desired)
    a=TuitionUpdateAudit.objects.create(tuition=t,course_identifier=CID,residency='INTL',before=clean(before),after={'importer':KEY,**clean(after)})
    report.update(database_changes=True,audit_id=a.pk)
  path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
  self.stdout.write(CID+': international restriction; '+('update' if changed else 'unchanged'))
  self.stdout.write(NOTE)
  self.stdout.write('Course stays active. All tuition rows, numeric amounts and scholarship/deposit policies preserved. Report: '+str(path))
  self.stdout.write('Applied with audit.' if o['apply'] else 'Preview only. No database records changed.')
