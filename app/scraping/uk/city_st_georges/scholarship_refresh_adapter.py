"""Official-source scholarship refresh adapter for UK020.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources

UNIVERSITY_ID = 'UK020'
SOURCE_URLS = (
    'https://www.citystgeorges.ac.uk/prospective-students/finance/funding',
    'https://www.citystgeorges.ac.uk/prospective-students/finance/funding/business-school-international-excellence-scholarship',
    'https://www.citystgeorges.ac.uk/prospective-students/finance/funding/presidents-international-scholarship',
    'https://www.bayes.citystgeorges.ac.uk/study/masters/funding-your-study/scholarships/',
    'https://www.bayes.citystgeorges.ac.uk/study/masters/funding-your-study/scholarships/general-msc-scholarships-and-fee-discounts-terms-and-conditions',
)

def refresh(*, academic_year):
    return refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
