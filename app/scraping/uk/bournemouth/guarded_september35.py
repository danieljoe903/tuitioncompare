"""Owned September entry-year fees and comparison scope checks."""
import re
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings

from app.models import TuitionSource
from app.scraping.uk.bournemouth import september45
from app.scraping.uk.newman.review126 import today_local

OWNER = 'bournemouth_september35_v1'
INTAKE = date(2027, 9, 1)
FUNDING_NOTE = 'Scholarship applicability awaiting confirmation.'
DEPOSIT_NOTE = 'Confirm the deposit amount and deadline with Bournemouth University.'


def after_course(row):
    return dict(row['before_course'], **row['documentary_proposal']['course_changes'])


def after_tuition(row):
    proposal = row['documentary_proposal']
    original, = [
        tuition for tuition in row['legacy_tuition_rows']
        if tuition['residency'] == 'INTL' and tuition['id'] == proposal['intl_tuition_id']
    ]
    return dict(
        original, tuition_fee=f"{proposal['gross_tuition_gbp']:.2f}",
        currency='GBP', scholarship='0.00', tuition_deposit=None, scholarship_source_id=None,
    )


def required_urls(plan, row):
    level = 'pg' if row['before_course']['level'] == 'PG' else 'ug'
    policies = plan['policy_urls']
    return (row['official_course_url'], policies[level + '_fees'], policies[level + '_apply'])


def evidence_for(plan, row, receipts):
    sources = {url: receipts[url] for url in required_urls(plan, row)}
    expires = min(date.fromisoformat(item['checked_on']) + timedelta(days=7) for item in sources.values())
    return dict(sources=sources, expires_on=expires.isoformat())


def evidence_valid(plan, row, evidence, today, *, require_fresh):
    urls = required_urls(plan, row)
    if set(evidence['sources']) != set(urls):
        return False
    for url in urls:
        receipt = evidence['sources'][url]
        checked = date.fromisoformat(receipt['checked_on'])
        if checked > today or not re.fullmatch(r'[0-9a-f]{64}', receipt['sha256']):
            return False
        if not september45.valid_fetch_url(url, receipt.get('fetch_url', url)):
            return False
        if receipt['method'] == 'reviewed_capture_after_http_403':
            capture = plan['sources'][url]['capture']
            if (receipt['http_status'], receipt['checked_on'], receipt['sha256'], receipt['expires_on']) != (
                403, capture['checked_on'], capture['sha256'], (checked + timedelta(days=7)).isoformat(),
            ):
                return False
        elif receipt['method'] != 'live_http_validated' or receipt['http_status'] != 200:
            return False
    if evidence != evidence_for(plan, row, evidence['sources']):
        return False
    return not require_fresh or today <= date.fromisoformat(evidence['expires_on']) and today < INTAKE


def source_defaults(plan, row, evidence):
    proposal = row['documentary_proposal']
    url = row['official_course_url']
    return dict(
        academic_year=proposal['academic_year'], source_url=url,
        source_course_code=row['course_id'],
        source_course_name=plan['sources'][url]['projection']['heading'],
        fee_basis='tuition_year_1', student_contribution=None, published_total=None,
        raw_fees=dict(
            importer=OWNER, plan_sha256=september45.PLAN_SHA, course_id=row['course_id'],
            application_url=row['application_url'], published_fee=row['fee_observation'],
            study_mode='full_time', study_period=proposal['study_period'],
            intake_year=2027, intake_month='September', evidence=evidence,
            funding_review=plan['funding'],
        ),
    )


def owned_source(plan, row, source, today, *, require_fresh):
    evidence = source['raw_fees']['evidence']
    return evidence_valid(plan, row, evidence, today, require_fresh=require_fresh) and all(
        source[key] == value for key, value in source_defaults(plan, row, evidence).items()
    )


def comparison_result(course, request, unavailable, *, public_catalogue=False):
    try:
        plan = getattr(request, '_bournemouth_september_plan', None)
        if plan is None:
            plan = september45.load_plan(Path(settings.BASE_DIR))
            request._bournemouth_september_plan = plan
        row = next(item for item in plan['records'] if item['course_id'] == str(course.pk))
        proposal = row['documentary_proposal']
        if not proposal:
            return unavailable(row['hold_reason'])
        expected_course = after_course(row)
        for key in ('university_id', 'is_active', 'title', 'level', 'location', 'duration',
                    'work_placement', 'start_year', 'start_month', 'course_url'):
            if getattr(course, key) != expected_course[key]:
                return unavailable('The Bournemouth course scope needs rechecking.')
        tuition, = [item for item in course.tuitions.all() if item.residency == 'INTL']
        wanted = after_tuition(row)
        gross = Decimal(wanted['tuition_fee'])
        if (tuition.pk != wanted['id'] or tuition.currency != 'GBP' or tuition.tuition_fee != gross
                or tuition.scholarship != 0 or tuition.tuition_deposit is not None
                or tuition.scholarship_source_id is not None):
            return unavailable('The reviewed Bournemouth fee needs rechecking.')
        source = tuition.source_metadata
        source_fields = {key: getattr(source, key) for key in (
            'academic_year', 'source_url', 'source_course_code', 'source_course_name',
            'fee_basis', 'student_contribution', 'published_total', 'raw_fees',
        )}
        if not owned_source(plan, row, source_fields, today_local(), require_fresh=True):
            return unavailable('The reviewed Bournemouth fee evidence needs rechecking.')
        foundation = proposal['study_period'] == 'foundation_year'
        expected = dict(
            academic_year='2027/28', start_year='2027', intake_year='2027',
            start_month='September', intake_month='September', comparison_basis='annual',
            study_year='1', study_period=proposal['study_period'], study_mode='full_time',
            delivery='on_campus', work_placement='false', campus=course.location, residency='INTL',
            duration=course.duration, duration_months=str(int(course.duration.split()[0]) * 12),
        )
        if any(
            any(value.strip().casefold() != expected[key].casefold() for value in request.GET.getlist(key))
            for key in expected.keys() & request.GET.keys()
        ) or request.GET.get('intake_start'):
            return unavailable('Select the reviewed September 2027 full-time entry-year option.')
        result = unavailable('')
        result.update(
            fee_available=True, fee_verified=True, fee_verification_status='verified',
            tuition_fee=float(gross), scholarship=0.0, net_tuition=float(gross), tuition_deposit=None,
            currency='GBP', academic_year='2027/28', fee_basis='tuition_year_1',
            fee_label='International foundation-year tuition' if foundation else 'International entry-year tuition',
            fee_study_year=1, comparison_period='annual', study_period=proposal['study_period'],
            study_mode='full_time', delivery='on_campus', delivery_country='UK', campus=course.location,
            intake_year=2027, intake_month='September', fee_source_url=source.source_url,
            fee_note='Published tuition for the reviewed entry year. Confirm application availability for the exact route.',
            intake_status='application_option_advertised_individual_availability_unconfirmed',
            evidence_expires_on=source.raw_fees['evidence']['expires_on'],
            scholarship_info=FUNDING_NOTE, eligibility_questions={'scholarship': [], 'deposit': []},
            scholarship_calculation=dict(gross=float(gross), discount=0.0, net=float(gross),
                                         eligibility_location='scholarship_page', notes=[FUNDING_NOTE]),
            deposit_calculation=dict(available=False, amount=None, deadline=None, note=DEPOSIT_NOTE),
        )
        return result
    except (OSError, KeyError, ValueError, TypeError, AttributeError, StopIteration, TuitionSource.DoesNotExist):
        return unavailable('The reviewed Bournemouth fee scope needs rechecking.')
