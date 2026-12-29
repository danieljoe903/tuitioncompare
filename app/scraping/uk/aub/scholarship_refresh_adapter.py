"""Official-source scholarship refresh adapter for UK005.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.scholarship_refresh import ScholarshipEvidenceError

UNIVERSITY_ID = 'UK005'
SOURCE_URLS = ('https://aub.ac.uk/international/international-scholarships/', 'https://aub.ac.uk/international/international-scholarships/international-undergraduate-and-postgraduate-scholarships')

def refresh(*, academic_year):
    try:
        snapshot = refresh_from_sources(
            UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
        )
    except ScholarshipEvidenceError as exc:
        if academic_year == "2027/28":
            raise ScholarshipEvidenceError(
                "AUB confirms a 2027/28 international undergraduate award of up to "
                "£5,000 for the first year only and a postgraduate award of up to "
                "£3,000 for January or September 2027 starts. Both require overseas "
                "fee status, an offer, a separate application, and successful selection; "
                "neither can be combined with another AUB financial award. The exact "
                "recipient amount is not public. Keep pending for scholarship-page "
                "display and do not deduct from net tuition before the award and exact "
                "amount are confirmed."
            ) from exc
        raise
    if academic_year == "2027/28":
        for item in snapshot.get("pending_offers", []):
            name = str(item.get("name", "")).casefold()
            if "undergraduate" in name or name == "international scholarship":
                item["reason"] = (
                    "AUB confirms a 2027/28 international undergraduate award of up to "
                    "£5,000, first year only. It requires an application after an offer, "
                    "overseas fee status, and a successful selection outcome; it cannot "
                    "be combined with another AUB financial award. The exact recipient "
                    "amount is not established by the public page. Keep for scholarship "
                    "page display and do not deduct from net tuition before the award "
                    "and exact amount are confirmed."
                )
            elif "postgraduate" in name:
                item["reason"] = (
                    "AUB confirms a 2027/28 international postgraduate award of up to "
                    "£3,000 for January or September 2027 starts. It requires an "
                    "application after an offer, overseas fee status, and a successful "
                    "selection outcome; it cannot be combined with another AUB financial "
                    "award. The exact recipient amount is not established by the public "
                    "page. Keep for scholarship page display and do not deduct from net "
                    "tuition before the award and exact amount are confirmed."
                )
    return snapshot
