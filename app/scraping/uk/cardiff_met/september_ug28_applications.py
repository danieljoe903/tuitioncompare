"""Load and build the pinned September undergraduate application evidence."""

from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

from .commands.preview_cardiff_met_september_ug28 import require

APPLICATION_KEY = "september_ug28_application"
STATUS = "ucas_route_published"
LABEL = "September 2027 UCAS route published"

EVIDENCE_PATH = Path("data/universities/uk/cardiff_met/september-ug28-application-review.json")
EVIDENCE_SHA256 = "55902ffe5b4fbf858d7e0a3cb043daa3526b0e6b0958b45b2663fdc40d309ccc"


def load_review(root):
    raw = (root / EVIDENCE_PATH).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == EVIDENCE_SHA256, "The reviewed UCAS evidence differs.")
    return json.loads(raw)


def ucas_listing_id(url):
    parsed = urlsplit(url)
    path = parsed.path.strip("/").split("/")
    require(parsed.scheme == "https" and parsed.netloc == "www.ucas.com"
            and len(path) >= 3 and path[:2] == ["explore", "courses"],
            f"Unexpected UCAS listing URL: {url}")
    return path[2]


def application_observation(review, course_id):
    return {
        "course_id": course_id,
        "status": STATUS,
        "label": LABEL,
        "evidence_sha256": EVIDENCE_SHA256,
        "reviewed_on_lagos": review["reviewed_on_lagos"],
        "intake": review["intake"],
        **review["records"][course_id],
        "ucas_institution_code": review["ucas"]["institution_code"],
        "ucas_equal_consideration_deadline": review["ucas"]["equal_consideration_deadline"],
        "ucas_calendar_url": review["ucas"]["calendar_url"],
        "cardiff_met_international": review["cardiff_met_international"],
        "course_vacancies_confirmed": None,
        "direct_portal_selectable_confirmed": None,
        "confirmed_course_start_day": None,
    }


def saved_application(source, review, course_id):
    if APPLICATION_KEY not in source.raw_fees:
        return None
    saved = source.raw_fees[APPLICATION_KEY]
    require(saved == application_observation(review, course_id),
            f"{course_id} has application evidence drift.")
    return saved
