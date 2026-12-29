"""BIMM saved-data final audit, guarded register merge and next-school export."""
import contextlib,hashlib,io,json
from collections import Counter
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.timezone import now
from app.models import University,Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bimm.core import comparison_manifest,fee_error,plan as bulk_plan
from app.scraping.uk.bimm.remaining41 import plan as remaining41
from app.scraping.uk.bimm.documentary2027 import plan as three_routes
from app.scraping.uk.bimm.detail_corrections import read_review
from app.scraping.uk.bimm.duplicate_retirement import read_retirement
from app.scraping.uk.bimm.intake_availability import status_for,today_local
from app.scraping.uk.bimm.handoff import PRIOR,merge_json,merge_register,section,write_registers

def encoded(v):return json.dumps(v,cls=DjangoJSONEncoder,ensure_ascii=False,indent=2)
def write_json(path,v):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(encoded(v),encoding='utf-8')
def export_school(uid):
    return {'database_changes':False,'university_id':uid,'university':University.objects.filter(pk=uid).values().get(),'courses':list(Course.objects.filter(university_id=uid).order_by('course_id').values()),'tuitions':list(Tuition.objects.filter(course__university_id=uid).order_by('pk').values()),'sources':list(TuitionSource.objects.filter(tuition__course__university_id=uid).order_by('pk').values()),'tuition_update_audits':list(TuitionUpdateAudit.objects.filter(course_identifier__in=Course.objects.filter(university_id=uid).values('course_id')).order_by('pk').values()),'scholarships':list(Scholarship.objects.filter(university_id=uid).order_by('pk').values()),'scholarship_rules':list(ScholarshipRule.objects.filter(scholarship__university_id=uid).order_by('pk').values()),'deposit_policies':list(DepositPolicy.objects.filter(university_id=uid).order_by('pk').values())}
