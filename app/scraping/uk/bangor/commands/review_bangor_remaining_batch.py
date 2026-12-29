"""Review all sixty retained cases in a single report; no database writes."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now
from app.models import Course,TuitionSource
from app.scraping.uk.bangor.calculation import fee_error
from app.scraping.uk.bangor.remaining_bulk_plan import TARGET_IDS,REASONS,FEE_PLANS,DETAIL_PLAN
class Command(BaseCommand):
 help='Combined 60-course preview using collected evidence and current DB guard; final audit follow-ups saved.'
 def handle(self,*args,**o):
  records=[];blocked=[];fees={p['course_id']:p for p in FEE_PLANS}
  for cid in TARGET_IDS:
   c=Course.objects.filter(pk=cid,university_id='UK008').first()
   if c is None:blocked.append({'course_id':cid,'reason':'Missing Bangor record'});continue
   ts=list(c.tuitions.filter(residency='INTL'));source=TuitionSource.objects.filter(tuition=ts[0]).first() if len(ts)==1 else None
   verified=bool(c.is_active and len(ts)==1 and fee_error(ts[0],source) is None)
   info=REASONS[cid];item={'course_id':cid,'title':c.title,'is_active':c.is_active,'category':info['category'],'reason':info['reason'],'status':'already_verified' if verified else 'pending_for_handoff','proposed':None,'reviewed_on':'2026-10-28'}
   if cid in fees and not verified:
    f=fees[cid]
    if c.title!=f['title'] or c.level not in ('PG','PGT') or not c.is_active:blocked.append({'course_id':cid,'reason':'Unexpected course identity/level/active state'})
    else:
     item.update(status='supported_fee_proposal',proposed={'course_url':f['course_url'],'start_month':'January','start_year':2027,'duration':'1 Year','study_mode':'full_time','academic_year':'2026/27','fee_basis':'annual_tuition','tuition_fee':f['amount'],'currency':'GBP'},fee_band=f['band'],evidence_note=f['note'],scholarship='Conditional exact offer-letter amount; applicant status and funding facts required.',deposit='Offer-letter amount/deadline, subject to applicant/CAS assessment; credited against tuition.')
   if cid==DETAIL_PLAN['course_id']:
    item['detail_proposal']={k:v for k,v in DETAIL_PLAN.items() if k not in ('course_id','title')};item['status']='course_detail_only_fee_pending'
   item['stored']={k:getattr(c,k) for k in ('course_url','start_month','start_year','duration','level','location')}
   records.append(item)
  summary={'reviewed_records':len(records),'original_batch_size':60,'supported_fee_proposals':sum(x['status']=='supported_fee_proposal' for x in records),'already_verified_in_batch':sum(x['status']=='already_verified' for x in records),'course_detail_only_fee_pending':sum(x['status']=='course_detail_only_fee_pending' for x in records),'other_pending_for_handoff':sum(x['status']=='pending_for_handoff' for x in records),'blocked':len(blocked)}
  report={'university_id':'UK008','owner':'bangor_remaining_bulk_v1','generated_at':now().isoformat(),'database_changes':False,'mappings_approved':False,'sources_revalidated_by_preview':False,'review_basis':'All 60 reconciled using collected evidence and retained review decisions; three course corrections rechecked in the import source capture. This preview does not claim a fresh scrape of all courses.','summary':summary,'records':records,'blocked':blocked}
  folder=Path(settings.BASE_DIR)/'logs/bangor'/('remaining-batch-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);output=folder/'preview.json';output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  f=folder.parent/'audit-followups/bangor_remaining_bulk_v1.json';f.parent.mkdir(parents=True,exist_ok=True);f.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  self.stdout.write(json.dumps(summary,indent=2));self.stdout.write('Report: '+str(output));self.stdout.write('All unresolved reasons retained in: '+str(f));self.stdout.write('No database, frontend or combined-register changes. Fee proposals are not yet imported.')
  if blocked:raise CommandError('Inspect blocked records in the combined report.')
