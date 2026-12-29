"""Report-only Law fee proposal with four retained follow-ups."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now
from app.models import Course
OWNER='bangor_law_next_preview_v1'
RECORDS=[{'course_id': 'C_UK008_18', 'title': 'LLM International Law and Human Rights', 'status': 'january_2027_subject_band_fee_proposal', 'proposed': {'start_month': 'January', 'start_year': 2027, 'academic_year': '2026/27', 'duration': '1 Year', 'study_mode': 'full_time', 'course_url': 'https://www.bangor.ac.uk/courses/postgraduate-taught/international-law-and-human-rights', 'tuition_fee': '19000.00', 'currency': 'GBP', 'fee_basis': 'annual_tuition'}, 'published_duration': '1 year full-time', 'fee_assessment': 'Published January 2027 postgraduate Arts, Humanities, Law & Business band; not an individual course quotation.', 'source_discrepancy': 'Individual page heading retains September 2026 & January 2025/26. Official January intake list and catalogue results explicitly support January 2027. Preserve both evidence states.', 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/international-law-and-human-rights', 'https://www.bangor.ac.uk/courses?level_of_study=pgt_course&term=LLM', 'https://www.bangor.ac.uk/international/courses/january-start', 'https://www.bangor.ac.uk/international/fees'], 'reason': 'Intake correction and subject-band fee require reviewed import; no fee or policy scope applied by this preview.'}, {'course_id': 'C_UK008_14', 'title': 'MBA International Business', 'status': 'followup_retained', 'proposed': None, 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/international-business-mba'], 'reason': 'Keep the stored September MBA separate from verified January record C_UK008_39. Do not move it into January and create a duplicate. Confirm upcoming September recruitment and applicable fee; no duplicate retirement inferred.'}, {'course_id': 'C_UK008_16', 'title': 'MSc Applied Behaviour Analysis', 'status': 'followup_retained', 'proposed': None, 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/applied-behaviour-analysis-msc'], 'reason': 'Canonical record remains active; duplicate C_UK008_56 retired. Official page still shows September 2026 and variable duration. Confirm forthcoming intake, study mode, mode-specific duration and international fee.'}, {'course_id': 'C_UK008_22', 'title': 'MSc Marine Biology', 'status': 'followup_retained', 'proposed': None, 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/marine-biology-msc'], 'reason': 'Exact one-year full-time MSc is established, but page still shows September 2026. Confirm forthcoming recruiting intake and corresponding international fee; do not roll forward the old fee.'}, {'course_id': 'C_UK008_42', 'title': 'MSc Clinical and Health Psychology', 'status': 'followup_retained', 'proposed': None, 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/clinical-and-health-psychology-msc'], 'reason': 'Official page still advertises September 2026, with one year full-time/two years part-time. Confirm forthcoming intake, chosen mode and corresponding international fee.'}]
class Command(BaseCommand):
    help='Preview one January 2027 LLM route and retain four pending course reasons; no DB writes.'
    def handle(self,*args,**options):
        reviewed=[];blocked=[]
        for item in RECORDS:
            c=Course.objects.filter(pk=item['course_id'],university_id='UK008').first()
            if c is None:
                blocked.append({'course_id':item['course_id'],'reason':'Bangor course missing'});continue
            before={k:getattr(c,k) for k in ('title','level','start_month','start_year','duration','location','course_url','is_active')}
            row={**item,'before':before,'reviewed_on':'2026-10-28','sources_revalidated_by_command':False,'scholarship_deduction':None,'deposit_amount':None}
            if item['proposed']:
                if c.title.strip()!=item['title'] or c.level not in ('PG','PGT') or not c.is_active:
                    blocked.append({'course_id':c.pk,'reason':'Accepted LLM identity/active status differs; inspect before import','before':before});continue
                row['before']['international_tuitions']=[{k:str(v) if v is not None else None for k,v in t.items()} for t in c.tuitions.filter(residency='INTL').values('tuition_fee','scholarship','tuition_deposit','currency')]
                row['intake_change_requires_acceptance']=True
                row['scholarship_followup']='Confirm exact applicant offer-letter award and applicability before deduction; no automatic published amount.'
                row['deposit_followup']='Amount and deadline remain offer-letter specific, subject to CAS/applicant assessment; credited against tuition where applicable.'
            reviewed.append(row)
        proposals=[x for x in reviewed if x['proposed']]
        report={'university_id':'UK008','owner':OWNER,'generated_at':now().isoformat(),'database_changes':False,'mappings_approved':False,'sources_revalidated':False,'records':reviewed,'proposals':proposals,'blocked':blocked,'fee_proposals':len(proposals),'retained_followups':sum(x['proposed'] is None for x in reviewed),'deductions_assigned':0,'numeric_deposits_assigned':0,'audit_instruction':'Include these five findings in final Bangor handoff. Proposal is not an imported verified fee. C_UK008_47 remains active and unchanged; no duplicate retirement approved.'}
        folder=Path(settings.BASE_DIR)/'logs/bangor'/('law-next-preview-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        output=folder/'preview.json';output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        followup=folder.parent/'audit-followups'/(OWNER+'.json');followup.parent.mkdir(parents=True,exist_ok=True);followup.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        for item in reviewed:
            self.stdout.write(item['course_id']+': '+item['status'])
            self.stdout.write('  '+item['reason'])
        self.stdout.write('Fee proposals: %s; retained pending courses: %s; blocked: %s'%(len(proposals),report['retained_followups'],len(blocked)))
        self.stdout.write('LLM proposal: GBP 19,000 annual; January 2027 / 2026/27; one year full-time. Older-heading discrepancy retained.')
        self.stdout.write('Report: '+str(output));self.stdout.write('Final-audit follow-up: '+str(followup))
        self.stdout.write('Preview only. No database, policy scopes or frontend changes; combined register unchanged. Sources reviewed previously, not fetched again.')
        if blocked:raise CommandError('Inspect blocked records before importing.')
