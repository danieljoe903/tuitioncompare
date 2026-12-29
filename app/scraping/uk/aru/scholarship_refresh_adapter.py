"""Year-aware ARU alumni tuition award adapter.

Only ARU's published 2026/27 alumni rates are normalized here. The two course
types are kept separate because the amount and eligibility threshold differ.
"""

from bs4 import BeautifulSoup

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.verified_source_adapter import _fetch, _official_host

UNIVERSITY_ID = "UK003"
ALUMNI_URL = "https://www.aru.ac.uk/student-life/preparing-for-study/help-with-finances/scholarships/alumni-scholarship"
CHILDREN_BURSARY_URL = "https://www.aru.ac.uk/student-life/preparing-for-study/help-with-finances/scholarships/childrens-book-illustration-bursary"
CHILDREN_BURSARY_DOCX = "https://www.aru.ac.uk/-/media/Files/student-life/aru-childrens-book-illustration-bursary-and-mentorship-application-form.docx"
CHILDREN_BURSARY_PDF = "https://www.aru.ac.uk/-/media/Files/student-life/aru-childrens-book-illustration-inclusivity-bursary-application-form.pdf"
SOURCE_URLS = (
    "https://www.aru.ac.uk/international/international-scholarships/",
    "https://www.aru.ac.uk/international/international-scholarships/international-undergraduate-scholarship",
    "https://www.aru.ac.uk/international/international-scholarships/international-postgraduate-scholarship",
    "https://www.aru.ac.uk/international/international-scholarships/great-scholarship",
    "https://www.aru.ac.uk/student-life/preparing-for-study/help-with-finances/scholarships",
    ALUMNI_URL,
    CHILDREN_BURSARY_URL,
)
SUPPORTED_YEAR = "2026/27"


