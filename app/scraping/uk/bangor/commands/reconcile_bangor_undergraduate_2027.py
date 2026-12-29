"""Save reviewed route details, preserving unconfirmed tuition and its history."""
import json
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from app.scraping.uk.bangor.calculation import fee_error, IDS
from app.scraping.uk.bangor.commands.preview_bangor_undergraduate_2027 import ROUTES

def clean(obj):
 return json.loads(json.dumps(obj,cls=DjangoJSONEncoder))

class Command(BaseCommand):
 help='Preview/apply reviewed Bangor September 2027 course years and UCAS codes; fees remain unverified.'
 def add_arguments(self,parser):
  parser.add_argument('--apply',action='store_true')
 def handle(self,*args,**options):
  root=Path(settings.BASE_DIR)
  call_command('preview_bangor_undergraduate_2027')
  paths=sorted((root/'logs/bangor').glob('undergraduate-2027-preview-*/preview.json'))
  if not paths:raise CommandError('Preview report missing.')
  report=json.loads(paths[-1].read_text(encoding='utf-8-sig'))
  rows=report.get('items',[])
  if report.get('university_id')!='UK008' or report.get('database_changes') is not False or len(rows)!=15 or {x.get('course_id') for x in rows}!=set(ROUTES) or any(x.get('blockers') for x in rows):raise CommandError('Unexpected or blocked preview; no changes applied.')
  if set(ROUTES)&set(IDS):raise CommandError('A candidate unexpectedly entered the reviewed fee scope; investigate before continuing.')
  result={'university_id':'UK008','preview':str(paths[-1]),'database_changes':False,'items':[]}
  with transaction.atomic():
   plans=[]
   for row in rows:
    cid=row['course_id']; title,code,years,url=ROUTES[cid]
    try:c=Course.objects.select_for_update().get(course_id=cid,university_id='UK008',is_active=True)
    except Course.DoesNotExist as exc:raise CommandError(cid+': active course not found.') from exc
    b=row['before']
    for k,v in b.items():
     if getattr(c,k)!=v:raise CommandError(cid+': course changed after preview; retry.')
    ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
    if len(ts)!=1:raise CommandError(cid+': expected one international tuition row.')
    t=ts[0]
    old=row['international_tuition_rows'][0]
    if (str(t.tuition_fee)!=old['fee'] or str(t.scholarship)!=old['scholarship'] or t.currency!=old['currency'] or (str(t.tuition_deposit) if t.tuition_deposit is not None else None)!=old['deposit']):raise CommandError(cid+': tuition changed after preview; retry.')
    if c.level!='UG' or c.start_month!='September' or c.start_year not in (2026,2027):raise CommandError(cid+': unexpected level or intake; review separately.')
    if c.ucas_cao_code not in ('',code):raise CommandError(cid+': existing UCAS code differs; review separately.')
    source=TuitionSource.objects.select_for_update().filter(tuition=t).first()
    before={'course':{'start_year':c.start_year,'ucas_cao_code':c.ucas_cao_code},'tuition_fee':str(t.tuition_fee),'scholarship':str(t.scholarship),'tuition_deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None}
    after={**before,'course':{'start_year':2027,'ucas_cao_code':code}}
    c.start_year=2027;c.ucas_cao_code=code
    if not fee_error(t,source):raise CommandError(cid+': fee unexpectedly passes verification; no changes applied.')
    changed=before['course']!=after['course'];plans.append((c,t,before,after,changed))
    result['items'].append({'course_id':cid,'changed':changed,'before':before,'after':after,'reviewed_source':url,'fee_verification':'pending'})
    self.stdout.write(f"{cid}: {before['course']['start_year']} -> 2027; UCAS {before['course']['ucas_cao_code'] or '(blank)'} -> {code}; {'update' if changed else 'unchanged'}; fee remains unconfirmed")
   if options['apply']:
    for c,t,before,after,changed in plans:
     if changed:
      c.save(update_fields=['start_year','ucas_cao_code','updated_at'])
      TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.course_id,residency='INTL',before=clean(before),after=clean(after))
    result['database_changes']=any(x[-1] for x in plans)
  folder=root/'logs/bangor'/('undergraduate-2027-update-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  path=folder/'reconciliation.json';path.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
  self.stdout.write('Course changes: '+str(sum(x[-1] for x in plans)))
  self.stdout.write('2027 tuition, scholarship and deposit remain unconfirmed; existing numeric values and fee evidence preserved.')
  self.stdout.write('Source references are from the earlier review and were not re-fetched. Report: '+str(path))
  self.stdout.write('Applied.' if options['apply'] else 'Preview only. No database records changed.')
