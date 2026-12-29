"""Live refresh adapter registered for UK006."""

from app.scraping.uk.refresh.verified_source_adapter import refresh_university

UNIVERSITY_ID = "UK006"

def refresh():
    return refresh_university(UNIVERSITY_ID)
