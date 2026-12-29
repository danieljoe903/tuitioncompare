"""Read-only import proposals for one existing May 2027 MSc record."""
import copy
from decimal import Decimal, InvalidOperation
from .may3_review import require
from .may_acs_preparation import CID, FEE, UCAS, PLAN_SHA256, prepare


def money(value):
    try:
        result=Decimal(str(value))
        require(result.is_finite(), 'A stored financial value is not finite.')
        return format(result.quantize(Decimal('.01')),'f')
    except (InvalidOperation,TypeError,ValueError) as exc:
        raise ValueError('A stored financial value requires review.') from exc


def import_preview(plan, review, assessment, state, checks, now):
    report=prepare(plan,review,assessment,checks,now)
    preparation_status=report['status']
    report.update(mode='read_only_guarded_import_preview',preparation_status=preparation_status,
        proposed_import_candidate_count=0,proposed_course_records=0,proposed_tuition_rows=0,
        proposed_new_course_records=0,proposed_new_tuition_rows=0,proposals=[],
        actionable_import_proposals=0,approval_required_before_import=True,imports_authorised=False,
        database_changes=False,csv_changes=False,comparison_changes=False,frontend_message_changes=False,
        combined_register_changed=False,confirmed_applicant_awards_created=0,applicant_deposit_quotes_created=0,
        active_conditional_price_rules_created=0,
        hypothetical_counts_after_separate_approved_import=None)
    row=report['records'][0]
    course=[r for r in state['courses'] if r['course_id']==CID]
    require(len(course)==1 and course[0]['is_active'] and course[0]['university_id']=='UK018', 'The one existing MSc course is missing or inactive.')
    fees=[r for r in state['tuitions'] if r['course_id']==CID]
    row['current_tuition_rows_preserved']=copy.deepcopy(fees)
    ids={r['id'] for r in fees}
    row['current_tuition_sources_preserved']=[r for r in state['sources'] if r['tuition_id'] in ids]
    row['current_tuition_audits_preserved']=[r for r in state['audits'] if r['tuition_id'] in ids]
    ready=preparation_status=='guarded_preparation_complete_import_pending_application_confirmation'
    if not ready:
        report['status']='guarded_import_preview_blocked_or_partial'
        return report
    targets=[r for r in fees if r['residency'] in ('INTL','EU')]
    international=[r for r in targets if r['residency']=='INTL']
    require(len(international)==1, 'Exactly one existing INTL tuition row is required; no rows will be added.')
    require(len({r['residency'] for r in targets})==len(targets), 'Duplicate international/EU tuition rows require review.')
    target_ids={r['id'] for r in targets}
    require(not any(r['tuition_id'] in target_ids for r in state['sources']), 'Existing fee provenance on a target row requires separate review.')
    require(not any(r['tuition_id'] in target_ids for r in state['audits']), 'Existing tuition audit history on a target row requires separate review.')
    require(all(r.get('scholarship_source_id') is None for r in targets), 'Existing scholarship provenance requires separate review.')
    require(all(r['currency']=='GBP' for r in targets), 'A target tuition currency differs from GBP.')
    changes={k:{'before':course[0].get(k),'proposed':value} for k,value in plan['after'].items() if course[0].get(k)!=value}
    tuition=[]
    for old in sorted(targets,key=lambda r:r['residency']):
        # Zero is the proposed automatic deduction, not a statement that an
        # applicant is ineligible. Conditional award scenarios stay separate.
        after={'tuition_fee':'17600.00','scholarship':'0.00','tuition_deposit':None,'currency':'GBP','scholarship_source_id':None}
        fields=[]
        for name,value in after.items():
            if name in ('tuition_fee','scholarship'):
                different=money(old.get(name))!=value
            else:
                different=old.get(name)!=value
            if different:fields.append(name)
        tuition.append({'tuition_id':old['id'],'course_id':CID,'residency':old['residency'],
            'operation':'proposed_update_existing_row','before':copy.deepcopy(old),'proposed':after,
            'fields_changed':fields,'automatic_deduction_only':True,'applicant_award_confirmed':False,
            'legacy_values_are_unverified':True})
    funding=copy.deepcopy(plan['funding'])
    gross=Decimal('17600.00')
    eu_deduction=Decimal(funding['eu']['deduction_gbp'])
    vc_max=Decimal(funding['general_international']['published_maximum_gbp'])
    scenarios=[
        {'scope':'general_international_before_any_confirmed_award','gross_tuition_gbp':'17600.00',
         'automatic_deduction_gbp':'0.00','tuition_before_any_confirmed_award_gbp':'17600.00',
         'confirmed_applicant_award_gbp':None,'confirmed_applicant_net_tuition_gbp':None},
        {'scope':'eligible_eu_conditional_example_only','gross_tuition_gbp':'17600.00',
         'potential_deduction_gbp':money(eu_deduction),'example_net_tuition_gbp':money(gross-eu_deduction),
         'country_and_other_terms_confirmation_required':True,'applied_to_tuition_rows':False,'applicant_award_confirmed':False},
        {'scope':'vice_chancellor_maximum_example_only','gross_tuition_gbp':'17600.00',
         'maximum_potential_deduction_gbp':money(vc_max),'example_net_if_maximum_confirmed_gbp':money(gross-vc_max),
         'award_amount_and_offer_confirmation_required':True,'applied_to_tuition_rows':False,'applicant_award_confirmed':False}]
    provenance={'academic_year':'2026/27','fee_basis':'full_time_course_fee','published_course_fee_gbp':'17600.00',
        'currency':'GBP','course_id':CID,'source_url':FEE,'exact_ucas_option_url':UCAS,
        'course_url':plan['after']['course_url'],'intake_month':'May','intake_year':2027,'duration_months':12,
        'reviewed_on':plan['reviewed_on'],'evidence_expires_on':plan['expires_on'],'preparation_plan_sha256':PLAN_SHA256,
        'source_checks':copy.deepcopy(checks),'conditional_funding':funding,
        'funding_eligibility':copy.deepcopy(plan['funding_eligibility']),
        'applicant_award_confirmed':False,'deposit_amount_gbp':None,'personal_deposit_deadline':None,
        'application_status':'unconfirmed','capacity_confirmed':False,'new_receipt_created':False}
    proposal={'course_id':CID,'course_changes':changes,'proposed_course_details':copy.deepcopy(plan['after']),
        'tuition_row_proposals':tuition,'other_residency_rows_preserved':[r for r in fees if r['id'] not in target_ids],
        'conditional_funding':funding,'pricing_scenarios':scenarios,'provenance_preview':provenance,
        'deposit_guidance':copy.deepcopy(plan['deposit']),
        'comparison_display_preview':{'published_course_tuition_gbp':'17600.00','automatic_scholarship_deduction_gbp':'0.00',
            'tuition_before_any_confirmed_award_gbp':'17600.00','personal_deposit_amount_gbp':None,
            'deposit_message':plan['deposit']['instruction'],'application_status':'unconfirmed',
            'application_message':'May 2027 application availability is unconfirmed.',
            'eligibility_questions':{'scholarship':[],'deposit':[]},'published_to_comparison':False},
        'actual_database_changes':0,'actual_comparison_changes':0,'approval_required':True}
    report.update(status='guarded_import_preview_passed_approval_required',proposals=[proposal],
        proposed_import_candidate_count=1,proposed_course_records=1,proposed_tuition_rows=len(tuition),
        hypothetical_counts_after_separate_approved_import={'verified_fee_scopes':48,'pending_active_fee_reviews':160,
            'hypothetical_only':True,'applied':False})
    return report
