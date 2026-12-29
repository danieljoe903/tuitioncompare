"""Read-only Bath Spa saved-data reconciliation, with all reasons retained."""
import json
from collections import Counter
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from app.models import Course,TuitionSource
from app.scraping.uk.bath_spa.calculation import fee_error
from app.scraping.uk.bath_spa.evidence import CLOSED_2027
class Command(BaseCommand):
    help='Read-only Bath Spa current fee coverage and outstanding reasons; no register update.'
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);plan=json.loads((root/'data/universities/uk/bath_spa/bulk_fee_plan.json').read_text(encoding='utf-8'));pending={x['course_id']:x for x in plan['pending']};
        study=json.loads((root/'data/universities/uk/bath_spa/study_scope_plan.json').read_text(encoding='utf-8'));
        review=json.loads((root/'data/universities/uk/bath_spa/remaining_review_plan.json').read_text(encoding='utf-8'));pending.update({r['course_id']:{'reasons':[r['reason']]} for r in review['records']});rows=[]
        for c in Course.objects.filter(university_id='UK009').order_by('course_id').prefetch_related('tuitions'):
            ts=list(c.tuitions.filter(residency='INTL'));source=TuitionSource.objects.filter(tuition=ts[0]).first() if len(ts)==1 else None
            try:error=fee_error(ts[0],source) if len(ts)==1 else 'Missing/ambiguous international tuition.'
            except Exception as exc:error=type(exc).__name__+': '+str(exc)
            verified=c.is_active and error is None
            reasons=[] if verified else pending.get(c.pk,{}).get('reasons',[error or 'Inactive record; inspect history.'])
            rows.append({'course_id':c.pk,'title':c.title,'is_active':c.is_active,'status':'verified_fee' if verified else 'review_required' if c.is_active else 'inactive','reason':reasons,'fee_guard_reason':error,'academic_year':source.academic_year if verified else None,'fee_basis':source.fee_basis if verified else None,'verified_tuition':str(ts[0].tuition_fee) if verified else None,'intake_2027_closed':c.pk in CLOSED_2027,'scholarship_policy_scope':'see_actual_scope_summary','deposit_exact_amount':'not_verified'})
        product_plan=json.loads((root/'data/universities/uk/bath_spa/product_plan.json').read_text(encoding='utf-8'))
        latest_reasons={r['course_id']:r['reason'] for r in product_plan['pending']}
        for row in rows:
            if row['status']=='review_required' and row['course_id'] in latest_reasons:row['reason']=[latest_reasons[row['course_id']]]
        correction=root/'logs/bath_spa/audit-followups/course_record_corrections_applied.json'
        if correction.exists():
            corrected={x['course_id'] for x in json.loads(correction.read_text(encoding='utf-8')).get('items',[])}
            for row in rows:
                if row['course_id'] in corrected and row['status']=='review_required':row['reason']=['Published award, course URL, location and duration corrected. Exact intake, mode-specific tuition and scholarship/deposit applicability still require fee-stage verification.']
        summary={'total_course_records':len(rows),'active_courses':sum(r['is_active'] for r in rows),'verified_international_fees':sum(r['status']=='verified_fee' for r in rows),'outstanding_active_fee_reviews':sum(r['status']=='review_required' for r in rows),'inactive_courses':sum(r['status']=='inactive' for r in rows),'verified_fee_years':dict(Counter(r['academic_year'] for r in rows if r['status']=='verified_fee')),'verified_fee_bases':dict(Counter(r['fee_basis'] for r in rows if r['status']=='verified_fee')),'known_closed_september_2027_intake_records':sum(r['intake_2027_closed'] for r in rows),'confirmed_applicant_awards_inferred':0}
        from app.models import ScholarshipRule,DepositPolicy
        from app.scraping.uk.bath_spa import study_scopes as S
        from app.scraping.uk.bath_spa.calculation import fee_metadata
        from app.scraping.uk.bath_spa.policies import AWARD_SOURCE,PAYMENT_SOURCE,make_rule,make_policy,accepted_rules,accepted_policies
        verified_ids={r['course_id'] for r in rows if r['status']=='verified_fee'};award_scope=set();deposit_scope=set();canonical_rules=0
        for rule in ScholarshipRule.objects.filter(scholarship__university_id='UK009'):
            if rule.verified and rule.source_url==AWARD_SOURCE and rule.rules in accepted_rules('UG')+accepted_rules('PG'):
                canonical_rules+=1;award_scope.update(rule.rules['conditions']['course_id'])
        for policy in DepositPolicy.objects.filter(university_id='UK009',academic_year='2027/28',currency='GBP',verified=True):
            if policy.source_url==PAYMENT_SOURCE and policy.rules in accepted_policies():deposit_scope.update(policy.rules['course_ids'])
        london_award=set();london_deposit=set();london_rules=0
        for rule in ScholarshipRule.objects.filter(scholarship__university_id='UK009'):
            if rule.verified and rule.source_url==S.manifest()[S.LONDON]['course_url'] and rule.rules==S.make_london_rule():london_rules+=1;london_award.add(S.LONDON)
        for policy in DepositPolicy.objects.filter(university_id='UK009',academic_year='2026/27',currency='GBP',verified=True):
            if policy.source_url==S.PAYMENT and policy.rules==S.make_deposit_policy():london_deposit.add(S.LONDON)
        summary.update(reviewed_conditional_scholarship_rules=canonical_rules+london_rules,verified_fee_courses_with_reviewed_scholarship_scope=len(verified_ids & (award_scope|london_award)),verified_fee_courses_with_individual_deposit_information_all_years=len(verified_ids & (deposit_scope|london_deposit)))
        for row in rows:
            if row['status']=='verified_fee':
                source=TuitionSource.objects.get(tuition__course_id=row['course_id'],tuition__residency='INTL');context=fee_metadata(source,source.raw_fees);row['comparison_scope']=context.get('comparison_scope');row.update({k:context.get(k) for k in ['visa_sponsorship_available','existing_right_to_study_required','admission_restriction','delivery_mode','intake_date_precision']})
        summary['verified_study_modes']=dict(Counter(r['comparison_scope']['study_mode'] for r in rows if r['status']=='verified_fee'))
        summary['verified_intake_years']=dict(Counter(str(r['comparison_scope']['intake_year']) for r in rows if r['status']=='verified_fee'))
        summary.update(reviewed_conditional_iro_rules=canonical_rules,verified_fee_courses_with_conditional_iro_scope=len(verified_ids & award_scope),verified_fee_courses_without_reviewed_iro_scope=len(verified_ids-award_scope),verified_fee_courses_with_individual_deposit_information=len(verified_ids & deposit_scope),numeric_deposit_quotes_inferred=0)
        summary['verified_fee_courses_with_individual_deposit_information_2027_28']=len(verified_ids & deposit_scope)
        summary['verified_fee_courses_with_individual_deposit_information']=len(verified_ids & (deposit_scope|london_deposit))
        folder=root/'logs/bath_spa'/('overall-review-reconciliation-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        payload={'university_id':'UK009','status':'in_progress','database_changes':False,'combined_register_updated':False,'summary':summary,'records':rows,'remaining_bulk_review_records':review['records'],'study_scope_adjustment':study,'frontend_carry_forward':review['frontend_audit_note'],'note':'Conditional first-year IRO scope requires explicit university confirmation and saved facts; no annual recurrence or individual numeric deposit inferred. Questions belong on the scholarship page. Missing evidence is not proof of course withdrawal.'}
        path=folder/'reconciliation.json';path.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding='utf-8')
        (folder/'reconciliation.md').write_text('# Bath Spa current review\n\n```json\n'+json.dumps(summary,indent=2)+'\n```\n\n'+'\n'.join('- '+r['course_id']+' — '+r['title']+': '+' '.join(r['reason']) for r in rows if r['status']=='review_required'),encoding='utf-8')
        self.stdout.write(json.dumps(summary,indent=2));self.stdout.write('JSON: '+str(path));self.stdout.write('In progress; no database or combined-register changes.')
