"""Live refresh adapter registered for UK004."""

from app.scraping.uk.refresh.verified_source_adapter import refresh_university

UNIVERSITY_ID = "UK004"

def refresh():
    return refresh_university(UNIVERSITY_ID)
