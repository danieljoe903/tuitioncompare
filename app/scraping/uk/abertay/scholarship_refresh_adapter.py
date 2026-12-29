"""Year-aware Abertay scholarship adapter.

Awards selected at Abertay's discretion are recorded with their published
eligibility and maximum annual value. They are never written as universal
tuition deductions; a confirmed award is required by the calculation rule.
"""

import re

from bs4 import BeautifulSoup

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.verified_source_adapter import _fetch, _official_host

UNIVERSITY_ID = "UK001"
INDEX_URL = "https://www.abertay.ac.uk/study-apply/money-fees-and-funding/scholarships/"
DEAN_URL = INDEX_URL + "deans-scholarship/"
PRINCIPAL_URL = INDEX_URL + "principals-excellence-scholarship-global/"
IB30_URL = INDEX_URL + "abertay-ib30plus-scholarship/"
TURKIYE_URL = INDEX_URL + "abertay-tuerkiye-scholarship/"
SOURCE_URLS = (INDEX_URL, DEAN_URL, PRINCIPAL_URL, IB30_URL, TURKIYE_URL)
SUPPORTED_YEARS = {"2026/27", "2027/28"}


def _page(url):
    html, digest, final_url = _fetch(
        url, _official_host("www.abertay.ac.uk"), allow_pdf=False,
    )
    text = " ".join(BeautifulSoup(html, "html.parser").get_text(" ", strip=True).split())
    return text, digest, final_url


def _offer(*, name, level, amount, display, url, digest, academic_year,
           conditions, eligibility, discretionary=False, years=range(1, 5)):
    confirmation_note = (
        " The award is discretionary and must be confirmed by Abertay."
        if discretionary else
        " Abertay must confirm the award and actual amount."
    )
    return {
        "name": name,
        "level": level,
        "award_type": (
            "Discretionary annual tuition fee scholarship"
            if discretionary else "Annual tuition fee scholarship"
        ),
        "award_value": display,
        "currency": "GBP",
        "eligibility": eligibility,
        "requirements": (
            eligibility + confirmation_note +
            " Do not include it in net tuition until the actual amount is confirmed."
        ),
        "description": eligibility,
        "deadline": None,
        "url": url,
        "source_sha256": digest,
        "rules": {
            "benefit": "tuition",
            "kind": "fixed_maximum",
            "value": amount,
            "currency": "GBP",
            "academic_year": academic_year,
            "study_years": list(years),
            "conditions": conditions,
            "award_status": "conditional",
            "stacking": "exclusive",
            "compatible_ids": [],
            "percentage_basis": "original_tuition",
            "fee_basis_confirmed": True,
            "evidence_complete": True,
            "award_letter_required": False,
            "rules_status": "verified_candidate",
            "eligibility_questions": [
                {"key": key, "question": question, "type": "boolean"}
                for key, question in (
                    ("award_confirmed", "Has Abertay confirmed that you have been awarded this scholarship?"),
                    ("award_amount_confirmed", "Does Abertay's confirmation state the annual award amount shown here?"),
                    ("academic_conditions_met", "Have you met all academic conditions attached to your Abertay offer?"),
                    ("abertay_region_eligible", "Are you from a region listed as eligible for this Abertay award?"),
                    ("abertay_turkiye_domicile_or_nationality", "Are you domiciled in Türkiye or a Turkish national?"),
                    ("abertay_turkiye_qualification_confirmed", "Does your qualification meet one of Abertay's published Türkiye scholarship routes?"),
                )
                if key in conditions
            ],
        },
        # These awards are selective and up to a published cap. Never write a
        # shared Tuition.scholarship amount from the scholarship page alone.
        "guaranteed_deductions": [],
    }


