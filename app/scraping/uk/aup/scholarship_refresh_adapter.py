"""Official-source scholarship refresh adapter for UK006.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.scholarship_refresh import ScholarshipEvidenceError

UNIVERSITY_ID = 'UK006'
SOURCE_URLS = (
    'https://www.aup.ac.uk/study/undergraduate/fees-financing-and-funding',
    'https://www.aup.ac.uk/study/postgraduate/fees-finance-funding',
    'https://clearing.aup.ac.uk/international/finance',
)

def refresh(*, academic_year):
    try:
        snapshot = refresh_from_sources(
            UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
        )
    except ScholarshipEvidenceError as exc:
        if academic_year == "2027/28":
            raise ScholarshipEvidenceError(
                "AUP's currently published £300 progression scholarship is a cash "
                "award scoped to Autumn 2026 direct progression from an eligible UAL "
                "qualification, not a 2027/28 tuition reduction. The public pages do "
                "not establish a 2027/28 tuition deduction. Keep pending and leave net "
                "tuition unchanged."
            ) from exc
        raise
    return snapshot
