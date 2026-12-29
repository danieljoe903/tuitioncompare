"""Live refresh adapter registered for UK016."""

from app.scraping.uk.refresh.verified_source_adapter import refresh_university

UNIVERSITY_ID = "UK016"

def refresh():
    return refresh_university(UNIVERSITY_ID)
