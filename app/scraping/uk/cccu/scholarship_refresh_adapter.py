"""Official-source scholarship refresh adapter for UK017.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources

UNIVERSITY_ID = 'UK017'
SOURCE_URLS = ('https://www.canterbury.ac.uk/study-here/fees-and-funding/scholarships-and-bursaries',)

def refresh(*, academic_year):
    return refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
