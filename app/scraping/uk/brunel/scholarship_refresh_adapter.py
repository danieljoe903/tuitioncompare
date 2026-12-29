"""Official-source scholarship refresh adapter for UK015.

This university-specific module keeps its scholarship source URLs beside the
university scraper. The shared parser refuses unconfirmed year/amount changes.
"""

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.verified_source_adapter import _fetch, _official_host
from bs4 import BeautifulSoup
import hashlib
import re
from datetime import date

from app.models import Course

UNIVERSITY_ID = 'UK015'
PG_EXCELLENCE_URL = 'https://www.brunel.ac.uk/scholarships/vice-chancellors-postgraduate-international-excellence-award-terms-and-conditions-202728'
PG_BURSARY_URL = 'https://www.brunel.ac.uk/scholarships/the-postgraduate-international-bursary-terms-and-conditions-202728'
SANCTUARY_URL = 'https://www.brunel.ac.uk/scholarships/brunel-sanctuary-scholarship-terms-and-conditions'
CSC_URL = 'https://www.brunel.ac.uk/scholarships/brunel-university-of-london-and-the-china-scholarship-council-phd-scholarship'
UG_EXCELLENCE_URL = 'https://www.brunel.ac.uk/scholarships/the-vice-chancellors-undergraduate-excellence-award'
SOURCE_URLS = (
    'https://www.brunel.ac.uk/scholarships/home',
    'https://www.brunel.ac.uk/international/fees-and-funding',
    PG_EXCELLENCE_URL,
    PG_BURSARY_URL,
    SANCTUARY_URL,
    CSC_URL,
    UG_EXCELLENCE_URL,
)

