"""Official-source scholarship refresh adapter for UK018.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources

UNIVERSITY_ID = 'UK018'
SOURCE_URLS = ('https://www.cardiffmet.ac.uk/international-students/fees-and-finance/international-scholarships/', 'https://www.cardiffmet.ac.uk/support/fees-and-finance/bursaries-and-scholarships/')

def refresh(*, academic_year):
    return refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
