"""Official-source scholarship refresh adapter for UK008.

Bangor's general Dean's scholarship page confirms award values and conditions
but is not year-specific. The shared extractor therefore keeps its named
awards pending until Bangor publishes an explicit academic-year scope. This
avoids assigning a current web page to a guessed fee year.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources


UNIVERSITY_ID = "UK008"
SOURCE_URLS = (
    "https://www.bangor.ac.uk/international/future/international-scholarship",
    "https://www.bangor.ac.uk/international/scholarship",
    "https://www.bangor.ac.uk/student-finance/scholarships",
    "https://www.bangor.ac.uk/international/future/deans-scholarship",
)


def refresh(*, academic_year):
    snapshot = refresh_from_sources(
        UNIVERSITY_ID,
        academic_year=academic_year,
        source_urls=SOURCE_URLS,
    )
    for item in snapshot.get("pending_offers", []):
        name = str(item.get("name", "")).casefold()
        if name in {"deans scholarship", "heads of school scholarship"}:
            item["reason"] = (
                "Bangor's international award page publishes percentage/amount "
                "information, but it does not confirm a complete 2026/27 award rule "
                "for this applicant group and course. The refreshed source also does "
                "not establish all eligibility and stacking conditions. Keep the "
                "published award on the scholarship page; do not apply a universal "
                "deduction until the year and applicant award are confirmed."
            )
        elif "postgrad solutions" in name:
            item["reason"] = (
                "External Postgrad Solutions bursary: the Bangor page does not publish "
                "a Bangor-funded tuition reduction or a guaranteed recipient amount. "
                "Keep as a scholarship-page reference only; do not change net tuition."
            )
        elif "canadian centennial" in name:
            item["reason"] = (
                "The Canadian Centennial Scholarship Fund is an external competitive "
                "award. The current Bangor source does not establish a confirmed "
                "tuition allocation or recipient amount for this fee year. Keep pending; "
                "do not deduct it from tuition."
            )
    return snapshot