def refresh(*, academic_year):
    snapshot = refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
        ignore_urls=(CHILDREN_BURSARY_DOCX, CHILDREN_BURSARY_PDF),
    )
    if academic_year != SUPPORTED_YEAR:
        return snapshot

    try:
        html, digest, final_url = _fetch(
            ALUMNI_URL, _official_host("www.aru.ac.uk"), allow_pdf=False,
        )
    except Exception as exc:
        snapshot.setdefault("pending_sources", []).append({
            "url": ALUMNI_URL,
            "reason": f"ARU alumni award terms could not be checked: {type(exc).__name__}: {exc}",
        })
        return snapshot

    body = BeautifulSoup(html, "html.parser")
    text = " ".join(body.get_text(" ", strip=True).split())
    folded = text.casefold()
    required = (
        "20% off your fees", "£400 discount", "2026-27 academic year",
        "there's no need to apply", "conditional offer", "an aru alumnus",
        "student finance",
    )
    missing = [term for term in required if term.casefold() not in folded]
    if missing:
        snapshot.setdefault("pending_sources", []).append({
            "url": final_url,
            "reason": "ARU alumni terms changed; missing: " + ", ".join(missing),
        })
        return snapshot

    taught_eligibility = (
        "For an ARU alumnus starting a new postgraduate taught award in the "
        "first semester in 2026/27, from the UK or an EU/EEA group that remains "
        "eligible for student finance, with a 2:2 or above. Not available for "
        "degree apprenticeships, distance learning, applicants receiving HEE, "
        "GMC or NMC fee discounts, MA Social Work students receiving the NHS "
        "Social Work Bursary, or applicants receiving ARU's MBA Scholarship. "
        "No separate application; ARU assesses applicants and confirms eligibility "
        "with the conditional offer. Value: 20% of tuition in the first year for "
        "full-time study, or spread across both years for part-time study."
    )
    research_eligibility = (
        "For an ARU alumnus starting a new postgraduate research award in the "
        "first semester in 2026/27, from the UK or an EU/EEA group that remains "
        "eligible for student finance. Not available for degree apprenticeships, "
        "distance learning, applicants receiving HEE, GMC or NMC fee discounts, "
        "MA Social Work students receiving the NHS Social Work Bursary, or "
        "applicants receiving ARU's MBA Scholarship. No separate application; "
        "ARU assesses applicants and confirms eligibility with the conditional "
        "offer. Value: £400 in the first year for full-time study, or spread "
        "across both years for part-time study."
    )

    common = {
        "fee_status": ["HOME", "EU"],
        "aru_alumnus": [True],
        "aru_qualifying_previous_award": [True],
        "new_student": [True],
        "aru_first_semester": [True],
        "aru_student_finance_eligible": [True],
        "aru_course_excluded": [False],
        "aru_external_fee_discount": [False],
        "aru_social_work_nhs_bursary": [False],
        "aru_mba_scholarship": [False],
        "aru_alumni_award_confirmed": [True],
    }
    offers = snapshot.setdefault("offers", [])
    snapshot["pending_offers"] = [
        item for item in snapshot.get("pending_offers", [])
        if str(item.get("name", "")).casefold() != "alumni scholarship"
    ]
    for name, course_type, value, display, eligibility, extra, years in (
        (
            "Alumni Scholarship — Postgraduate Taught", "taught", "20.00",
            "20% off eligible tuition", taught_eligibility,
            {"aru_pg_taught_2_2_met": [True]}, [1, 2],
        ),
        (
            "Alumni Scholarship — Postgraduate Research", "research", "400.00",
            "£400 tuition discount", research_eligibility, {}, [1, 2],
        ),
    ):
        conditions = dict(common)
        conditions.update(extra)
        conditions["aru_course_type"] = [course_type]
        rules = {
            "benefit": "tuition",
            "kind": "percentage" if course_type == "taught" else "fixed",
            "value": value,
            "currency": "GBP",
            "academic_year": academic_year,
            "study_years": years,
            "conditions": conditions,
            # ARU assesses automatically but confirms the individual result in
            # the conditional offer; keep it conditional until that confirmation.
            "award_status": "conditional",
            "stacking": "exclusive",
            "compatible_ids": [],
            "percentage_basis": "original_tuition",
            "fee_basis_confirmed": True,
            "evidence_complete": True,
            "award_letter_required": False,
            "rules_status": "verified_candidate",
            "eligibility_questions": [],
        }
        if course_type == "research":
            # The published £400 is spread over two years for part-time
            # students, so only £200 belongs in each year's comparison.
            rules["amount_tiers"] = [
                {"kind": "fixed", "value": "400.00", "conditions": {"full_time": [True]}},
                {"kind": "fixed", "value": "200.00", "conditions": {"full_time": [False]}},
            ]
        offers.append({
            "name": name,
            "level": "PG",
            "award_type": "Tuition fee reduction",
            "award_value": display,
            "currency": "GBP",
            "eligibility": eligibility,
            "requirements": eligibility,
            "description": text[:10000],
            "deadline": None,
            "url": final_url,
            "source_sha256": digest,
            "rules": rules,
            "guaranteed_deductions": [],
        })

    # This is a competitive £10,000 cash bursary that may support either
    # tuition or living costs. It is not a published tuition fee discount, so
    # retain it in the pending review log instead of netting it from tuition.
    try:
        children_html, _, children_final_url = _fetch(
            CHILDREN_BURSARY_URL, _official_host("www.aru.ac.uk"), allow_pdf=False,
        )
        children_text = " ".join(
            BeautifulSoup(children_html, "html.parser").get_text(" ", strip=True).split()
        ).casefold()
        if all(term in children_text for term in (
            "£10,000", "living expenses or the tuition fees", "ma children’s book illustration",
            "3 august 2026", "application form",
        )):
            bursary_name = "Children's Book Illustration Inclusivity Bursary & Mentorship"
            snapshot["pending_offers"] = [
                item for item in snapshot.get("pending_offers", [])
                if str(item.get("name", "")).casefold() != bursary_name.casefold()
            ]
            snapshot.setdefault("pending_offers", []).append({
                "name": bursary_name,
                "level": "PG",
                "url": children_final_url,
                "source_urls": [children_final_url],
                "reason": (
                    "Official terms confirm a competitive £10,000 one-off cash bursary "
                    "that may support tuition or living costs, requires an application "
                    "and panel selection, and had a 3 August 2026 deadline. It is not a "
                    "guaranteed tuition deduction; retain for scholarship-page display "
                    "and do not change net tuition without an actual award and tuition allocation."
                ),
            })
    except Exception as exc:
        snapshot.setdefault("pending_sources", []).append({
            "url": CHILDREN_BURSARY_URL,
            "reason": f"ARU cash bursary remains pending because its official terms could not be checked: {type(exc).__name__}: {exc}",
        })
    return snapshot
