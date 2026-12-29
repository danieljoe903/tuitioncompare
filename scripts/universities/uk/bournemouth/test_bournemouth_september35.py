"""Read-only checks of the installed Bournemouth comparison endpoint."""

import json
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve

from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bournemouth import guarded_september35 as guard
from app.scraping.uk.bournemouth import september35_connector, september45
from app.scraping.uk.bournemouth.commands import correct_bournemouth_january3 as january
from app.scraping.uk.bournemouth.commands import import_bournemouth_september35 as importer


API = '/api/compare-tuition/'
MONEY_FIELDS = (
    'tuition_fee', 'scholarship', 'net_tuition', 'tuition_deposit',
    'scholarship_calculation', 'deposit_calculation',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_held(result):
    require(result.get('fee_available') is False, 'Expected fee_available=false.')
    exposed = [key for key in MONEY_FIELDS if result.get(key) is not None]
    require(not exposed, 'Unexpected values in ' + ', '.join(exposed))


def check_fee(result, row, expires):
    proposal = row['documentary_proposal']
    amount = Decimal(proposal['gross_tuition_gbp'])
    require(result.get('fee_available') is True, 'Expected the reviewed fee to be available.')
    for key in ('tuition_fee', 'net_tuition', 'scholarship'):
        expected = Decimal(0) if key == 'scholarship' else amount
        require(Decimal(str(result.get(key))) == expected, f'{key} differs from {expected}.')
    expected = dict(
        fee_verified=True, currency='GBP', academic_year='2027/28', intake_year=2027,
        intake_month='September', fee_basis='tuition_year_1', comparison_period='annual',
        fee_study_year=1, study_period=proposal['study_period'], study_mode='full_time',
        fee_source_url=row['official_course_url'], evidence_expires_on=expires.isoformat(),
        eligibility_questions={'scholarship': [], 'deposit': []}, tuition_deposit=None,
    )
    for key, value in expected.items():
        require(result.get(key) == value, f'{key} differs from {value!r}.')
    deposit = result.get('deposit_calculation')
    require(isinstance(deposit, dict) and deposit.get('available') is False
            and deposit.get('amount') is None and deposit.get('deadline') is None,
            'Unexpected applicant deposit quote.')


def verify():
    root = Path(settings.BASE_DIR)
    require(september35_connector.connected(root), 'Bournemouth September comparison guard is missing.')
    plan = september45.load_plan(root)
    proposals = [row for row in plan['records'] if row['documentary_proposal']]
    holds = [row for row in plan['records'] if not row['documentary_proposal']]
    require(len(proposals) == 35 and len(holds) == 10, 'Expected 35 proposals and 10 holds.')
    endpoint = resolve(API)
    factory = RequestFactory()
    calls = 0
    failures = []

    def scenario(course, label, check, **overrides):
        nonlocal calls
        cid = course['course_id']
        query = dict(destination='UK', programme=course['level'],
                     subject=course['title'], comparison_basis='annual')
        query.update(overrides)
        request = factory.get(API, query)
        request.session = {}
        calls += 1
        try:
            response = endpoint.func(request, *endpoint.args, **endpoint.kwargs)
            require(response.status_code == 200, f'HTTP {response.status_code}.')
            results = json.loads(response.content)['results']
            matched = [row for row in results if row['course_id'] == cid]
            require(len(matched) == 1, f'Expected one result for {cid}, found {len(matched)}.')
            check(matched[0])
        except (ValueError, KeyError, TypeError, InvalidOperation) as exc:
            failures.append(f'{cid} [{label}] {exc}')

    connection.ensure_connection()
    current_quotes = 0
    historical_checks = 0
    with connection.execute_wrapper(readonly):
        today = guard.today_local()
        before, state = importer.read_state(plan, proposals, root, today)
        require(state == 'already_imported', 'Expected the 35 committed fees and their matching receipts.')
        sources = {row['tuition_id']: row for row in before['sources']}
        courses = {row['course_id']: row for row in before['courses']}
        for row in proposals:
            course = courses[row['course_id']]
            source = sources[row['documentary_proposal']['intl_tuition_id']]
            evidence = source['raw_fees']['evidence']
            expires = date.fromisoformat(evidence['expires_on'])
            fresh = guard.evidence_valid(plan, row, evidence, today, require_fresh=True)

            def exact_fee(result):
                check_fee(result, row, expires)

            if fresh:
                scenario(course, 'current annual fee', exact_fee)
                current_quotes += 1
                check_day = today
            else:
                scenario(course, 'current expired fee', check_held)
                check_day = max(date.fromisoformat(item['checked_on']) for item in evidence['sources'].values())
                with patch.object(guard, 'today_local', return_value=check_day):
                    scenario(course, 'historical annual fee', exact_fee)
                historical_checks += 1

            with patch.object(guard, 'today_local', return_value=check_day):
                for key, value in (
                    ('comparison_basis', 'programme_total'), ('study_year', '2'),
                    ('intake_year', '2028'), ('intake_month', 'January'),
                    ('study_mode', 'part_time'), ('work_placement', 'true'),
                    ('delivery', 'online'), ('residency', 'EU'),
                ):
                    scenario(course, f'mismatched {key}', check_held, **{key: value})
            with patch.object(guard, 'today_local', return_value=expires + timedelta(days=1)):
                scenario(course, 'day after receipt expiry', check_held)

        for cid in [row['course_id'] for row in holds] + sorted(january.IDS):
            for basis in ('annual', 'programme_total'):
                scenario(courses[cid], f'held {basis}', check_held, comparison_basis=basis)

        after, state = importer.read_state(plan, proposals, root, today)
        require((after, state) == (before, 'already_imported'), 'Bournemouth data changed during the check.')

    if failures:
        raise ValueError(f'{len(failures)} of {calls} comparison calls failed:\n' + '\n'.join(failures))
    print(
        f'PASS: {calls} comparison API calls. '
        f'Current annual quotes: {current_quotes}/35. '
        f'Historical fee checks: {historical_checks}/35. '
        'All 10 September and 3 January holds confirmed. No database writes or source refresh.'
    )


verify()
