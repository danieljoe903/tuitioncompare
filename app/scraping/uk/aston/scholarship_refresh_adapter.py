"""Official-source scholarship refresh adapter for UK007.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.scholarship_refresh import ScholarshipEvidenceError

UNIVERSITY_ID = 'UK007'
SOURCE_URLS = (
    'https://www.aston.ac.uk/international-students/international-fees-and-funding/international-scholarships',
    'https://www.aston.ac.uk/international-students/international-fees-and-funding/undergraduate-international-community',
    'https://www.aston.ac.uk/international-students/international-fees-and-funding/postgraduate-international-community',
    'https://www.aston.ac.uk/study/undergraduate/fees-funding-and-scholarships',
)

def refresh(*, academic_year):
    try:
        return refresh_from_sources(
            UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
        )
    except ScholarshipEvidenceError as exc:
        if "403 Client Error" in str(exc):
            raise ScholarshipEvidenceError(
                f"Aston official scholarship pages returned HTTP 403 during the "
                f"{academic_year} refresh. This is an access/fetch failure, not "
                "evidence that awards ended or have zero value. Keep the affected "
                "awards pending and do not change net tuition."
            ) from exc
        raise
