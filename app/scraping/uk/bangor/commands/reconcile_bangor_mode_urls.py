"""Audited URL/code corrections for three Bangor records; no fee approval."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.timezone import now
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from app.scraping.uk.bangor.calculation import IDS, fee_error
from app.scraping.uk.bangor.commands.preview_bangor_mode_urls import SPECS as ROUTES

def norm(value):return " ".join(str(value).casefold().split())

OWNER='bangor_mode_urls_v1'

def snapshot(c,t):
 return {'course':{k:getattr(c,k) for k in ('title','course_url','ucas_cao_code','level','start_month','start_year','duration','location','intake_months','is_active')},'tuition':{'tuition_fee':str(t.tuition_fee),'scholarship':str(t.scholarship),'tuition_deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None,'currency':t.currency,'scholarship_source_id':t.scholarship_source_id}}

class Command(BaseCommand):
 help='Preview/apply audited Bangor Forestry/Education/Public Health URL-only corrections; no mode or fee selection.'
 def add_arguments(self,parser):parser.add_argument('--apply',action='store_true')
 def handle(self,*args,**options):
  if set(ROUTES)!={'C_UK008_17','C_UK008_20','C_UK008_40'}:raise CommandError('Unexpected mode-review scope.')
  if set(ROUTES)&set(IDS):raise CommandError('One of these courses has entered reviewed fee scope; review before updating.')
  root=Path(settings.BASE_DIR);folder=root/'logs'/'bangor'/('mode-urls-audit-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True);path=folder/'reconciliation.json'
  report={'university_id':'UK008','importer':OWNER,'database_changes':False,'source_review_date':'2026-10-28','source_revalidated_at_runtime':False,'note':'URL corrections only; references carried forward from earlier review. No source pages fetched. Intake, duration and amounts remain unverified.','items':[]}
  with transaction.atomic():
   plans=[]
   for cid,spec in sorted(ROUTES.items()):
    try:c=Course.objects.select_for_update().get(course_id=cid,university_id='UK008',is_active=True)
    except Course.DoesNotExist as exc:raise CommandError(cid+': expected active Bangor record.') from exc
    if norm(c.title)!=norm(spec['title']):raise CommandError(cid+': title differs from reviewed record.')
    if c.level not in ('PG','PGT'):raise CommandError(cid+': grouping differs from reviewed record.')
    if c.course_url not in ('www.bangor.ac.uk','https://www.bangor.ac.uk','https://www.bangor.ac.uk/',spec['url']):raise CommandError(cid+': unexpected existing URL; inspect before overriding.')
    code=None
    if code and c.ucas_cao_code not in ('',code):raise CommandError(cid+': conflicting existing UCAS code.')
    ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
    if len(ts)!=1:raise CommandError(cid+': expected one international tuition row.')
    t=ts[0];source=TuitionSource.objects.select_for_update().filter(tuition=t).first()
    before=snapshot(c,t);c.course_url=spec['url']
    if code:c.ucas_cao_code=code
    t.course=c
    if not fee_error(t,source):raise CommandError(cid+': fee unexpectedly passes verification.')
    after=snapshot(c,t);changed=before!=after
    plans.append((c,t,before,after,changed))
    report['items'].append({'course_id':cid,'changed':changed,'before':before,'after':after,'source_url':spec['url'],'fee_status':'pending','scholarship_status':'pending','deposit_status':'pending','followup_reason':spec['followup'],'published_duration_evidence':spec['published_duration'],'selected_mode':None})
   # Save the full pre-apply plan before any writes. Database audit is atomic.
   path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
   if options['apply']:
    for index,(c,t,before,after,changed) in enumerate(plans):
     if not changed:continue
     c.save(update_fields=['course_url','updated_at'])
     audit=TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.course_id,residency='INTL',before={'importer':OWNER,**before},after={'importer':OWNER,'source_url':c.course_url,'fee_status':'pending','followup_reason':ROUTES[c.course_id]['followup'],'published_duration_evidence':ROUTES[c.course_id]['published_duration'],'selected_mode':None,**after})
     report['items'][index]['audit_id']=audit.pk
    report['database_changes']=any(p[-1] for p in plans)
  path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  for item in report['items']:
   self.stdout.write(item['course_id']+': '+('update' if item['changed'] else 'unchanged'))
   for field in ('course_url','ucas_cao_code'):
    a=item['before']['course'][field];b=item['after']['course'][field]
    if a!=b:self.stdout.write(f'  {field}: {a or "(blank)"} -> {b}')
  self.stdout.write('Changed/proposed courses: '+str(sum(p[-1] for p in plans)))
  self.stdout.write('Intakes, durations, levels, all tuition rows and scholarship/deposit policies preserved. Fees remain unverified.')
  self.stdout.write('Report: '+str(path))
  self.stdout.write('Applied with database audit.' if options['apply'] else 'Preview only. No database records changed.')
