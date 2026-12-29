"""Saved-data audit and existing-register merge; no database writes."""
import contextlib,io,json,os
from collections import Counter
from pathlib import Path
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.timezone import now
from app.models import University,TuitionSource
from app.scraping.uk.aub.commands.audit_aub_handoff import export_school
from app.scraping.uk.bath_spa.handoff import PRIOR,merge_json,merge_register,section

def encoded(x):return json.dumps(x,cls=DjangoJSONEncoder,ensure_ascii=False,indent=2)
def write_json(path,x):path.write_text(encoded(x),encoding='utf-8')
class Command(BaseCommand):
    help='Audit Bath Spa as reviewed with outstanding cases; preserve existing combined registers and export next UK university. No DB writes.'
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);base=root/'logs/scraping-progress';md=base/'university_scraping_progress_register.md';jp=base/'university_scraping_progress_register.json'
        if not md.is_file() or not jp.is_file():raise CommandError('Both existing combined Markdown/JSON registers are required. No replacement register is invented.')
        oldmd=md.read_bytes();oldjson=jp.read_bytes()
        try:previous=json.loads(oldjson);text=oldmd.decode('utf-8-sig')
        except (ValueError,UnicodeError) as exc:raise CommandError('Existing combined register cannot be read; no overwrite.') from exc
        if any(uid not in previous.get('universities',{}) for uid in PRIOR):raise CommandError('Previous eight universities, including Bangor, must be present. No overwrite.')
        if any(uid not in text for uid in PRIOR):raise CommandError('Previous eight Markdown entries/identifiers missing; no overwrite.')
        tests=root/'scripts/universities/uk/bath_spa/test_product.py'
        if not tests.is_file():raise CommandError('Product Design API test script missing.')
        validation=io.StringIO()
        try:
            with contextlib.redirect_stdout(validation):exec(compile(tests.read_text(encoding='utf-8'),str(tests),'exec'),{'__name__':'bath_spa_handoff_validation'})
        except Exception as exc:raise CommandError('API validation failed; combined register unchanged: '+str(exc)) from exc
        if 'Passed 675 read-only synthetic API scenarios' not in validation.getvalue():raise CommandError('Unexpected regression result; combined register unchanged.')
        before=set((root/'logs/bath_spa').glob('overall-review-reconciliation-*/reconciliation.json'));output=io.StringIO();call_command('reconcile_bath_spa_review_list',stdout=output)
        fresh=set((root/'logs/bath_spa').glob('overall-review-reconciliation-*/reconciliation.json'))-before
        if len(fresh)!=1:raise CommandError('Cannot identify fresh reconciliation; combined register unchanged.')
        reconciliation=fresh.pop();current=json.loads(reconciliation.read_text(encoding='utf-8'));s=current['summary'];rows=current['records']
        expected={'total_course_records':108,'active_courses':108,'inactive_courses':0,'verified_international_fees':63,'outstanding_active_fee_reviews':45,'known_closed_september_2027_intake_records':3,'confirmed_applicant_awards_inferred':0,'verified_fee_courses_with_reviewed_scholarship_scope':57,'verified_fee_courses_with_individual_deposit_information_all_years':57,'verified_fee_courses_with_conditional_iro_scope':56,'numeric_deposit_quotes_inferred':0}
        errors=[k+': expected '+str(v)+', found '+str(s.get(k)) for k,v in expected.items() if s.get(k)!=v]
        if s.get('verified_fee_years')!={'2027/28':62,'2026/27':1} or s.get('verified_fee_bases')!={'annual_tuition':63}:errors.append('Verified fee year/basis differs.')
        plan=json.loads((root/'data/universities/uk/bath_spa/product_plan.json').read_text(encoding='utf-8'));reviews=plan['pending'];byid={r['course_id']:r for r in reviews};pending=[r for r in rows if r['status']=='review_required']
        if len(rows)!=108 or len({r['course_id'] for r in rows})!=108 or len(pending)!=45 or set(byid)!={r['course_id'] for r in pending}:errors.append('Pending inventory differs from reviewed 45.')
        if any(not r.get('reason') or not r.get('next_action') or not r.get('evidence_urls') for r in reviews):errors.append('Incomplete per-course evidence/reasons.')
        groups=dict(Counter(r['handoff_group'] for r in reviews));generated=now();folder=base/('bath-spa-handoff-'+generated.strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        snapshot=export_school('UK009');reviewed=set(previous['universities'])|{'UK009'};nxt=University.objects.filter(country='UK').exclude(university_id__in=reviewed).order_by('university_id').first();nextdata=export_school(nxt.pk) if nxt else None
        followups=[]
        for p in sorted((root/'logs/bath_spa/audit-followups').glob('*')):
            if p.is_file() and p.suffix in {'.md','.json'}:
                raw=p.read_text(encoding='utf-8-sig');followups.append({'path':str(p.relative_to(root)),'content':json.loads(raw) if p.suffix=='.json' else raw})
        sources=list(TuitionSource.objects.filter(tuition__course__university_id='UK009').order_by('tuition__course_id').values())
        frontend={'questions_location':'scholarship_page','comparison_fields':['verified_gross_tuition','confirmed_matching_scholarship','net_tuition','verified_deposit_or_confirmation_guidance'],'net_rule':'Gross tuition minus confirmed applicable tuition scholarship; no unconfirmed deduction.','deposit_rule':'Unknown is not zero; deposit is credited against tuition, not an additional fee or second net deduction.','general_deposit_information':'Published GBP 3,000 minimum potentially up to full tuition is not every applicant’s amount and does not verify September 2027 deadlines.','x100_and_online_leadership_messages':['Scholarship applicability awaiting confirmation.','Confirm deposit amount and deadline with Bath Spa.'],'x100_restriction':'Visa sponsorship unavailable; existing right to study in UK required. Not a universal Non-UK exclusion.','scheduler':'Implement only after UK university reviews complete.'}
        report=dict(owner='bath_spa_final_handoff_v1',university_id='UK009',university_name='Bath Spa University',status='reviewed_with_outstanding_cases',generated_at=generated.isoformat(),audit_timestamp=generated.timestamp(),audit_path=str(folder/'bath-spa-final-audit.json'),database_changes=False,sources_revalidated=False,summary=s,records=rows,outstanding_cases=reviews,pending_groups=groups,tuition_provenance=sources,saved_audit_followups=followups,frontend_requirements=frontend,validation={'synthetic_api_scenarios_passed':675,'verified_courses_tested':63,'rerun_by_handoff_command':True,'real_applicant_awards_independently_verified':False,'repeat_import_zero_changes_user_reported':True},reconciliation_path=str(reconciliation),source_review_note='Saved-data final audit, not a new live-source check. Prior evidence captures, pending reasons and source conflicts remain authoritative within their recorded scope. Product Design capture fallback is recorded in tuition provenance. Reopen when new evidence is available.',next_university_id=nxt.pk if nxt else None,next_university_name=nxt.name if nxt else '',anomalies=errors)
        write_json(folder/'bath-spa-final-audit.json',report);write_json(folder/'bath-spa-database-snapshot.json',snapshot);write_json(folder/'outstanding-45-reviews.json',reviews);(folder/'synthetic-api-validation.txt').write_text(validation.getvalue(),encoding='utf-8');(folder/'previous-progress-register.md').write_bytes(oldmd);(folder/'previous-progress-register.json').write_bytes(oldjson)
        if nextdata:write_json(folder/'next-uk-university-export.json',nextdata)
        if errors:raise CommandError('Audit saved but combined register unchanged: '+'; '.join(errors))
        try:combined=merge_json(previous,report);merged=merge_register(text,report,len(combined['universities']))
        except ValueError as exc:raise CommandError(str(exc)) from exc
        (folder/'bath-spa-final-audit.md').write_text(section(report)+'\n',encoding='utf-8')
        if md.read_bytes()!=oldmd or jp.read_bytes()!=oldjson:raise CommandError('Register changed during audit; no overwrite. Rerun against current files.')
        mt=md.with_name(md.name+'.bath-spa.tmp');jt=jp.with_name(jp.name+'.bath-spa.tmp');mt.write_text(merged,encoding='utf-8');jt.write_text(encoded(combined),encoding='utf-8');os.replace(mt,md)
        try:os.replace(jt,jp)
        except OSError:md.write_bytes(oldmd);raise
        latest=root/'data/universities/progress/bath_spa_latest_handoff.json';latest.parent.mkdir(parents=True,exist_ok=True);write_json(latest,report)
        self.stdout.write(json.dumps(s,indent=2));self.stdout.write('Bath Spa audit: '+report['audit_path']);self.stdout.write('Existing combined Markdown/JSON updated; all other university entries preserved, including the previous eight.');self.stdout.write('Reviewed with outstanding cases: 63 verified fees, 45 unresolved. 675 synthetic API scenarios passed. No database writes.')
        if nxt:self.stdout.write('Next university: '+str(nxt.pk)+' '+nxt.name+'; courses: '+str(len(nextdata['courses']))+'; export: '+str(folder/'next-uk-university-export.json'))
