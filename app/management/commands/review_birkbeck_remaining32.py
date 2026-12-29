"""Read-only post-retirement review. No apply argument and no DB mutation."""
import copy,json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.birkbeck import core as B,corrections4 as C4,retirement_audit as A,retirement_service as S
from app.scraping.uk.birkbeck.remaining32_review import load_review,dated_status

def stable_state():
    return dict(other=A.preservation(),retired_courses=A.course_rows(A.candidate_ids()),retired_financial=A.candidate_finance())

def reconcile():
    before=stable_state();r=load_review(settings.BASE_DIR);ids={x['course_id'] for x in r['records']};specs=B.comparison_manifest()
    if len(specs)!=74 or ids&set(specs):raise ValueError('Expected 74 protected fee scopes, separate from the 32 pending records.')
    allids=set(Course.objects.filter(university_id='UK011').values_list('pk',flat=True));active=set(Course.objects.filter(university_id='UK011',is_active=True).values_list('pk',flat=True))
    if allids!=set(C4.plan()['original_birkbeck_ids']) or len(active)!=106 or active-set(specs)!=ids or allids-active!=A.candidate_ids():raise ValueError('Expected 108 total / 106 active / 74 imported / 32 active pending / 2 retired. Reconcile scope before review.')
    receipt_path,receipt=S.latest_matching_receipt(A.course_rows(A.candidate_ids()))
    for old in r['baseline']:
        c=Course.objects.get(pk=old['course_id'])
        if any(getattr(c,k)!=old[k] for k in B.FIELDS+['university_id','subject_id']):raise ValueError(c.pk+': unresolved course scope changed; re-review exact identity/intake.')
    original={x['course_id']:x for x in B.plan()['snapshot']['tuitions'] if x['residency']=='INTL'}
    for cid in ids:
        old=original.get(cid);rows=list(Tuition.objects.filter(course_id=cid,residency='INTL'))
        if old is None:
            if rows:raise ValueError(cid+': previously absent tuition row now exists; inspect its provenance.')
        else:
            if len(rows)!=1:raise ValueError(cid+': expected one baseline international tuition row.')
            t=rows[0]
            if t.pk!=old['id'] or any(B.money(getattr(t,k))!=B.money(old[k]) for k in ['tuition_fee','scholarship']) or t.currency!=old['currency'] or t.scholarship_source_id!=old['scholarship_source_id'] or (None if t.tuition_deposit is None else B.money(t.tuition_deposit))!=(None if old['tuition_deposit'] is None else B.money(old['tuition_deposit'])):raise ValueError(cid+': baseline monetary fields changed; this read-only review cannot overwrite them.')
        for src in TuitionSource.objects.filter(tuition__course_id=cid):
            if isinstance(src.raw_fees,dict) and src.raw_fees.get('verified') is True:raise ValueError(cid+': pending source now claims verification; investigate distinct scope.')
    guards=A.fee_guards();today=B.today_local();report={k:copy.deepcopy(v) for k,v in r.items() if k not in ['baseline','sources']};report.update(dated_status(r,today))
    report.update(total_course_records=108,active_courses=106,verified_fee_guards_passed=guards['receipt_guards_passed'],live_quote_guards_passed=guards['live_quote_guards_passed'],live_quote_holds=guards['live_quote_holds'],outstanding_active_fee_reviews=32,retired_duplicate_courses=2,database_scope_matches_export=True,original_recovery_receipt=str(receipt_path),successful_http_captures=sum(s.get('http_status')==200 and not s['error'] for s in r['sources'].values()),reviewed_web_summary_count=sum(s.get('retrieval_method')=='public_web_tool_page_summary' for s in r['sources'].values()),source_access_failures=[dict(url=s['url'],reason=s['error'],alternative_public_web_summary_available=s['url']==r['partner_scope']['url']) for s in r['sources'].values() if s['error']])
    if report['evidence_recheck_required']:report['status']='review_needs_evidence_recheck'
    if stable_state()!=before:raise ValueError('Read-only review unexpectedly changed database state.')
    return report

class Command(BaseCommand):
    help='Assess all 32 active unresolved Birkbeck records using the 2 November evidence review. Read-only; no apply mode.'
    def handle(self,*args,**options):
        try:r=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/birkbeck'/('remaining32-review-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json';target.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        keys=['assessed','assessment_date','run_date','group_counts','assessment_counts','verified_fee_guards_passed','outstanding_active_fee_reviews','retired_duplicate_courses','actionable_import_proposals','partner_application_status','january_deadline_status','evidence_recheck_required','successful_http_captures','reviewed_web_summary_count','database_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:r[k] for k in keys},indent=2));self.stdout.write('Report: '+str(target));self.stdout.write('74 imported / 32 active pending / 2 retired unchanged. Research fees remain unpublished; unsupported identities/intakes stay quote-free. No course, tuition, funding, API, frontend, scheduler or combined-register changes.')
