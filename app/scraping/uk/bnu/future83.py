"""Documentary future-intake alternatives; never authorises a course or money change."""
from collections import Counter
from datetime import date, datetime
from app.scraping.uk.bnu import matched88 as E


def expected_rows(plan):
    rows = [row for row in plan['records'] if row['stored_course']['start_year'] == 2026]
    E.require(len(rows) == 83 and len({r['course_id'] for r in rows}) == 83,
              'Expected exactly the 83 reviewed past-intake records.')
    return rows


def assess(plan, preview, today):
    rows = expected_rows(plan)
    E.require(preview['assessed'] == 88 and preview['database_scope_matches_export']
              and preview['prior_brunel_fee_receipts_passed'] == 56,
              'The installed baseline and previous university checks must pass.')
    E.require(today.isoformat() == preview['run_date'], 'The upstream assessment date differs.')
    upstream = {r['course_id']: r for r in preview['records']}
    E.require(len(upstream) == 88 and all(r['course_id'] in upstream for r in rows),
              'Missing or duplicate upstream preview records.')
    guide = plan['sources']['international_application_guide']['projection']
    records = []
    for row in rows:
        source = plan['sources'][row['course_source']]
        facts = source['projection']
        summary = facts['summary']
        parent = upstream[row['course_id']]
        matched = parent['evidence_status'] == 'matched'
        pairs, notes = E.advertised_options(plan, row)
        blocks = []
        placement = row['route'] == 'placement'
        distance = summary['Location'] == 'Distance Learning'
        if placement:
            blocks.append('Exact placement-specific intake, duration and application option require confirmation; base-course dates alone are insufficient.')
        if '/' in summary['Location']:
            blocks.append('Confirm the campus attached to each intake and application option.')
        if distance:
            blocks.append('Confirm international distance-study residence, delivery and application eligibility; a UK study-visa restriction does not establish overseas online eligibility.')
        if row['course_id'] in {'C_BNU016_01', 'C_UK016_148'}:
            blocks.append('Possible duplicate top-up pair: retain both IDs until a separate reference review.')
        options = []
        for month, year in pairs:
            if (year, datetime.strptime(month, '%B').month) < (today.year, today.month):
                continue
            label = f'{month} {year}'
            categories = {}
            for category, windows in guide['intake_dates'].items():
                window = windows.get(label)
                deadline = window.get('Application Deadline') if window else None
                status = ('application_deadline_passed' if date.fromisoformat(deadline) < today
                          else 'on_published_application_deadline' if date.fromisoformat(deadline) == today
                          else 'before_published_application_deadline') if deadline else 'exact_intake_international_dates_unpublished_in_reviewed_guide'
                categories[category] = {'published_dates': window, 'date_status': status,
                                        'applicability_to_no_visa_applicant': 'requires_confirmation'}
            route_status = ('placement_specific_option_confirmation_required' if placement
                            else 'separate_ucas_foundation_intake_corroborated' if row['ucas_source']
                            else 'course_page_intake_advertised')
            options.append(dict(
                month=month, year=year, route_status=route_status,
                evidence_status='matched' if matched else 'source_recheck_required',
                requires_uk_study_visa=(
                    'distance_study_residence_and_international_scope_confirmation_required' if distance
                    else 'applications_restricted_by_current_bnu_notice'),
                does_not_require_uk_study_visa='exact_course_intake_campus_and_applicant_acceptance_unconfirmed',
                application_dates_by_category=categories,
                unknown_applicant_category='confirmation_required_no_default_category',
                application_open_confirmed=False, registration_open_confirmed=False,
                intake_change_approved=False, fee_proposals=0, scholarship_deductions=0, deposit_quotes=0,
            ))
        E.require(options, f'No remaining future option for {row["course_id"]}.')
        records.append(dict(
            course_id=row['course_id'], stored_course=row['stored_course'], course_url=row['course_url'],
            advertised_award_title=facts['title'], route=row['route'],
            course_page_summary=summary,
            summary_scope='Shared base-course summary; separate UCAS option establishes foundation route.' if row['ucas_source'] else 'Course-page summary; placement options require separate binding.' if placement else 'Course-page summary.',
            foundation_evidence_url=plan['sources'][row['ucas_source']]['url'] if row['ucas_source'] else None,
            advertised_intake_alternatives=options, evidence_status='matched' if matched else 'source_recheck_required',
            classification=('source_recheck_required' if not matched else
                            'placement_option_binding_confirmation_required' if placement else
                            'distance_international_application_confirmation_required' if distance else
                            'future_intake_advertised_international_acceptance_unconfirmed'),
            retained_scope_notes=row['scope_notes'] + notes, outstanding_reasons=blocks,
            next_evidence_required='Exact applicant application availability, route/campus selection and separate intake approval before any fee or funding proposal.',
        ))
    option_counts = Counter(f'{o["month"]} {o["year"]}' for r in records for o in r['advertised_intake_alternatives'])
    return dict(
        university_id='UK016', assessed=83, assessment_date=plan['assessment_date'], run_date=today.isoformat(),
        evidence_expires_on=plan['expires_on'], evidence_recheck_required=preview['evidence_recheck_required'],
        exact_route_records_with_matched_evidence=sum(r['evidence_status'] == 'matched' for r in records),
        classification_counts=dict(Counter(r['classification'] for r in records)),
        advertised_intake_record_counts=dict(sorted(option_counts.items())),
        count_note='A record can advertise several intakes. Placement dates remain base-page observations pending exact option binding.',
        route_counts=dict(Counter(r['route'] for r in records)),
        source_status_counts=preview['source_status_counts'], visa_required_application_restriction=guide['visa_notice'],
        application_open_confirmed_count=0, registration_open_confirmed_count=0,
        proposed_intake_changes=0, actionable_import_proposals=0, fee_proposals=0,
        scholarship_deductions_inferred=0, applicant_deposit_quotes_inferred=0,
        database_changes=False, combined_register_changed=False, api_changes=False,
        other_records_preserved=122, january_matched5_preserved=True,
        database_scope_matches_export=True, prior_brunel_fee_receipts_passed=56,
        records=records, source_checks=preview['source_checks'],
        status='future_intake_alternatives_reviewed_with_application_holds',
    )