def refresh(*, academic_year):
    snapshot = refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )
    if academic_year != "2027/28":
        return snapshot

    pages = {}
    for key, url in (
        ("excellence", PG_EXCELLENCE_URL),
        ("bursary", PG_BURSARY_URL),
        ("sanctuary", SANCTUARY_URL),
        ("csc", CSC_URL),
        ("ug_excellence", UG_EXCELLENCE_URL),
    ):
        try:
            html, digest, final_url = _fetch(
                url, _official_host("www.brunel.ac.uk"), allow_pdf=False,
            )
            plain = " ".join(BeautifulSoup(html, "html.parser").get_text(" ", strip=True).split())
            pages[key] = (plain, digest, final_url)
        except Exception as exc:
            snapshot.setdefault("pending_sources", []).append({
                "url": url,
                "reason": f"Brunel {key} award mapping pending: {type(exc).__name__}: {exc}",
            })

    offers = []
    specs = (
        {
            "key": "excellence",
            "name": "Vice Chancellor's Postgraduate International Excellence Award",
            "amount": "6000.00",
            "display": "£6,000 per eligible year",
            "required": ("2027/28", "£6,000", "2:1", "self-funded", "postgraduate taught", "£5,000", "deposit"),
            "conditions": {
                "fee_status": ["INTL"], "level": ["PG", "MRES"], "full_time": [True],
                "self_funded": [True], "offer_received": [True],
                "pg_2_1_equivalent_met": [True], "deposit_paid_by_deadline": [True],
            },
            "question_set": [
                ("pg_2_1_equivalent_met", "Do you meet Brunel's minimum UK 2:1 equivalent requirement?"),
                ("deposit_paid_by_deadline", "Did Brunel receive your £5,000 course deposit by the applicable scholarship deadline?"),
            ],
            "requirements": "Full-time PGT/MRes; overseas fee-paying and self-funded; offer received; minimum UK 2:1 equivalent; £5,000 deposit received by the September or January advisory deadline. Automatically assessed; award is exclusive of other Brunel scholarships except stated policy exceptions.",
        },
        {
            "key": "bursary",
            "name": "The Postgraduate International Bursary",
            "amount": "4000.00",
            "display": "£4,000 per eligible year",
            "required": ("2027/28", "£4,000", "2:2", "self-funded", "postgraduate taught", "£5,000", "deposit"),
            "conditions": {
                "fee_status": ["INTL"], "level": ["PG", "MRES"], "full_time": [True],
                "self_funded": [True], "offer_received": [True],
                "brunel_bursary_qualification_confirmed": [True],
                "deposit_paid_by_deadline": [True],
            },
            "question_set": [
                ("brunel_bursary_qualification_confirmed", "Has your qualification route been confirmed as eligible for Brunel's 2027/28 postgraduate international bursary?"),
                ("deposit_paid_by_deadline", "Did Brunel receive your £5,000 course deposit by the applicable scholarship deadline?"),
            ],
            "requirements": "Full-time PGT/MRes; overseas fee-paying and self-funded; offer received; UK 2:2 equivalent or one of the official listed qualification exceptions; £5,000 deposit received by the September or January advisory deadline. Automatically assessed; award is exclusive of other Brunel scholarships except stated policy exceptions.",
        },
    )
    for spec in specs:
        page = pages.get(spec["key"])
        if not page:
            continue
        plain, digest, final_url = page
        folded = plain.casefold()
        missing = [phrase for phrase in spec["required"] if phrase not in folded]
        if not re.search(
            r"\b(?:overseas fee[- ]paying|international students?|overseas students?)\b",
            folded,
        ):
            missing.append("international/overseas fee-status scope")
        # Brunel writes the September deadline as "01 September 2027" on
        # the current page. Verify both advisory dates without depending on
        # zero-padding or punctuation in the rendered text.
        if not re.search(r"\b0?1\s+september\s+2027\b", folded):
            missing.append("September 2027 advisory deadline")
        if not re.search(r"\b30(?:th)?\s+november\s+2027\b", folded):
            missing.append("November 2027 advisory deadline")
        if missing:
            snapshot.setdefault("pending_sources", []).append({
                "url": final_url,
                "reason": f"Official Brunel {spec['key']} terms changed; missing: " + ", ".join(missing),
            })
            continue
        offers.append({
            "name": spec["name"],
            "level": "PG",
            "award_type": "Annual tuition fee reduction",
            "award_value": spec["display"],
            "currency": "GBP",
            "eligibility": spec["requirements"],
            "requirements": spec["requirements"],
            "description": plain[:10000],
            "deadline": None,
            "url": final_url,
            "source_sha256": digest,
            "rules": {
                "benefit": "tuition", "kind": "fixed", "value": spec["amount"],
                "currency": "GBP", "academic_year": academic_year,
                "study_years": [1, 2], "conditions": spec["conditions"],
                "award_status": "conditional", "stacking": "exclusive",
                "compatible_ids": [], "percentage_basis": "original_tuition",
                "fee_basis_confirmed": True, "evidence_complete": True,
                "award_letter_required": False,
                "eligibility_questions": [
                    {"key": key, "question": question, "type": "boolean"}
                    for key, question in spec["question_set"]
                ],
                "rules_status": "verified_candidate",
            },
            "guaranteed_deductions": [],
        })

    # These three offers have explicit 2027/28 terms, but require a separate
    # scholarship application and competitive selection. Store their
    # year-specific rules and require award-letter confirmation before a
    # profile calculation can apply any tuition reduction.
    extra_specs = (
        {
            "key": "sanctuary",
            "name": "Brunel Sanctuary Scholarship 2027/8",
            "level": "UG",
            "amount": "100.00",
            "kind": "percentage",
            "display": "Full tuition fee waiver per eligible year",
            "deadline": date(2027, 4, 23),
            "required": ("2027/8", "full tuition fee waiver", "full-time undergraduate", "home fee", "23 april 2027"),
            "conditions": {
                "fee_status": ["HOME"], "level": ["UG"], "full_time": [True],
                "offer_received": [True], "applied_by_deadline": [True],
                "award_letter_confirmed": [True],
            },
            "question_set": [
                ("applied_by_deadline", "Did you submit Brunel's Sanctuary Scholarship application by 23 April 2027?"),
                ("award_letter_confirmed", "Has Brunel confirmed your Sanctuary Scholarship in an award letter?"),
            ],
            "requirements": "Competitive award for eligible applicants with qualifying UK immigration status, a full-time UG offer, home-fee status, and a complete scholarship application by 23 April 2027. Award-letter confirmation is required. Full tuition waiver excludes repeat, placement, and specified integrated-Master's years; progression and continuing eligibility apply.",
            "url": SANCTUARY_URL,
            "award_type": "Competitive full tuition fee waiver",
            "study_years": [1],
            "source_checks": (
                "2027/8", "full tuition fee waiver", "full-time undergraduate", "home fee", "23 april 2027",
            ),
        },
        {
            "key": "ug_excellence",
            "name": "The Vice Chancellor’s Undergraduate Excellence Award 2027/8",
            "level": "UG",
            "amount": "25.00",
            "kind": "percentage",
            "display": "25% of tuition per eligible year",
            "deadline": date(2027, 4, 12),
            "required": ("2027/8", "25%", "self-funded international", "undergraduate", "12 april 2027", "£5,000"),
            "conditions": {
                "fee_status": ["INTL"], "level": ["UG"], "full_time": [True],
                "self_funded": [True], "offer_received": [True],
                "applied_by_deadline": [True], "deposit_paid_by_deadline": [True],
                "award_letter_confirmed": [True],
            },
            "question_set": [
                ("applied_by_deadline", "Did you submit the Brunel Undergraduate Excellence Scholarship application by 12 April 2027?"),
                ("deposit_paid_by_deadline", "Did Brunel receive your £5,000 deposit by 1 September 2027?"),
                ("award_letter_confirmed", "Has Brunel confirmed this Undergraduate Excellence Award in an award letter?"),
            ],
            "requirements": "Competitive award for self-funded international students with a full-time UG offer for September 2027. A scholarship application is required by 12 April 2027 and the £5,000 course deposit must be received by 1 September 2027. Selection is by panel; the published academic profile is considered holistically. Award-letter confirmation is required. The award is 25% of annual tuition and cannot be combined with other Brunel awards except the stated prompt-payment discount.",
            "url": UG_EXCELLENCE_URL,
            "award_type": "Competitive annual tuition fee reduction",
            "study_years": [1],
            "source_checks": (
                "2027/8", "25%", "self-funded international", "undergraduate", "12 april 2027", "£5,000",
            ),
        },
        {
            "key": "csc",
            "name": "Brunel University of London and the China Scholarship Council PhD Scholarship 2027/28",
            "level": "PG",
            "amount": "100.00",
            "kind": "percentage",
            "display": "Full PhD tuition fees (up to 48 months)",
            "deadline": date(2027, 1, 8),
            "required": ("2027/28", "full tuition fees", "up to 48 months", "chinese students", "8 january 2027"),
            "conditions": {},
            "question_set": [
                ("award_letter_confirmed", "Has Brunel and the China Scholarship Council confirmed your PhD tuition scholarship in an award letter?"),
            ],
            "requirements": "Competitive joint Brunel/China Scholarship Council award for eligible Chinese citizens admitted to a Brunel PhD, subject to Brunel and CSC academic and funding rules. Brunel covers full tuition fees for up to 48 months; CSC provides living stipend, insurance, travel and visa-fee support. Applicants must first receive a Brunel PhD offer and apply to CSC. Award-letter confirmation is required.",
            "url": CSC_URL,
            "award_type": "Competitive full PhD tuition fee award",
            "study_years": [1],
            "source_checks": ("2027/28", "full tuition fees", "up to 48 months", "8 january 2027"),
        },
    )

    for spec in extra_specs:
        page = pages.get(spec["key"])
        if not page:
            continue
        plain, digest, final_url = page
        folded = plain.casefold()
        missing = [phrase for phrase in spec["source_checks"] if phrase.casefold() not in folded]
        if spec["key"] == "csc":
            if not re.search(r"\b(chinese students?|citizens of the people'?s republic of china)\b", folded):
                missing.append("Chinese citizenship scope")
            phd_courses = [
                course.course_id
                for course in Course.objects.filter(
                    university_id=UNIVERSITY_ID,
                    level__in=("PG", "PGT", "MRES"),
                ).only("course_id", "title")
                if re.search(r"\b(phd|dphil|doctor of philosophy)\b", course.title, re.I)
            ]
            if not phd_courses:
                missing.append("matching Brunel PhD course records")
            else:
                spec["conditions"] = {
                    "level": ["PG", "PGT", "MRES"],
                    "course_id": phd_courses,
                    "nationality": ["Chinese"],
                    "award_letter_confirmed": [True],
                }
        elif spec["key"] == "ug_excellence" and not re.search(
            r"\b0?1\s+september\s+2027\b", folded,
        ):
            missing.append("1 September 2027 deposit deadline")

        if missing:
            snapshot.setdefault("pending_sources", []).append({
                "url": final_url,
                "reason": f"Official Brunel {spec['key']} terms changed or course scope is unconfirmed; missing: " + ", ".join(missing),
            })
            continue

        offer_conditions = dict(spec["conditions"])
        offers.append({
            "name": spec["name"],
            "level": spec["level"],
            "award_type": spec["award_type"],
            "award_value": spec["display"],
            "currency": "GBP",
            "eligibility": spec["requirements"],
            "requirements": spec["requirements"],
            "description": plain[:10000],
            "deadline": spec["deadline"],
            "url": final_url,
            "source_sha256": digest,
            "rules": {
                "benefit": "tuition", "kind": spec["kind"], "value": spec["amount"],
                "currency": "GBP", "academic_year": academic_year,
                "study_years": spec["study_years"], "conditions": offer_conditions,
                "award_status": "competitive", "stacking": "exclusive",
                "compatible_ids": [], "percentage_basis": "original_tuition",
                "fee_basis_confirmed": True, "evidence_complete": True,
                "award_letter_required": True,
                "eligibility_questions": [
                    {"key": key, "question": question, "type": "boolean"}
                    for key, question in spec["question_set"]
                ],
                "rules_status": "verified_candidate",
            },
            "guaranteed_deductions": [],
        })

    if offers:
        def is_mapped_postgraduate_offer(item):
            name = str(item.get("name", "")).casefold()
            return (
                ("vice chancellor" in name and "postgraduate" in name)
                or "postgraduate international bursary" in name
                or "sanctuary scholarship" in name
                or ("china scholarship council" in name and "phd" in name)
                or ("vice chancellor" in name and "undergraduate" in name)
            )

        snapshot["pending_offers"] = [
            item for item in snapshot.get("pending_offers", [])
            if not is_mapped_postgraduate_offer(item)
        ]
        snapshot["offers"] = [
            item for item in snapshot.get("offers", [])
            if not is_mapped_postgraduate_offer(item)
        ] + offers
        snapshot["source_url"] = offers[-1]["url"]
        snapshot["source_sha256"] = hashlib.sha256(
            "".join(str(pages.get(key, ("", "", ""))[1]) for key in sorted(pages)).encode()
        ).hexdigest()
    return snapshot
