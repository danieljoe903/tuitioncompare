"""Official-source scholarship refresh adapter for UK019.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources

UNIVERSITY_ID = 'UK019'
SOURCE_URLS = ('https://www.cardiff.ac.uk/study/international/funding-and-fees/international-scholarships', 'https://www.cardiff.ac.uk/study/postgraduate/funding/scholarships/')

def refresh(*, academic_year):
    return refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
