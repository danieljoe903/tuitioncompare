"""Audited, explicit International Law award correction; fees stay pending."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.timezone import now
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from app.scraping.uk.bangor.calculation import fee_error, IDS

CID='C_UK008_18'
OLD_TITLE='LLM International Law'
NEW_TITLE='LLM International Law and Human Rights'
URL='https://www.bangor.ac.uk/courses/postgraduate-taught/international-law-and-human-rights'
OWNER='bangor_law_title_v1'

def snapshot(c,t):
 return {'course':{k:getattr(c,k) for k in ('title','course_url','level','start_month','start_year','duration','location','intake_months','is_active')},'tuition':{'tuition_fee':str(t.tuition_fee),'scholarship':str(t.scholarship),'tuition_deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None,'currency':t.currency,'scholarship_source_id':t.scholarship_source_id}}

class Command(BaseCommand):
 help='Preview/apply an audited International Law title and URL correction; no fee or policy verification.'
 def add_arguments(self,parser):
  parser.add_argument('--apply',action='store_true')
  parser.add_argument('--accept-title-replacement',action='store_true')
 def handle(self,*args,**options):
  if options['apply'] and not options['accept_title_replacement']:
   raise CommandError('Use --accept-title-replacement to accept the explicit International Law title replacement.')
  if CID in IDS:raise CommandError('Course unexpectedly has reviewed fee scope; inspect before correcting the award.')
  report={'university_id':'UK008','course_id':CID,'importer':OWNER,'source_url':URL,'source_review_date':'2026-10-28','source_revalidated_at_runtime':False,'database_changes':False,'fee_status':'pending_exact_intake_mode_and_fee','scholarship_status':'pending','deposit_status':'pending','note':'Course identity correction only. Source reference is from the prior review; this command does not fetch the page. No fixed intake or scholarship amount assigned.'}
  # Write the plan first, then retain the transaction result in this same report.
  folder=Path(settings.BASE_DIR)/'logs'/'bangor'/('law-title-audit-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  path=folder/'reconciliation.json'
  with transaction.atomic():
   try:c=Course.objects.select_for_update().get(course_id=CID,university_id='UK008',is_active=True)
   except Course.DoesNotExist as exc:raise CommandError('Active International Law course not found.') from exc
   if c.title not in (OLD_TITLE,NEW_TITLE):raise CommandError('Stored title differs from reviewed correction.')
   if c.course_url not in ('www.bangor.ac.uk','https://www.bangor.ac.uk','https://www.bangor.ac.uk/',URL):raise CommandError('Existing course URL differs from the reviewed record; inspect it first.')
   if c.level not in ('PG','PGT'):raise CommandError('Stored programme grouping differs from the reviewed record.')
   ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
   if len(ts)!=1:raise CommandError('Expected one international tuition record.')
   t=ts[0];source=TuitionSource.objects.select_for_update().filter(tuition=t).first()
   other=Course.objects.select_for_update().filter(course_id='C_UK008_47',university_id='UK008').first()
   if other is None or not other.is_active:raise CommandError('Expected the second Law record to remain active; review first.')
   report['other_record']={'course_id':other.course_id,'title':other.title,'is_active':other.is_active,'action':'unchanged; duplicate identity unconfirmed'}
   before=snapshot(c,t);c.title=NEW_TITLE;c.course_url=URL;after=snapshot(c,t)
   t.course=c
   if not fee_error(t,source):raise CommandError('Course fee unexpectedly passes verification; stop for review.')
   changed=before!=after
   report.update(before=before,after=after,changed=changed,applied=False)
   path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
   if options['apply'] and changed:
    c.save(update_fields=['title','course_url','updated_at'])
    audit=TuitionUpdateAudit.objects.create(tuition=t,course_identifier=CID,residency='INTL',before={'importer':OWNER,**before},after={'importer':OWNER,'source_url':URL,'fee_status':'pending',**after})
    report.update(database_changes=True,applied=True,audit_id=audit.pk)
  path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  self.stdout.write(f"{CID}: {before['course']['title']} -> {NEW_TITLE}; {'update' if changed else 'unchanged'}")
  self.stdout.write('Course URL: '+URL)
  self.stdout.write('Changed/proposed courses: '+str(int(changed)))
  self.stdout.write('Intake, duration, programme grouping, all tuition rows, scholarship values and deposits preserved. Fee remains unverified.')
  self.stdout.write('C_UK008_47 remains active and unchanged. Existing award/deposit policies unchanged.')
  self.stdout.write('Report: '+str(path))
  self.stdout.write(('Applied with database audit.' if changed else 'Already corrected; no new database changes.') if options['apply'] else 'Preview only. No database records changed.')
