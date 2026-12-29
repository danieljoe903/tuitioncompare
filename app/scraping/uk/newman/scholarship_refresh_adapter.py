"""Official-source scholarship refresh adapter for UK013.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.scholarship_refresh import ScholarshipEvidenceError

UNIVERSITY_ID = 'UK013'
SOURCE_URLS = (
    'https://newman.ac.uk/international-students/international-tuition-fees-and-scholarships/',
    'https://newman.ac.uk/international-students/',
)

def refresh(*, academic_year):
    try:
        return refresh_from_sources(
            UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
        )
    except ScholarshipEvidenceError as exc:
        if '403 Client Error' in str(exc):
            raise ScholarshipEvidenceError(
                f'Birmingham Newman official scholarship pages returned HTTP 403 '
                f'for {academic_year}. The current public listing describes automatic '
                '2026/27 fee reductions and a separate competitive GREAT award, but '
                'the scraper could not capture the official evidence. Keep pending '
                'until the official page can be fetched and verified; do not write a deduction.'
            ) from exc
        raise
