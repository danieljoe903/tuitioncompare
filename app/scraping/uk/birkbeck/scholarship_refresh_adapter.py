"""Official-source scholarship refresh adapter for UK011.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources

UNIVERSITY_ID = 'UK011'
SOURCE_URLS = (
    'https://www.bbk.ac.uk/international/finance',
    'https://www.bbk.ac.uk/student-services/financial-support/international',
    'https://www.bbk.ac.uk/student-services/financial-support/',
)

def refresh(*, academic_year):
    snapshot = refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
    for item in snapshot.get('pending_offers', []):
        name = str(item.get('name', '')).casefold()
        if 'oncampus progression' in name:
            item['reason'] = (
                'Birkbeck publishes a £2,000 first-year fee reduction for eligible '
                'OnCampus foundation/IY1/Pre-Master progression, but its page says '
                'the 2026/27 details will be advertised when available. The current '
                'year-specific terms are therefore unconfirmed; keep pending.'
            )
        elif 'mimizuku' in name:
            item['reason'] = (
                'Birkbeck’s Mimizuku award is a subject-specific award, but the '
                'current evidence does not establish a year-specific tuition-fee '
                'deduction or amount for this course. Keep pending and do not change net tuition.'
            )
    return snapshot
