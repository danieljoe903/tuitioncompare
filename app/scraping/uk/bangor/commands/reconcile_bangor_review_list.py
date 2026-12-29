"""Reconcile current database state with retained evidence-review reasons."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.timezone import now
from app.models import Course,TuitionSource,TuitionUpdateAudit,ScholarshipRule,DepositPolicy
from app.scraping.uk.bangor.calculation import fee_error,OWNER,AWARD_SOURCE,PAYMENT_SOURCE
from app.scraping.uk.bangor.review_reconciliation import REVIEW_REASONS,classify,summarize
# Bangor applied bulk-detail review v2
from app.scraping.uk.bangor.bulk_details_v2 import reviewed_detail_reason

def followup_rows(value):
    if isinstance(value,dict):
        if isinstance(value.get('course_id'),str):yield value
        for key,val in value.items():
            if isinstance(val,(dict,list)):yield from followup_rows(val)
    elif isinstance(value,list):
        for val in value:yield from followup_rows(val)

class Command(BaseCommand):
    help='Read-only overall Bangor reconciliation; saves JSON/Markdown without updating the combined register.'
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);warnings=[];followups={}
        for path in sorted((root/'logs/bangor/audit-followups').glob('*.json')):
            try:
                payload=json.loads(path.read_text(encoding='utf-8-sig'))
                for item in followup_rows(payload):
                    followups.setdefault(item['course_id'],[]).append({'file':str(path),'review_record':item})
            except (ValueError,OSError) as exc:warnings.append(str(path)+': '+str(exc))
        rules=list(ScholarshipRule.objects.filter(scholarship__university_id='UK008').select_related('scholarship'))
        policies=list(DepositPolicy.objects.filter(university_id='UK008'))
        courses=list(Course.objects.filter(university_id='UK008').order_by('course_id').prefetch_related('tuitions'))
        if len(courses)!=80:warnings.append('Expected historical inventory of 80 records; current database has '+str(len(courses))+'. All current records included.')
        records=[]
        for c in courses:
            ts=[t for t in c.tuitions.all() if t.residency=='INTL'];source=None;error='International tuition row missing or ambiguous.';exception=None;restricted=False
            if len(ts)==1:
                t=ts[0];source=TuitionSource.objects.filter(tuition=t).first()
                try:error=fee_error(t,source)
                except Exception as exc:
                    exception=type(exc).__name__+': '+str(exc);error='Fee guard could not validate this record.';warnings.append(c.pk+': '+exception)
                raw=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
                restriction=raw.get('bangor_social_work_international_restriction_v1',{})
                restricted=bool(c.pk=='C_UK008_69' and isinstance(restriction,dict) and restriction.get('restricted') is True and restriction.get('fee_status')=='INTL' and restriction.get('source_url')=='https://www.bangor.ac.uk/courses/postgraduate-taught/social-work-ma' and error and 'does not accept applications from international students' in error)
            else:raw={}
            state=classify(active=c.is_active,tuition_count=len(ts),guard_error=error,restricted=restricted,guard_exception=exception)
            reason_info=REVIEW_REASONS.get(c.pk,{'category':'unclassified_review_required','reason':'No retained course-specific review reason; inspect exact current route/intake/fee evidence.'})
            reason_info=reviewed_detail_reason(c, raw) or reason_info
            if state=='verified_fee':reason='Current international fee passes the Bangor comparison guard.';category='verified_fee'
            elif state=='inactive':
                reason='Retired duplicate; canonical Applied Behaviour Analysis C_UK008_16 remains active; tuition histories retained.' if c.pk=='C_UK008_56' else 'Inactive record; inspect its retirement audit.';category='inactive'
            elif state=='international_restricted':reason=error;category='international_restriction'
            else:reason=reason_info['reason'];category=reason_info['category']
            if len(ts)!=1 and state=='review_required':reason+=' International tuition row count: '+str(len(ts))+'.'
            award_ids=[];deposit_ids=[]
            if state=='verified_fee':
                for rule in rules:
                    rr=rule.rules;conditions=rr.get('conditions',{}) if isinstance(rr,dict) else {}
                    if isinstance(rr,dict) and rule.verified and rule.source_url==AWARD_SOURCE and rr.get('importer')==OWNER and rr.get('academic_year')==source.academic_year and rr.get('kind')=='confirmed_amount' and c.pk in conditions.get('course_id',[]) and conditions.get('fee_status')==['INTL']:award_ids.append(rule.pk)
                for p in policies:
                    pr=p.rules
                    if p.verified and p.currency==ts[0].currency and p.academic_year==source.academic_year and p.source_url==PAYMENT_SOURCE and isinstance(pr,dict) and pr.get('importer')==OWNER and pr.get('kind')=='offer_letter' and c.pk in pr.get('course_ids',[]):deposit_ids.append(p.pk)
            duration_note=None
            if state=='verified_fee' and raw.get('duration_evidence') in ('general_january_statement','published_range_with_general_january_note'):
                duration_note='Exact route duration still needs confirmation; preserve published range/general January evidence.'
            records.append({'course_id':c.pk,'title':c.title,'level':c.level,'is_active':c.is_active,'status':state,
                'review_category':category,'reason':reason,'fee_guard_reason':error,'fee_guard_exception':exception,
                'course_url':c.course_url,'stored_start_month':c.start_month,'stored_start_year':c.start_year,
                'stored_duration':c.duration,'duration_followup':duration_note,'international_tuition_rows':len(ts),
                'academic_year':source.academic_year if state=='verified_fee' else None,
                'fee_basis':source.fee_basis if state=='verified_fee' else None,
                'verified_tuition':str(ts[0].tuition_fee) if state=='verified_fee' else None,
                'conditional_award_scope':bool(award_ids),'scholarship_rule_ids':award_ids,
                'offer_letter_deposit_scope':bool(deposit_ids),'deposit_policy_ids':deposit_ids,
                'source_discrepancy':raw.get('source_discrepancy'),
                'saved_followups':followups.get(c.pk,[]),
                'saved_followup_interpretation':'Historical/proposal reasons retained as evidence; they do not reopen a fee now passing the current guard.' if state=='verified_fee' else 'Retained for final handoff; course details alone do not verify fees.',
                'tuition_audit_records':TuitionUpdateAudit.objects.filter(course_identifier=c.pk).count()})
        summary=summarize(records)
        assert summary['total_course_records']==summary['inactive_courses']+summary['verified_international_fees']+summary['international_restricted_courses']+summary['outstanding_active_fee_reviews']
        payload={'university_id':'UK008','generated_at':now().isoformat(),'database_changes':False,'combined_register_updated':False,
            'sources_revalidated':False,'summary':summary,'warnings':warnings,'records':records,
            'interpretation':['Verified fee is separate from a confirmed personal scholarship award. Actual letter amounts and saved conditions govern deductions.',
            'Pending prices and stored numeric discounts/deposits are not verified by this inventory.',
            'All inactive records and international restrictions are separate from active unresolved fee cases.',
            str(summary['pending_by_category'].get('undergraduate_2027_fee_pending',0))+' undergraduate September 2027 fee reviews remain outstanding until applicable fees are confirmed.',
            'Research scholarship 2026/27 application-cycle expiry must not be rolled into 2027/28; a later cycle needs review.',
            'Frontend work and final combined-register handoff remain separate tasks.']}
        folder=root/'logs/bangor'/('overall-review-reconciliation-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        path=folder/'reconciliation.json';path.write_text(json.dumps(payload,indent=2,ensure_ascii=False,cls=DjangoJSONEncoder),encoding='utf-8')
        lines=['# Bangor overall review reconciliation','',now().isoformat(),'','Read-only database inventory; no sources fetched and no combined register updated.','', '```json',json.dumps(summary,indent=2),'```','', '## Outstanding active fee reviews','']
        for item in records:
            if item['status']=='review_required':lines.extend(['- **'+item['course_id']+' — '+item['title']+'**: '+item['reason']])
        lines.extend(['','## Verified fee routes with further duration questions',''])
        for item in records:
            if item['duration_followup']:lines.append('- '+item['course_id']+': '+item['duration_followup'])
        if warnings:lines.extend(['','## Warnings','']+['- '+x for x in warnings])
        (folder/'reconciliation.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        self.stdout.write(json.dumps(summary,indent=2))
        self.stdout.write('JSON: '+str(path));self.stdout.write('Markdown: '+str(folder/'reconciliation.md'))
        for warning in warnings:self.stdout.write('WARNING: '+warning)
        self.stdout.write('No database or frontend changes. Existing combined progress register unchanged.')
