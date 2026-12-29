"""Dated portal evidence stored alongside the original September fee receipt."""

OBSERVED_ON = "2026-11-13"
PORTAL_URL = "https://cis.cardiffmet.ac.uk/IOOA/Application/Create"
INTAKE_LABEL = "Year 1 Full Time September 2027"
STATUS = "international_portal_intake_selectable"
KEY = "international_portal_observation"
DISPLAY_NOTE = (
    "September 2027 intake selectable in the international application portal on 13 November 2026. "
    "Check with Cardiff Met for the current application deadline and place availability."
)


def observation(course_id):
    return {
        "course_id": course_id,
        "status": STATUS,
        "observed_on": OBSERVED_ON,
        "portal_url": PORTAL_URL,
        "intake_label": INTAKE_LABEL,
        "evidence_type": "reviewed_signed_in_screenshots",
        "application_deadline_confirmed": False,
        "place_availability_confirmed": False,
    }
