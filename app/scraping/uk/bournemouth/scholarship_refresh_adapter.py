"""Official-source scholarship refresh adapter for UK014.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources

UNIVERSITY_ID = 'UK014'
SOURCE_URLS = (
    'https://www.bournemouth.ac.uk/scholarships',
    'https://www.bournemouth.ac.uk/study/undergraduate/fees-funding/scholarships/international-student-scholarships',
    'https://www1.bournemouth.ac.uk/study/postgraduate/fees-funding/scholarships/international-student-scholarships',
    'https://www1.bournemouth.ac.uk/study/postgraduate/fees-funding/postgraduate-fee-discounts',
    'https://www.bournemouth.ac.uk/study/international/international-fees-scholarship-information',
)

def refresh(*, academic_year):
    return refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
