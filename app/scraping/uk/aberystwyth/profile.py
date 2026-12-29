"""Course facts needed to match Aberystwyth's published award tiers."""

import re
import unicodedata


def _key(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()
    return " ".join(value.split())


HUMANITIES_SUBJECTS = {
    "art", "arts", "business", "business and management", "management",
    "accounting", "finance", "economics", "marketing", "education",
    "english", "english and creative writing", "creative writing",
    "history", "history and welsh history", "welsh history",
    "international politics", "politics", "information studies",
    "law", "law and criminology", "criminology", "modern languages",
    "theatre film and television", "theatre film television", "film and television",
    "welsh and celtic studies", "welsh celtic studies", "welsh",
}

SCIENCE_SUBJECTS = {
    "computer science", "geography", "geography and earth science",
    "earth science", "life sciences", "biology", "mathematics", "maths",
    "physics", "psychology", "engineering management",
}


def aberystwyth_course_profile(course):
    """Return only course facts that can be read from the saved route itself.

    Unknown subject/mode values deliberately remain ``None`` so the award
    calculator does not guess a course tier or assume an online programme is
    eligible.
    """
    result = {
        "aber_subject_group": None,
        "aber_degree_band": None,
        "aber_course_eligible": None,
        "aber_grad_course_eligible": None,
    }

    title = _key(getattr(course, "title", ""))
    subject_obj = getattr(course, "subject", None)
    subject = _key(getattr(subject_obj, "name", ""))
    if "mba" in title.split():
        result["aber_subject_group"] = "mba"
    elif subject in HUMANITIES_SUBJECTS:
        result["aber_subject_group"] = "humanities"
    elif subject in SCIENCE_SUBJECTS:
        result["aber_subject_group"] = "sciences"

    level = str(getattr(course, "level", "")).upper()
    if level in {"UG", "TOPUP"}:
        result["aber_degree_band"] = "undergraduate"
    elif level in {"PG", "PGT", "MRES"}:
        if re.search(r"\b(phd|mphil|llm by research|doctor of philosophy)\b", title):
            result["aber_degree_band"] = "postgraduate_research"
        elif "dprof" in title or "professional doctorate" in title:
            result["aber_degree_band"] = None
        else:
            result["aber_degree_band"] = "postgraduate_taught"

    location = _key(getattr(course, "location", ""))
    url = _key(getattr(course, "course_url", ""))
    exclusion_terms = (
        "veterinary science", "adult nursing", "nursing adult",
        "mental health nursing", "nursing mental health",
        "distance learning", "online", "overseas",
    )
    if any(term in title or term in location or term in url for term in exclusion_terms):
        result["aber_course_eligible"] = False
    elif location and location not in {"unknown", "not specified", "tbc", "n a"}:
        result["aber_course_eligible"] = True

    # Aber Grad permits a specific list of distance-learning programmes in
    # addition to campus-based postgraduate courses. Only exact title matches
    # from that published list are treated as eligible; other remote routes
    # remain unknown/ineligible for automatic net-fee calculation.
    grad_distance_courses = {
        "msc sustainable agriculture", "mres agriculture",
        "dag agriculture", "msc agrifood innovation",
        "mres agrifood innovation", "ucert livestock science",
        "ucert animal science", "ma archives and records management",
        "ma information and library studies", "execmba management",
    }
    distance_route = any(term in title or term in location or term in url for term in (
        "distance learning", "online", "overseas",
    ))
    if distance_route:
        normalized_title = re.sub(r"\s+[a-z]\d+[a-z0-9]*$", "", title)
        result["aber_grad_course_eligible"] = normalized_title in grad_distance_courses
    elif location and location not in {"unknown", "not specified", "tbc", "n a"}:
        result["aber_grad_course_eligible"] = result["aber_degree_band"] in {
            "postgraduate_taught", "postgraduate_research",
        }
    return result
