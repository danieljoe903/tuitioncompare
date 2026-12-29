"""Read-only URL proposals for three Bangor course records; monetary values pending."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now

SPECS={
 'C_UK008_17':{'title':'MSc Environmental Forestry','url':'https://www.bangor.ac.uk/courses/postgraduate-taught/environmental-forestry-msc','published_duration':'1 year full-time; 2 or 3 years part-time','provisional_mapping':'Campus route candidate; stored one-year duration and campus location support investigation, but do not independently confirm mode.','followup':'Confirm exact current intake, campus study mode and applicable international fee. Do not apply the separate distance-learning fee.'},
 'C_UK008_20':{'title':'MA Education Studies','url':'https://www.bangor.ac.uk/courses/postgraduate-taught/education-studies-full-time-ma','published_duration':'12 months full-time','provisional_mapping':'Standard full-time route candidate without placement; stored one-year duration and placement=False are supporting leads only.','followup':'Confirm intended 12-month route, current intake and applicable fee. Keep separate from the 15-month placement route.'},
 'C_UK008_40':{'title':'MSc Public Health and Health Promotion','url':'https://www.bangor.ac.uk/courses/postgraduate-taught/public-health-and-health-promotion-msc','published_duration':'1 year full-time; course text also describes a two-year option, and a separate three-year part-time route exists','provisional_mapping':'Exact title/award page candidate; stored January start is not confirmation of a current January intake.','followup':'Confirm current January recruitment, exact mode and fee year/basis. The stored GBP 19,008 is not verified for this campus/intake record.'},
}
class Command(BaseCommand):
 help='Preview URLs and final-audit follow-up reasons for three mode-sensitive Bangor courses; no database writes.'
 def handle(self,*args,**options):
  root=Path(settings.BASE_DIR)
  call_command('inspect_bangor_mode_three')
  paths=sorted((root/'logs/bangor').glob('mode-three-inspection-*/inspection.json'))
  if not paths:raise CommandError('Fresh mode inspection report missing.')
  data=json.loads(paths[-1].read_text(encoding='utf-8-sig'))
  if data.get('university_id')!='UK008' or data.get('database_changes') is not False:raise CommandError('Unexpected inspection report.')
  rows=data.get('items',[])
  if len(rows)!=3 or {r.get('course_id') for r in rows}!=set(SPECS):raise CommandError('Expected all three course records.')
  report={'university_id':'UK008','generated_at':now().isoformat(),'database_changes':False,'mappings_approved':False,'inspection_path':str(paths[-1]),'source_review_date':'2026-10-28','source_revalidated_at_runtime':False,'source_note':'Official references carried forward from earlier review. The command inspects current records but does not fetch pages. Revalidate source evidence before importing.','items':[],'audit_followups':[]}
  for r in rows:
   cid=r['course_id'];s=SPECS[cid];issues=list(r.get('issues',[]));c=r.get('stored_course')
   if not c:issues.append('Stored course details unavailable.')
   else:
    if c['title']!=s['title'] or c['level'] not in ('PG','PGT') or not c['is_active']:issues.append('Stored identity, grouping or activity differs from reviewed record.')
    if c['course_url'] not in ('www.bangor.ac.uk','https://www.bangor.ac.uk','https://www.bangor.ac.uk/',s['url']):issues.append('Existing non-generic course URL requires separate mapping review.')
   ts=r.get('tuitions',[]);intl=[t for t in ts if t['residency']=='INTL']
   if len(intl)!=1:issues.append('Expected one international tuition row.')
   item={'course_id':cid,'before':r,'proposed_changes':{},'issues':issues,'reviewed_course_url':s['url'],'published_duration':s['published_duration'],'mapping_note':s['provisional_mapping'],'selected_mode':None,'new_intake':None,'new_duration':None,'academic_year':None,'verified_fee':None,'scholarship_deduction':None,'net_tuition':None,'deposit_amount':None,'followup_reason':s['followup'],'fee_status':'pending','scholarship_status':'pending','deposit_status':'pending'}
   if not issues and c['course_url']!=s['url']:item['proposed_changes']={'course_url':{'before':c['course_url'],'proposed':s['url']}}
   report['items'].append(item)
   report['audit_followups'].append({'course_id':cid,'reason':s['followup'],'include_in_final_bangor_audit':True})
   self.stdout.write(cid+': '+('record_review_required' if issues else 'URL proposal; intake/mode/fee pending'))
   for k,v in item['proposed_changes'].items():self.stdout.write('  PROPOSED '+k+': '+v['before']+' -> '+v['proposed'])
   self.stdout.write('  Published duration: '+s['published_duration'])
   self.stdout.write('  FOLLOW-UP: '+s['followup'])
   for issue in issues:self.stdout.write('  BLOCKED: '+issue)
  folder=root/'logs'/'bangor'/('mode-url-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  path=folder/'preview.json';path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  changes=sum(bool(r['proposed_changes']) for r in report['items']);blocked=sum(bool(r['issues']) for r in report['items'])
  self.stdout.write(f'Courses with URL proposals: {changes}; record-review cases: {blocked}.')
  self.stdout.write('Stored dates, durations and all monetary values preserved. No route mode or fee verified.')
  self.stdout.write('Preview and follow-up reasons saved; no database or frontend changes. Report: '+str(path))
