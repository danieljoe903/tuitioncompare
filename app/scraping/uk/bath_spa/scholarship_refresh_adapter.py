"""Official-source scholarship refresh adapter for UK009.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources

UNIVERSITY_ID = 'UK009'
SOURCE_URLS = ('https://www.bathspa.ac.uk/students/student-finance/scholarships-and-bursaries/',)

def refresh(*, academic_year):
    snapshot = refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
    for item in snapshot.get('pending_offers', []):
        name = str(item.get('name', '')).casefold()
        if 'professional placement year bursary' in name:
            item['reason'] = (
                'Bath Spa publishes a £500–£1,500 bursary to support a professional '
                'placement year. The public listing does not establish a tuition-fee '
                'reduction or this applicant’s awarded amount. Keep for scholarship-page '
                'display; do not subtract it from tuition.'
            )
        elif name == 'bath spa bursary':
            item['reason'] = (
                'Bath Spa’s 2026/27 Bursary is a means-tested Home undergraduate '
                'support award (household income and Student Finance assessment apply). '
                'Its published support is not a universal course tuition deduction. '
                'Keep it out of net tuition unless an individual tuition allocation is confirmed.'
            )
        elif 'hall commonwealth' in name or 'royal commonwealth' in name:
            item['reason'] = (
                'This is a competitive Commonwealth award with a separate application '
                'and panel decision. The listing does not establish a guaranteed '
                'course-level tuition deduction for this applicant. Keep pending until '
                'the recipient and tuition allocation are confirmed.'
            )
        else:
            item['reason'] = (
                'This Bath Spa award has award-specific eligibility, funding purpose, '
                'or recipient amount that the current refresh cannot safely normalize '
                'as a guaranteed tuition deduction. Keep pending for scholarship-page '
                'review; leave net tuition unchanged.'
            )
    return snapshot
