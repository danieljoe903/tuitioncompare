"""Official-source scholarship refresh adapter for UK004.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.scholarship_refresh import ScholarshipEvidenceError

UNIVERSITY_ID = 'UK004'
SOURCE_URLS = ('https://arden.ac.uk/international-students/scholarships-funding', 'https://arden.ac.uk/studying-with-us/fees-and-funding/all-scholarships')

def refresh(*, academic_year):
    try:
        return refresh_from_sources(
            UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
        )
    except ScholarshipEvidenceError as exc:
        # The live Arden pages distinguish dated offers from scholarships.
        # The 2026/27 anniversary competition had an application deadline of
        # 27 November 2026 and up to ten full-fee awards; it is not a standard
        # tuition discount that can be inferred for every student. Keep it in
        # the pending report until the individual result is confirmed. Current
        # regional offers are separately scoped to named 2026/27 intakes.
        if academic_year == "2026/27":
            raise ScholarshipEvidenceError(
                "Arden 2026/27 evidence is intake-specific. The 10th Anniversary "
                "full-fee competition required a separate application by "
                "27 November 2026 and awards up to ten recipients; no individual "
                "award is confirmed here. Other current UK international offers "
                "are for November 2026, February 2027, or May 2027. Keep pending; "
                "do not create a universal net-fee deduction."
            ) from exc
        raise
