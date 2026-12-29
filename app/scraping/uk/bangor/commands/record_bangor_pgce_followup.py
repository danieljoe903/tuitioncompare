"""Save a pending PGCE case for the future Bangor handoff; no database writes."""
import json
import os
import tempfile
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError

class Command(BaseCommand):
 help='Save the unresolved PGCE route note under logs/bangor/audit-followups; preserve the combined register.'
 def handle(self,*args,**options):
  note={'university_id':'UK008','course_id':'C_UK008_68','status':'pending_route_and_intake','include_in_final_bangor_audit':True,'reviewed_on':'2026-10-28','reason':'Language route unconfirmed: English medium (3D8R) or Welsh medium (3D8S). Confirm the exact route and current intake before assigning a course URL, code or verified fee.','evidence_from_stored_record':'Generic PGCE Primary (with QTS) title, blank UCAS code and generic entry requirements do not establish language medium.','candidate_routes':[{'language':'English','ucas_code':'3D8R','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/pgce-primary-with-qts-3-11-english-medium'},{'language':'Welsh','ucas_code':'3D8S','source_url':'https://www.bangor.ac.uk/courses/postgraduate-taught/pgce-primary-with-qts-3-11-welsh-medium-tar'}],'intake_note':'Reviewed pages identify September 2026; no upcoming intake is inferred.','tuition_status':'unverified_for_current_intake','scholarship_status':'pending','deposit_status':'pending','frontend_work':'deferred_until_scraping_handoff','database_changes':False,'combined_register_updated':False}
  folder=Path(settings.BASE_DIR)/'logs'/'bangor'/'audit-followups';folder.mkdir(parents=True,exist_ok=True);path=folder/'C_UK008_68.json'
  if path.exists():
   try:old=json.loads(path.read_text(encoding='utf-8-sig'))
   except (ValueError,OSError) as exc:raise CommandError('Existing follow-up cannot be read; left untouched.') from exc
   if old!=note:raise CommandError('An existing different follow-up is present; review it before replacing.')
   self.stdout.write('PGCE follow-up already recorded; unchanged.')
  else:
   fd,temp=tempfile.mkstemp(dir=folder,prefix='pgce-followup-',suffix='.tmp')
   try:
    with os.fdopen(fd,'w',encoding='utf-8') as handle:json.dump(note,handle,indent=2,ensure_ascii=False)
    os.replace(temp,path)
   finally:
    if os.path.exists(temp):os.unlink(temp)
   self.stdout.write('PGCE route/intake follow-up saved for inclusion in Bangor final audit.')
  self.stdout.write('Follow-up: '+str(path))
  self.stdout.write('No database or frontend changes. Existing combined progress register unchanged; include this note when generating Bangor handoff.')
