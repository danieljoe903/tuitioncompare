"""Live refresh adapter registered for UK011."""

from app.scraping.uk.refresh.verified_source_adapter import refresh_university

UNIVERSITY_ID = "UK011"

def refresh():
    return refresh_university(UNIVERSITY_ID)