def refresh(*, academic_year):
    snapshot = refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
    if academic_year not in SUPPORTED_YEARS:
        return snapshot

    specs = (
        {
            "url": DEAN_URL,
            "name": "Dean's Scholarship",
            "amount": "5000.00",
            "display": "Up to £5,000/year; award confirmation required",
            "required": ("£5,000 per year", "international (overseas) fee paying", "full-time undergraduate", "postgraduate taught", "discretion"),
            "discretionary": True,
            "levels": ("UG", "PG"),
            "base_conditions": {
                "fee_status": ["INTL"], "full_time": [True],
                "study_mode": ["on_campus"],
                "new_student": [True], "offer_received": [True],
                "academic_conditions_met": [True],
                "abertay_region_eligible": [True], "award_confirmed": [True],
                "award_amount_confirmed": [True],
            },
            "eligibility": (
                "For new international (overseas fee-paying) students from the "
                "regions listed by Abertay, holding a full-time on-campus UG or "
                "PG taught offer for 2026/27 or 2027/28 and meeting its academic "
                "conditions. Abertay selects recipients at its discretion and "
                "notifies successful applicants by email. Published value is up "
                "to £5,000 per year for up to four years; confirm the award before "
                "using a deduction."
            ),
        },
        {
            "url": PRINCIPAL_URL,
            "name": "Principal's Excellence Scholarship - Global",
            "amount": "7000.00",
            "display": "Up to £7,000/year; award confirmation required",
            "required": ("£7,000 per year", "international (overseas) fee status", "full-time undergraduate", "postgraduate taught", "discretion"),
            "discretionary": True,
            "levels": ("UG", "PG"),
            "base_conditions": {
                "fee_status": ["INTL"], "full_time": [True],
                "study_mode": ["on_campus"],
                "new_student": [True], "offer_received": [True],
                "academic_conditions_met": [True],
                "abertay_region_eligible": [True], "award_confirmed": [True],
                "award_amount_confirmed": [True],
            },
            "eligibility": (
                "For new international (overseas fee-status) students from the "
                "regions listed by Abertay, holding a full-time on-campus UG or "
                "PG taught offer for 2026/27 or 2027/28 and meeting its academic "
                "conditions. Selection is discretionary and successful applicants "
                "are notified by email. Published value is up to £7,000 per year "
                "for up to four years; confirm the award before using a deduction."
            ),
        },
        {
            "url": IB30_URL,
            "name": "Abertay IB30+ Scholarship",
            "amount": "7000.00",
            "display": "Up to £7,000/year; award confirmation required",
            "required": ("£7,000 per year", "30 or more", "international (overseas) fee status", "international baccalaureate diploma programme", "full-time undergraduate"),
            "discretionary": False,
            "levels": ("UG",),
            "base_conditions": {
                "fee_status": ["INTL"], "full_time": [True],
                "study_mode": ["on_campus"],
                "new_student": [True], "offer_received": [True],
                "academic_conditions_met": [True], "ibdp_30_points": [True],
                "award_confirmed": [True], "award_amount_confirmed": [True],
            },
            "eligibility": (
                "For new international students studying full-time on campus "
                "in an undergraduate degree, achieving at least 30 points in "
                "the International Baccalaureate Diploma Programme and meeting "
                "the academic conditions attached to the offer. Abertay assesses "
                "applicants and notifies successful recipients by email. The "
                "published value is up to £7,000 per year for up to four years; "
                "confirm the award before using a deduction. IBCP applicants are "
                "considered case by case and are not included in this standard rule."
            ),
        },
        {
            "url": TURKIYE_URL,
            "name": "Abertay Türkiye Scholarship",
            "amount": "5000.00",
            "display": "Up to £5,000/year; award confirmation required",
            "required": (
                "up to £5,000 per year", "national of Türkiye",
                "self-funding new international", "lise diplomasi", "ibdp",
                "us high school diploma", "bachelor's degree", "2026/27",
                "2027/28", "full-time undergraduate", "postgraduate taught",
            ),
            "discretionary": False,
            "levels": ("UG", "PG"),
            "base_conditions": {
                "fee_status": ["INTL"], "full_time": [True],
                "study_mode": ["on_campus"], "self_funded": [True],
                "new_student": [True], "offer_received": [True],
                "academic_conditions_met": [True],
                "abertay_turkiye_domicile_or_nationality": [True],
                "abertay_turkiye_qualification_confirmed": [True],
                "award_confirmed": [True], "award_amount_confirmed": [True],
            },
            "eligibility": (
                "For self-funded international applicants domiciled in or "
                "nationals of Türkiye, with a full-time on-campus UG or PG taught "
                "offer for 2026/27 or 2027/28 and all academic offer conditions "
                "met. Accepted routes include the listed Turkish Lise diplomas "
                "with required scores, IBDP with at least 28 points, US High "
                "School Diploma with GPA 3.0 and required subject grades, or a "
                "related bachelor's degree with GPA 2.8 or 75%. Award is up to "
                "£5,000 per year for up to four years. If combined with the "
                "Abertay International Scholarship, the official combined annual "
                "maximum remains £5,000 (£3,000 plus £2,000); do not add the two "
                "records. Confirm the award and actual amount before deduction."
            ),
        },
    )

    pages = {}
    for spec in specs:
        try:
            text, digest, final_url = _page(spec["url"])
        except Exception as exc:
            snapshot.setdefault("pending_sources", []).append({
                "url": spec["url"],
                "reason": f"Abertay award terms could not be checked: {type(exc).__name__}: {exc}",
            })
            continue
        folded = text.casefold()
        missing = [term for term in spec["required"] if term.casefold() not in folded]
        if not re.search(r"2026/27.{0,80}2027/28|2027/28.{0,80}2026/27", folded):
            missing.append("explicit 2026/27 and 2027/28 intake years")
        if missing:
            snapshot.setdefault("pending_sources", []).append({
                "url": final_url,
                "reason": "Abertay published terms changed; missing: " + ", ".join(missing),
            })
            continue
        pages[spec["name"]] = (spec, text, digest, final_url)

    aliases = {name.casefold() for name in (spec["name"] for spec in specs)}
    offers = snapshot.setdefault("offers", [])
    snapshot["pending_offers"] = [
        item for item in snapshot.get("pending_offers", [])
        if str(item.get("name", "")).casefold() not in aliases
    ]
    for spec, text, digest, final_url in pages.values():
        for level in spec["levels"]:
            conditions = dict(spec["base_conditions"])
            conditions["level"] = [level]
            offers.append(_offer(
                name=spec["name"], level=level, amount=spec["amount"],
                display=spec["display"], url=final_url, digest=digest,
                academic_year=academic_year, conditions=conditions,
                eligibility=spec["eligibility"],
                discretionary=spec["discretionary"],
            ))
    return snapshot
