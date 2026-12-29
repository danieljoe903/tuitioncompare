"""Official-source scholarship refresh adapter for UK012.

The BCU Graduate Scholarship is stored as a structured eligibility-conditioned
rule. The refresh never writes a universal Tuition deduction.
"""

from bs4 import BeautifulSoup

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.scholarship_refresh import ScholarshipEvidenceError
from app.scraping.uk.refresh.verified_source_adapter import _fetch, _official_host

UNIVERSITY_ID = 'UK012'
GRADUATE_URL = 'https://www.bcu.ac.uk/alumni/careers/graduate-scholarship'
SOURCE_URLS = (
    'https://www.bcu.ac.uk/international/fees-costs-and-scholarships',
    'https://www.bcu.ac.uk/international/fees-costs-and-scholarships/ug-scholarships',
    'https://www.bcu.ac.uk/international/fees-costs-and-scholarships/pg-scholarships',
    GRADUATE_URL,
)


def _graduate_offer(academic_year):
    html, digest, final_url = _fetch(
        GRADUATE_URL, _official_host('www.bcu.ac.uk'), allow_pdf=False,
    )
    text = ' '.join(BeautifulSoup(html, 'html.parser').get_text(' ', strip=True).split())
    folded = text.casefold()
    if academic_year.casefold() not in folded:
        raise ScholarshipEvidenceError(
            f'BCU Graduate Scholarship does not confirm {academic_year}.'
        )
    required = (
        '20% fee reduction', 'automatically awarded', 'first time',
        'self-funded', 'mres', 'phd', 'each year of study',
    )
    missing = [term for term in required if term.casefold() not in folded]
    if missing:
        raise ScholarshipEvidenceError(
            'BCU Graduate Scholarship terms changed; missing: ' + ', '.join(missing)
        )

    eligibility = (
        '20% reduction in tuition fees in each study year. For a BCU graduate '
        '(listed BCU degree or PGCE qualification) enrolling for the first time '
        'on an eligible Master’s degree, including MRes, or PhD in the stated '
        'academic year. Available to UK, EU and international self-funded '
        'students, including students with a postgraduate loan. Graduates from '
        '2012 onward are automatically awarded it after enrolment when eligible; '
        'pre-2012 graduates must contact BCU. Excludes CPD, partner '
        'franchise/validated courses, PGCE, postgraduate certificates/diplomas, '
        'graduate diplomas, and current BCU Erasmus students. Where another BCU '
        'scholarship applies, BCU awards the larger one.'
    )
    rules = {
        'benefit': 'tuition',
        'kind': 'percentage',
        'value': '20.00',
        'currency': 'GBP',
        'academic_year': academic_year,
        'study_years': [1, 2, 3, 4, 5, 6],
        'conditions': {
            'level': ['PG'],
            'fee_status': ['HOME', 'EU', 'INTL'],
            'bcu_graduate_eligible_award': [True],
            'bcu_first_eligible_postgraduate_enrolment': [True],
            'bcu_graduated_2012_or_later': [True],
            'bcu_course_eligible': [True],
            'self_funded': [True],
            'registration_conditions_met': [True],
        },
        'award_status': 'conditional',
        'stacking': 'exclusive',
        'compatible_ids': [],
        'percentage_basis': 'original_tuition',
        'fee_basis_confirmed': True,
        'evidence_complete': True,
        'award_letter_required': False,
        'rules_status': 'verified_candidate',
        'eligibility_questions': [
            {'key': 'bcu_graduate_eligible_award', 'type': 'boolean', 'question': 'Have you completed one of the BCU degrees or PGCE qualifications listed in the Graduate Scholarship terms?'},
            {'key': 'bcu_first_eligible_postgraduate_enrolment', 'type': 'boolean', 'question': 'Is this your first enrolment on an eligible Master’s, MRes or PhD qualification?'},
            {'key': 'bcu_graduated_2012_or_later', 'type': 'boolean', 'question': 'Did you graduate from BCU in 2012 or later?'},
            {'key': 'bcu_course_eligible', 'type': 'boolean', 'question': 'Is this course outside BCU’s listed Graduate Scholarship exclusions?'},
            {'key': 'registration_conditions_met', 'type': 'boolean', 'question': 'Have you enrolled and met the university registration conditions for this course?'},
        ],
    }
    return {
        'name': 'Graduate Scholarship',
        'level': 'PG',
        'award_type': 'Annual tuition fee reduction',
        'award_value': '20% per eligible year',
        'currency': 'GBP',
        'eligibility': eligibility,
        'requirements': 'Eligibility-conditioned. No separate scholarship application for eligible graduates from 2012 onward. Deduct only after the profile confirms every rule condition, including enrolment.',
        'description': eligibility,
        'deadline': None,
        'url': final_url,
        'source_sha256': digest,
        'rules': rules,
        'guaranteed_deductions': [],
    }


def refresh(*, academic_year):
    snapshot = refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
    if academic_year not in {'2026/27', '2027/28'}:
        return snapshot
    try:
        offer = _graduate_offer(academic_year)
    except Exception as exc:
        snapshot.setdefault('pending_sources', []).append({
            'url': GRADUATE_URL,
            'reason': f'BCU Graduate Scholarship mapping remains pending: {type(exc).__name__}: {exc}',
        })
        return snapshot
    snapshot['pending_offers'] = [
        item for item in snapshot.get('pending_offers', [])
        if str(item.get('name', '')).casefold() != 'graduate scholarship'
    ]
    snapshot['offers'] = [
        item for item in snapshot.get('offers', [])
        if str(item.get('name', '')).casefold() != 'graduate scholarship'
    ]
    snapshot.setdefault('offers', []).append(offer)
    return snapshot
