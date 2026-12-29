"""Explicit, read-only replacement/retirement proposal; duplicate status unproven."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now

CANON='C_UK008_18'
OTHER='C_UK008_47'
TITLE='LLM International Law and Human Rights'
URL='https://www.bangor.ac.uk/courses/postgraduate-taught/international-law-and-human-rights'

class Command(BaseCommand):
 help='Preview a proposed canonical LLM replacement and a conditional retirement; no database writes.'
 def handle(self,*args,**options):
  root=Path(settings.BASE_DIR)
  call_command('inspect_bangor_law_pair')
  files=sorted((root/'logs/bangor').glob('law-pair-inspection-*/inspection.json'))
  if not files:raise CommandError('Fresh pair inspection report missing.')
  data=json.loads(files[-1].read_text(encoding='utf-8-sig'))
  if data.get('university_id')!='UK008' or data.get('database_changes') is not False or data.get('issues'):raise CommandError('Pair inspection has issues; review before proposing a change.')
  rows={r['course_id']:r for r in data.get('courses',[])}
  if set(rows)!={CANON,OTHER}:raise CommandError('Expected two inspected LLM records.')
  a,b=rows[CANON],rows[OTHER];issues=[]
  expected={CANON:'LLM International Law',OTHER:'LLM International Criminal Law and Human Rights'}
  for cid,r in rows.items():
   c=r['course']
   if c['title']!=expected[cid] or not c['is_active']:issues.append(cid+': stored title or activity differs from reviewed pair.')
   if len(r['international_tuitions'])!=1:issues.append(cid+': expected one international tuition row.')
   if r['explicit_scholarship_rule_links'] or r['explicit_deposit_policy_links']:issues.append(cid+': explicit rule/policy links require review.')
   for link in r['related_counts']:
    if link.get('inspection_error') or (link.get('count') and link.get('model')!='app.Tuition'):issues.append(cid+': additional relationships require review: '+str(link))
  different={k:{CANON:a['course'][k],OTHER:b['course'][k]} for k in ('level','start_month','start_year','duration','location','intake_months','work_placement') if a['course'][k]!=b['course'][k]}
  if different:issues.append('Stored route/intake fields differ; investigate distinct courses.')
  report={'university_id':'UK008','generated_at':now().isoformat(),'database_changes':False,'mappings_approved':False,'duplicate_confirmed':False,'inspection_path':str(files[-1]),'blocking_issues':issues,'stored_route_differences':different,
   'proposal':{'canonical_course_id':CANON,'canonical_choice_reason':'Use the earlier course identifier as an administrative proposal only; this is not evidence of original course identity. Both inspected records currently have tuition links only.',
    'canonical_changes':{'title':{'before':a['course']['title'],'proposed':TITLE},'course_url':{'before':a['course']['course_url'],'proposed':URL}},
    'other_course_id':OTHER,'conditional_retirement':{'is_active':{'before':b['course']['is_active'],'proposed':False},'canonical_course_id':CANON,'requires_explicit_duplicate_acceptance':True},
    'requires_explicit_replacement_acceptance':True,'preserve_all_tuition_rows_and_history':True,'intake_change':None,'duration_change':None,'fee_change':None,'scholarship_deduction':None,'deposit_amount':None},
   'source_note':'Shared advertised title differs from both stored titles. A common candidate and matching stored values do not establish duplicate identity. Review references come from the earlier official-page check; pages were not re-fetched.',
   'source_url':URL,'source_review_date':'2026-10-28','source_revalidated_at_runtime':False,
   'fee_status':'pending_current_route_intake_mode_and_fee','scholarship_status':'pending','deposit_status':'pending',
   'alternatives':['Keep both active and pending if duplicate identity cannot be accepted.','Accept only the explicit canonical title/URL replacement, leaving the second record unresolved.'],
   'scope_warning':'This proposal does not add either record to verified fee, scholarship or deposit scope.'}
  folder=root/'logs/bangor'/('law-reconciliation-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True,exist_ok=True)
  path=folder/'preview.json';path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  self.stdout.write(CANON+': PROPOSED canonical title -> '+TITLE)
  self.stdout.write('  PROPOSED URL -> '+URL)
  self.stdout.write(OTHER+': CONDITIONAL retirement proposal only; duplicate identity not established.')
  for issue in issues:self.stdout.write('BLOCKED: '+issue)
  self.stdout.write('All tuition rows and history retained. No new intake, fee, scholarship deduction or deposit proposed.')
  self.stdout.write('Preview only. No database records changed. Report: '+str(path))
