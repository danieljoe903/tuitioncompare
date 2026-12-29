"""Official-source scholarship refresh adapter for UK010.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.scholarship_refresh import ScholarshipEvidenceError

UNIVERSITY_ID = 'UK010'
SOURCE_URLS = (
    'https://www.bimm.ac.uk/international/fees-finance/',
    'https://www.bimm.ac.uk/fees-finance/',
)

def refresh(*, academic_year):
    try:
        return refresh_from_sources(
            UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
        )
    except ScholarshipEvidenceError as exc:
        raise ScholarshipEvidenceError(
            f'BIMM official fee/funding sources did not provide an unambiguous '
            f'{academic_year} tuition award with complete eligibility and amount. '
            f'Keep scholarship status pending and leave net tuition unchanged. Source detail: {exc}'
        ) from exc