def run_checks(root):
    outputs=[]
    for name,expected in [('test_three_routes.py',358),('test_remaining41_open_intakes.py',82)]:
        path=root/'scripts/universities/uk/bimm'/name
        if not path.is_file():raise CommandError('Required API validation script missing: '+str(path))
        output=io.StringIO();namespace={'__name__':'bimm_handoff_validation'}
        try:
            with contextlib.redirect_stdout(output):exec(compile(path.read_text(encoding='utf-8-sig'),str(path),'exec'),namespace)
        except Exception as exc:raise CommandError('API validation failed; combined register unchanged: '+str(exc)) from exc
        if namespace.get('calls')!=expected or 'PASS:' not in output.getvalue():raise CommandError('Unexpected '+name+' validation result; combined register unchanged.')
        outputs.append({'script':str(path.relative_to(root)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'calls':expected,'output':output.getvalue()})
    return outputs

class Command(BaseCommand):
    help='Final BIMM saved-data audit; append reviewed-with-outstanding-cases to existing combined registers. No database writes.'
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);base=root/'logs/scraping-progress';md=base/'university_scraping_progress_register.md';jp=base/'university_scraping_progress_register.json'
        if not md.is_file() or not jp.is_file():raise CommandError('Both existing combined Markdown/JSON registers are required. No replacement register is invented.')
        oldmd=md.read_bytes();oldjson=jp.read_bytes()
        try:
            previous=json.loads(oldjson);text=oldmd.decode('utf-8-sig')
            if any(uid not in previous.get('universities',{}) for uid in PRIOR) or any(uid not in text for uid in PRIOR):raise ValueError('Previous nine universities, including Bangor and Bath Spa, must be present.')
            p=remaining41();t=three_routes()
        except (OSError,ValueError,UnicodeError) as exc:raise CommandError(str(exc)) from exc
        initial=export_school('UK010');checks=run_checks(root);specs=comparison_manifest()
        if len(specs)!=55:raise CommandError('Expected 55 reviewed fee scopes; combined register unchanged.')
        courses=list(Course.objects.filter(university_id='UK010').order_by('course_id'))
        if {c.pk for c in courses}!={c['course_id'] for c in bulk_plan()['snapshot']['courses']}:raise CommandError('BIMM inventory changed; combined register unchanged.')
        reasons={r['course_id']:r for r in p['records']};special={r['course_id']:r for r in t['three_route_review'] if not r['fee_import_approved']}
        if len(reasons)!=41 or set(special)!={'C_UK010_46','C_UK010_86'} or set(reasons)&set(special):raise CommandError('Expected complete 41+2 pending reason coverage.')
        verified=[];outstanding=[];restricted=[];inactive=[];allrecords=[]
        for c in courses:
            rows=list(Tuition.objects.filter(course=c,residency='INTL'));src=TuitionSource.objects.filter(tuition=rows[0]).first() if len(rows)==1 else None
            reason=fee_error(rows[0],src) if len(rows)==1 else 'Missing or ambiguous INTL tuition row.'
            base_row={'course_id':c.pk,'title':c.title,'course_url':c.course_url,'location':c.location,'start_year':c.start_year,'start_month':c.start_month,'duration':c.duration,'is_active':c.is_active,'international_tuition_rows':len(rows),'fee_guard_reason':reason}
            if not c.is_active:
                receipt=read_retirement(c,src)
                if not receipt:raise CommandError(c.pk+': inactive row has no valid reviewed retirement receipt.')
                record={**base_row,'status':'retired_duplicate','retirement_receipt':receipt};inactive.append(record)
            elif reason is None:
                spec=specs[c.pk];decision=status_for(c.pk,spec)
                if decision is None:raise CommandError(c.pk+': missing availability decision.')
                record={**base_row,'status':'verified_fee_scope','spec':spec,'availability':decision};verified.append(record)
            else:
                meta=read_review(c,src)
                if meta and meta['details'].get('international_admissions')=='not_accepted':
                    record={**base_row,'status':'international_restricted','restriction_receipt':meta};restricted.append(record)
                elif c.pk in reasons:
                    r=reasons[c.pk];g=p['groups'][r['group']]
                    if any(getattr(c,k)!=v for k,v in r['current_expected_course'].items()):raise CommandError(c.pk+': assessed course fields changed.')
                    record={**base_row,'status':'review_required','classification':r['classification'],'reason':g['finding'],'next_action':r['next_action'],'availability_message':r['registration_message'],'prior_reason_history':r['prior_reason_history'],'evidence_urls':[p['source_observations'][k]['url'] for k in r['source_keys']],'evidence_group':r['group'],'exact_open_intake_confirmed':False};outstanding.append(record)
                elif c.pk in special:
                    r=special[c.pk];record={**base_row,'status':'review_required','classification':r['outcome'],'reason':r['remaining_reason'],'next_action':'Obtain school confirmation for the exact September 2027 fee year.' if c.pk=='C_UK010_46' else 'Obtain school confirmation of the exact September 2027 visa eligibility scope before activating an international quote.','availability_message':r['message'],'evidence_urls':r['source_urls'],'exact_open_intake_confirmed':'applications_advertised_eligibility_or_fee_scope_pending','review_detail':r};outstanding.append(record)
                else:raise CommandError(c.pk+': outstanding case has no reviewed reason; no register update.')
            allrecords.append(record)
        expected={'total_course_records':102,'active_courses':100,'inactive_courses':2,'retired_duplicate_courses':2,'verified_international_fees':55,'international_restricted_courses':2,'outstanding_active_fee_reviews':43}
        summary={'total_course_records':len(courses),'active_courses':sum(c.is_active for c in courses),'inactive_courses':len(inactive),'retired_duplicate_courses':len(inactive),'verified_international_fees':len(verified),'international_restricted_courses':len(restricted),'outstanding_active_fee_reviews':len(outstanding),'eligible_for_current_comparison':sum(r['availability']['eligible_for_current_comparison'] for r in verified),'verified_intake_unavailable_or_needs_recheck':sum(not r['availability']['eligible_for_current_comparison'] for r in verified),'verified_fee_years':dict(Counter(r['spec']['academic_year'] for r in verified)),'verified_fee_bases':dict(Counter(r['spec']['fee_basis'] for r in verified)),'verified_delivery_countries':dict(Counter(r['spec']['delivery_country'] for r in verified)),'effective_intake_status_counts':dict(Counter(r['availability']['status'] for r in verified)),'confirmed_applicant_awards_inferred':0,'numeric_deposit_quotes_inferred':0,'database_changes':False,'status':'reviewed_with_outstanding_cases'}
        if any(summary.get(k)!=v for k,v in expected.items()):raise CommandError('BIMM final inventory differs from reviewed 55/43/2/2; register unchanged.')
        if {r['course_id'] for r in outstanding}!=set(reasons)|set(special) or {r['course_id'] for r in verified}!=set(specs):raise CommandError('Final per-course partition mismatch.')
        if summary['verified_fee_years']!={'2026/27':33,'2027/28':22} or summary['verified_fee_bases']!={'annual_tuition':48,'full_time_course_fee':7} or summary['verified_delivery_countries']!={'UK':52,'DE':3}:raise CommandError('Verified fee year/basis/country partition changed.')
        if export_school('UK010')!=initial:raise CommandError('BIMM database changed during audit; combined register unchanged. Rerun.')
        generated=now();folder=base/('bimm-handoff-'+generated.strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        nxt=University.objects.filter(country='UK').exclude(university_id__in=set(previous['universities'])|{'UK010'}).order_by('university_id').first()
        saved_funding=[]
        for path in sorted((root/'data/universities/uk/bimm').glob('*.json')):
            if any(k in path.name for k in ['funding','scholarship','intake53','w410_import','three_routes','remaining41']):
                raw=path.read_bytes();saved_funding.append({'path':str(path.relative_to(root)),'sha256':hashlib.sha256(raw).hexdigest(),'data':json.loads(raw.decode('utf-8-sig'))})
        evidence_methods=Counter()
        for source in initial['sources']:
            raw=source['raw_fees']
            if isinstance(raw,dict):
                for receipt in raw.get('evidence',{}).values():
                    if isinstance(receipt,dict):evidence_methods[receipt.get('method','unspecified')]+=1
        report={'owner':'bimm_final_handoff_v1','university_id':'UK010','university_name':initial['university']['name'],'status':'reviewed_with_outstanding_cases','generated_at':generated.isoformat(),'audit_timestamp':generated.timestamp(),'audit_path':str(folder/'bimm-final-audit.json'),'database_changes':False,'sources_revalidated':False,'summary':summary,'records':allrecords,'outstanding_cases':outstanding,'pending_groups':dict(Counter(r['classification'] for r in outstanding)),'international_restricted':restricted,'retired_duplicates':inactive,'verified_fee_scopes':verified,'tuition_provenance':initial['sources'],'saved_funding_and_availability_evidence':saved_funding,'remaining41_assessment':p,'three_route_assessment':t['three_route_review'],'source_evidence_methods':dict(evidence_methods),'validation':{'real_endpoint_synthetic_scenario_calls':sum(c['calls'] for c in checks),'scripts':[{k:v for k,v in c.items() if k!='output'} for c in checks],'rerun_by_handoff_command':True,'test_assessment_date':'2026-10-31','actual_availability_date':today_local().isoformat(),'real_applicant_awards_independently_verified':False,'real_individual_deposit_quotes_inferred':False,'repeat_import_zero_changes_user_reported':True},'followups':{'first_time_sensitive_recheck_on':'2026-11-05','cao_route_note':'Recheck the linked CAO route and separately the applicable international window; no automatic fee activation.','availability_refresh_dates':sorted({r['availability']['recheck_after'] for r in verified if r['availability'].get('recheck_after')}),'scheduler':'Deferred until UK university reviews complete. Recheck source evidence, preserve versions and flag conflicts; do not assume prior-year fees or terms.'},'source_review_note':'Saved-data audit only. Source methods, reviewed-observation fallbacks, dates and hashes are preserved. An inaccessible or missing page is not permanent closure. No current intake is inferred from a generic application link.','frontend_requirements':{'scholarship_questions_location':'scholarship_page','comparison_questions_added':False,'net_rule':'Tuition minus a confirmed applicable tuition award for the exact course, intake, mode, currency and comparison period.','deposit_rule':'Unknown stays unknown; a tuition deposit is credited against tuition and is not another scholarship deduction.','registration_messages_saved':True,'frontend_implementation_deferred':True,'visa_condition_not_blanket_international_restriction':True},'next_university_id':nxt.pk if nxt else None,'next_university_name':nxt.name if nxt else ''}
        try:combined=merge_json(previous,report);merged=merge_register(text,report)
        except ValueError as exc:raise CommandError(str(exc)) from exc
        write_json(folder/'bimm-final-audit.json',report);write_json(folder/'bimm-database-snapshot.json',initial);write_json(folder/'outstanding-43-reviews.json',outstanding);(folder/'bimm-final-audit.md').write_text(section(report)+'\n',encoding='utf-8');(folder/'api-validation.txt').write_text('\n'.join(c['output'] for c in checks),encoding='utf-8');(folder/'previous-progress-register.md').write_bytes(oldmd);(folder/'previous-progress-register.json').write_bytes(oldjson)
        if nxt:write_json(folder/'next-uk-university-export.json',export_school(nxt.pk))
        # The two combined files are checked again and backed up before any mutation.
        try:write_registers(md,jp,oldmd,oldjson,merged.encode('utf-8'),encoded(combined).encode('utf-8'))
        except (ValueError,OSError) as exc:raise CommandError('Audit saved, but combined register update failed: '+str(exc)) from exc
        latest=root/'data/universities/progress/bimm_latest_handoff.json';write_json(latest,report)
        self.stdout.write(json.dumps(summary,indent=2));self.stdout.write('BIMM audit: '+report['audit_path'])
        self.stdout.write('Reviewed with outstanding cases. 55 verified / 43 pending / 2 restricted / 2 retired; 440 API scenario calls passed. No database writes.')
        self.stdout.write('Existing combined Markdown/JSON updated; all previous nine university entries preserved. Backup files are in the audit folder.')
        if nxt:self.stdout.write('Next university: '+str(nxt.pk)+' '+nxt.name+'; export: '+str(folder/'next-uk-university-export.json'))
