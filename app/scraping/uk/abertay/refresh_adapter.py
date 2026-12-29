"""Live course, intake, tuition and duration refresh adapter for UK001."""

from app.scraping.uk.refresh.verified_source_adapter import refresh_university


UNIVERSITY_ID = "UK001"


def refresh():
    return refresh_university(UNIVERSITY_ID)
