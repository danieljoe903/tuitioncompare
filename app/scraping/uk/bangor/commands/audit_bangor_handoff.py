"""Read-only DB audit; preserve previous seven entries and export next university."""
import io,json,os
from pathlib import Path
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.timezone import now
from app.models import University
from app.scraping.uk.aub.commands.audit_aub_handoff import export_school
from app.scraping.uk.bangor.handoff import merge_register,merge_json,PRIOR

def encoded(value):return json.dumps(value,cls=DjangoJSONEncoder,ensure_ascii=False,indent=2)
def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.tmp');tmp.write_text(encoded(value),encoding='utf-8');os.replace(tmp,path)
class Command(BaseCommand):
    help='Finalize Bangor as reviewed with outstanding cases; update existing combined Markdown/JSON; export next UK university. No database writes.'
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);base=root/'logs/scraping-progress';md=base/'university_scraping_progress_register.md';jp=base/'university_scraping_progress_register.json'
        if not md.is_file() or not jp.is_file():raise CommandError('Both existing combined Markdown/JSON registers are required; no replacement register is invented.')
        oldmd=md.read_bytes();oldjson=jp.read_bytes()
        try:previous=json.loads(oldjson);text=oldmd.decode('utf-8-sig')
        except (ValueError,UnicodeError) as exc:raise CommandError('Existing register cannot be read; no overwrite.') from exc
        if any(uid not in previous.get('universities',{}) for uid in PRIOR):raise CommandError('Previous seven university entries are missing; no overwrite.')
        # Existing reconciliation reads current DB state and preserves every saved follow-up.
        old_reports=set((root/'logs/bangor').glob('overall-review-reconciliation-*/reconciliation.json'))
        output=io.StringIO();call_command('reconcile_bangor_review_list',stdout=output)
        new_reports=set((root/'logs/bangor').glob('overall-review-reconciliation-*/reconciliation.json'))-old_reports
        if len(new_reports)!=1:raise CommandError('Cannot identify fresh reconciliation; combined register unchanged.')
        reconciliation_path=new_reports.pop();current=json.loads(reconciliation_path.read_text(encoding='utf-8'));s=current['summary'];rows=current['records']
        expected={'total_course_records':80,'active_courses':79,'inactive_courses':1,'verified_international_fees':21,'international_restricted_courses':1,'outstanding_active_fee_reviews':57,'verified_fee_courses_with_conditional_award_scope':21,'verified_fee_courses_with_offer_letter_deposit_scope':21,'verified_fee_courses_with_duration_followup':3,'confirmed_applicant_awards_inferred':0}
        errors=[key+': expected '+str(value)+', found '+str(s.get(key)) for key,value in expected.items() if s.get(key)!=value]
        if s.get('verified_fee_years')!={'2026/27':21} or s.get('verified_fee_bases')!={'annual_tuition':21}:errors.append('Verified fee year/basis differs from accepted result.')
        if current.get('warnings'):errors.extend(current['warnings'])
        pending=[r for r in rows if r['status']=='review_required']
        if len(rows)!=80 or len({r['course_id'] for r in rows})!=80 or len(pending)!=57 or any(not r.get('reason') for r in pending):errors.append('Incomplete per-course reasons or inventory.')
        generated=now();folder=base/('bangor-handoff-'+generated.strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        identity_path=root/'data/universities/uk/bangor/identity-routes-20261029/identity_route_review.json'
        if not identity_path.is_file():raise CommandError('Included 13-case identity review is missing; combined register unchanged.')
        identity=json.loads(identity_path.read_text(encoding='utf-8'))
        if identity.get('records_reviewed')!=13 or identity.get('approved_current_route_mappings')!=0:raise CommandError('Unexpected identity-review inventory.')
        reviewed=set(previous['universities'])|{'UK008'}
        nxt=University.objects.filter(country='UK').exclude(university_id__in=reviewed).order_by('university_id').first()
        snapshot=export_school('UK008');next_data=export_school(nxt.university_id) if nxt else None
        report=dict(owner='bangor_final_handoff_v2',university_id='UK008',university_name='Bangor University',generated_at=generated.isoformat(),audit_timestamp=generated.timestamp(),status='reviewed_with_outstanding_cases',database_changes=False,sources_revalidated=False,summary=s,records=rows,identity_review=identity,reconciliation_path=str(reconciliation_path),source_review_note='Saved-data final audit. Current sources are not freshly fetched by this command. Earlier captures, reviewed-source discrepancies and all unresolved reasons remain evidence; absent evidence is not closure proof.',user_reported_validation={'synthetic_api_scenarios_passed':147,'verified_courses_tested':21,'real_applicant_awards_independently_verified':False,'repeat_import_zero_changes':True,'rerun_by_handoff_command':False},next_university_id=nxt.university_id if nxt else None,next_university_name=nxt.name if nxt else '',audit_path=str(folder/'bangor-final-audit.json'),anomalies=errors)
        write_json(folder/'bangor-final-audit.json',report);write_json(folder/'bangor-database-snapshot.json',snapshot)
        write_json(folder/'outstanding-57-reviews.json',pending);write_json(folder/'identity-13-confirmations.json',identity)
        if next_data:write_json(folder/'next-uk-university-export.json',next_data)
        (folder/'previous-progress-register.md').write_bytes(oldmd);(folder/'previous-progress-register.json').write_bytes(oldjson)
        if errors:raise CommandError('Audit saved but combined register unchanged: '+'; '.join(errors))
        try:merged=merge_register(text,report);combined=merge_json(previous,report)
        except ValueError as exc:raise CommandError(str(exc)) from exc
        (folder/'bangor-final-audit.md').write_text(merged[merged.index('<!-- university-audit:UK008:final:start -->'):],encoding='utf-8')
        if md.read_bytes()!=oldmd or jp.read_bytes()!=oldjson:raise CommandError('Register changed during audit; rerun without overwriting newer work.')
        mdtemp=md.with_name(md.name+'.tmp');jtemp=jp.with_name(jp.name+'.tmp');mdtemp.write_text(merged,encoding='utf-8');jtemp.write_text(encoded(combined),encoding='utf-8')
        os.replace(mdtemp,md)
        try:os.replace(jtemp,jp)
        except OSError:md.write_bytes(oldmd);raise
        write_json(root/'data/universities/progress/bangor_latest_handoff.json',report)
        self.stdout.write(json.dumps(s,indent=2));self.stdout.write('Bangor audit: '+report['audit_path'])
        self.stdout.write('Existing combined Markdown/JSON updated; previous seven university entries preserved.')
        self.stdout.write('Reviewed with outstanding cases: 21 verified fees, 57 pending, 1 international-restricted, 1 retired duplicate. No database writes.')
        if nxt:self.stdout.write('Next university: '+nxt.university_id+' '+nxt.name+'; courses: '+str(len(next_data['courses']))+'; export: '+str(folder/'next-uk-university-export.json'))
