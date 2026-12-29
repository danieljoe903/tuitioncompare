"""Official-source scholarship refresh adapter for UK002."""

import hashlib
import re

from bs4 import BeautifulSoup

from app.scraping.uk.refresh.scholarship_page_adapter import refresh_from_sources
from app.scraping.uk.refresh.verified_source_adapter import _fetch, _official_host

UNIVERSITY_ID = 'UK002'
SOURCE_URLS = (
    'https://www.aber.ac.uk/en/study-with-us/international/scholarships/',
    'https://www.aber.ac.uk/en/study-with-us/international/scholarships/abergrad-international-scholarship/',
    'https://www.aber.ac.uk/en/study-with-us/international/scholarships/caru-aber-international-award/',
    'https://www.aber.ac.uk/en/study-with-us/international/scholarships/internationalfamilyaward/',
    'https://www.aber.ac.uk/en/study-with-us/international/scholarships/global-citizens-scholarship/',
    'https://www.aber.ac.uk/en/study-with-us/pg-studies/scholarships/',
    'https://www.aber.ac.uk/en/study-with-us/fees/postgrad/uk/taught/other/',
    'https://www.aber.ac.uk/en/study-with-us/ug-studies/scholarships/applicants/',
)

def refresh(*, academic_year):
    snapshot = refresh_from_sources(
        UNIVERSITY_ID, academic_year=academic_year, source_urls=SOURCE_URLS,
    )

    # This official 2027/28 page has complete, structured subject/level tiers
    # and eligibility terms. The generic parser intentionally leaves it pending
    # because it cannot interpret the mixed-level table as one award.
    if academic_year != "2027/28":
        return _classify_pending_offers(snapshot, academic_year)

    source_specs = (
        (
            "https://www.aber.ac.uk/en/study-with-us/international/scholarships/global-citizens-scholarship/",
            _global_citizens_offers,
            {"global citizens scholarship"},
        ),
        (
            "https://www.aber.ac.uk/en/study-with-us/international/scholarships/abergrad-international-scholarship/",
            _aber_grad_offers,
            {"aber grad global scholarship", "abergrad global scholarship"},
        ),
    )
    mapped_offers = []
    mapped_names = set()
    verified_payload = []
    for url, parser, names in source_specs:
        try:
            html, _, final_url = _fetch(url, _official_host("www.aber.ac.uk"), allow_pdf=False)
            parsed = parser(html, final_url, academic_year)
        except Exception as exc:
            snapshot.setdefault("pending_sources", []).append({
                "url": url,
                "reason": f"UK002 award mapping pending: {type(exc).__name__}: {exc}",
            })
            continue
        mapped_offers.extend(parsed)
        mapped_names.update(names)
        verified_payload.extend((final_url, html))

    # Replace only the exact items whose complete rules have now been mapped.
    snapshot["pending_offers"] = [
        item for item in snapshot.get("pending_offers", [])
        if str(item.get("name", "")).strip().casefold() not in mapped_names
    ]
    offers = list(snapshot.get("offers", []))
    mapped_keys = {(item["name"].casefold(), item["level"]) for item in mapped_offers}
    offers = [item for item in offers if (item["name"].casefold(), item["level"]) not in mapped_keys]
    snapshot["offers"] = offers + mapped_offers
    if verified_payload:
        snapshot["source_url"] = verified_payload[0]
        snapshot["source_sha256"] = hashlib.sha256(
            (snapshot.get("source_sha256", "") + "".join(verified_payload)).encode("utf-8", errors="replace")
        ).hexdigest()
    return _classify_pending_offers(snapshot, academic_year)


def _classify_pending_offers(snapshot, academic_year):
    """Give known UK002 unresolved items a specific, evidence-based status."""
    for item in snapshot.get("pending_offers", []):
        name = " ".join(str(item.get("name", "")).casefold().split())
        if "commonwealth shared scholarship" in name and "2024" in name:
            item["reason"] = (
                "Archived competition: Aberystwyth's official page identifies two awards for September 2024 entry "
                "and a December 2023 deadline. No 2026/27 or 2027/28 competition is confirmed; do not calculate a deduction."
            )
        elif "aimlac" in name:
            item["reason"] = (
                "Historical cohort: the official Aberystwyth page describes a September/October 2021 start and 12 positions in 2022. "
                f"It does not confirm an AIMLAC award for {academic_year}; keep pending and do not infer current funding."
            )
        elif "pennar" in name:
            item["reason"] = (
                "The official page describes a PhD award for September 2026 with a 31 May 2026 deadline, UK-fee eligibility, "
                "and a Welsh-history subject scope. A 2027/28 call and tuition amount for an individual recipient are not confirmed. "
                "Keep pending; no automatic deduction."
            )
        elif "james pantyfedwen" in name:
            if academic_year == "2027/28":
                item["reason"] = (
                    "The 2027/28 grant cycle is announced, but the foundation says applications open in early 2027. "
                    "The award is competitive, for postgraduate students from Wales, and covers tuition up to £5,000; "
                    "the applicant's actual award amount is unknown. Keep for scholarship-page presentation and do not deduct a guaranteed amount."
                )
            else:
                item["reason"] = (
                    "The 2026/27 application deadline was 29 May 2026 and has passed. The grant is competitive and up to £5,000, "
                    "so no applicant-specific deduction can be inferred."
                )
        elif "international family award" in name:
            item["reason"] = (
                "Published value is £1,000 per eligible year, but applicants must accept their course offer and submit a separate award application "
                "by the published September deadline. The page does not explicitly scope the award to " + academic_year + "; "
                "keep pending for year-specific scholarship-page handling and require award confirmation before any deduction."
            )
        elif "caru aber" in name:
            item["reason"] = (
                "Published value is £1,000 per eligible year for qualifying returning exchange, study-abroad, summer-school, or alumni students. "
                "A separate application after accepting the course offer is required, and the evergreen page does not explicitly scope it to " + academic_year + "; "
                "keep pending and do not deduct before the applicant's award is confirmed."
            )
        elif "aber-grad scholarship" in name and "global" not in name:
            if academic_year == "2027/28":
                item["reason"] = (
                    "The postgraduate catalogue section describes the older £1,000 scheme for students registering in 2026, with a 31 July 2026 deadline. "
                    "It does not establish a 2027/28 award. The current 2027/28 Aber Grad Global Scholarship is recorded separately."
                )
            else:
                item["reason"] = (
                    "The 2026/27 Aber-Grad page lists a £1,000 annual discount and 31 July 2026 deadline, but its self-financing and other-funding/50% terms conflict. "
                    "Keep pending rather than apply a possibly incompatible rule."
                )
        elif "european home award" in name:
            item["reason"] = (
                "For 2027/28 this is an undergraduate fee-cap and accommodation package (£16,000 Humanities or £16,800 Sciences) for eligible EU/EEA/Swiss-domiciled "
                "international fee-payers, not a stated tuition-fee deduction. Classify with tuition-rate policy; do not subtract it as a scholarship."
            )
    return snapshot


def _global_citizens_offers(html, source_url, academic_year):
    soup = BeautifulSoup(html, "html.parser")
    page_text = " ".join((soup.body or soup).get_text(" ", strip=True).split())
    folded = page_text.casefold()
    required_phrases = (
        "2027/28", "new student", "international fee-paying", "1st august",
        "standard academic entry requirements", "received an offer",
        "external funding",
        "bvsc veterinary science", "nursing (adult)", "nursing (mental health)",
        "distance learning", "offered by aberystwyth university overseas",
        "international family award", "abergrad award", "caru aber",
    )
    missing = [phrase for phrase in required_phrases if phrase not in folded]
    if missing:
        raise ValueError("Official Global Citizens terms changed; missing: " + ", ".join(missing))

    groups = {
        "undergraduate": {},
        "postgraduate_taught": {},
        "postgraduate_research": {},
    }
    currency_amount = re.compile(r"£\s*([0-9][0-9,]*(?:\.\d{1,2})?)")
    for table in soup.find_all("table"):
        heading = ""
        for previous in table.find_all_previous(["h2", "h3", "h4"]):
            candidate = " ".join(previous.get_text(" ", strip=True).split()).casefold()
            if "undergraduate" in candidate or "postgraduate" in candidate:
                heading = candidate
                break
        if "undergraduate" in heading and "research" not in heading:
            band = "undergraduate"
        elif "postgraduate research" in heading:
            band = "postgraduate_research"
        elif "postgraduate taught" in heading or "master" in heading:
            band = "postgraduate_taught"
        else:
            continue

        for row in table.find_all("tr"):
            cells = [" ".join(cell.get_text(" ", strip=True).split()) for cell in row.find_all(["th", "td"])]
            if len(cells) < 3:
                continue
            label = " ".join(cells[0].casefold().split())
            if "humanities" in label:
                subject_group = "humanities"
            elif "sciences" in label:
                subject_group = "sciences"
            elif label == "mba":
                subject_group = "mba"
            else:
                continue
            amounts = [value.replace(",", "") for value in currency_amount.findall(" ".join(cells))]
            if len(amounts) < 3:
                continue
            groups[band][subject_group] = amounts[1]

    expected_groups = {
        "undergraduate": {"humanities", "sciences"},
        "postgraduate_taught": {"humanities", "sciences", "mba"},
        "postgraduate_research": {"humanities", "sciences"},
    }
    for band, expected in expected_groups.items():
        if set(groups[band]) != expected:
            raise ValueError(f"Could not unambiguously read the {band} award table.")

    common_conditions = {
        "fee_status": ["INTL"],
        "new_entrant": [True],
        "offer_received": [True],
        "academic_conditions_met": [True],
        "applied_by_deadline": [True],
        "external_funding": [False],
        "aber_course_eligible": [True],
    }
    tiers_by_level = {
        "UG": [("undergraduate", "undergraduate")],
        "PG": [("postgraduate_taught", "postgraduate_taught"), ("postgraduate_research", "postgraduate_research")],
    }
    result = []
    for award_level, bands in tiers_by_level.items():
        tiers = []
        for band, degree_band in bands:
            for subject_group, amount in groups[band].items():
                tiers.append({
                    "label": f"{degree_band} {subject_group.replace('_', ' ').title()}",
                    "kind": "fixed",
                    "value": amount,
                    "currency": "GBP",
                    "conditions": {
                        "aber_degree_band": [degree_band],
                        "aber_subject_group": [subject_group],
                    },
                })
        result.append({
            "name": "Global Citizens Scholarship",
            "level": award_level,
            "award_type": "Annual tuition fee discount",
            "award_value": "Tiered annual tuition discount"[:50],
            "currency": "GBP",
            "eligibility": (
                "For new international fee-paying students entering in 2027/28 who meet standard entry requirements, "
                "hold an offer, apply by 1 August 2027, and receive no external funding. Course exclusions apply."
            ),
            "requirements": "The annual tuition amount is selected from the official subject and study-level table. Unknown course groups remain ineligible until classified.",
            "description": page_text[:10000],
            "deadline": None,
            "url": source_url,
            "rules": {
                "benefit": "tuition",
                "kind": "fixed",
                "value": "1.00",
                "currency": "GBP",
                "academic_year": academic_year,
                "study_years": [1],
                "conditions": {
                    **common_conditions,
                    "level": ["UG"] if award_level == "UG" else ["PG", "PGT", "MRES"],
                },
                "amount_tiers": tiers,
                # The university automatically assesses eligible applicants;
                # the comparison still requires every applicant fact to match.
                "award_status": "automatic",
                "stacking": "explicit",
                "compatible_ids": [],
                "compatible_names": ["aber grad global scholarship", "international family award", "caru aber international award"],
                "percentage_basis": "original_tuition",
                "fee_basis_confirmed": True,
                "evidence_complete": True,
                "eligibility_questions": [],
                "rules_status": "verified_candidate",
            },
            "guaranteed_deductions": [],
        })
    return result


def _aber_grad_offers(html, source_url, academic_year):
    """Map the published 2027/28 Aber Grad annual postgraduate discount."""
    soup = BeautifulSoup(html, "html.parser")
    page_text = " ".join((soup.body or soup).get_text(" ", strip=True).split())
    folded = page_text.casefold()
    required_phrases = (
        "2027/28", "£2,000", "every year of study", "2027 graduates",
        "2:2 or above", "international fee-payer", "external funding",
        "staff candidates", "combined amount does not exceed 50%", "campus-based",
    )
    missing = [phrase for phrase in required_phrases if phrase not in folded]
    if not re.search(r"automatically\s+(?:be\s+)?assessed.{0,160}(?:granted|applied)", folded, re.S):
        missing.append("automatic assessment and application wording")
    if not re.search(r"without needing a separate application|no separate application form", folded):
        missing.append("no separate application wording")
    # Superscript ordinal markup can become "31 st" when HTML is flattened.
    deadline_text = re.sub(r"\b(\d{1,2})\s+(st|nd|rd|th)\b", r"\1\2", folded)
    if not re.search(r"31(?:st)?\s+july\s+2027", deadline_text):
        missing.append("31 July 2027 deadline")
    if missing:
        raise ValueError("Official Aber Grad 2027/28 terms changed; missing: " + ", ".join(missing))

    # Confirm the £2,000 is the annual tuition discount, not another benefit.
    if not re.search(r"£\s*2,000\s+(?:tuition fee )?discount.{0,100}(?:every year|each year|annual)", page_text, re.I | re.S):
        raise ValueError("Could not confirm the £2,000 annual tuition discount wording.")

    conditions = {
        "level": ["PG", "PGT", "MRES"],
        # The specific scholarship Terms & Conditions restrict this award to
        # international fee-payers; do not broaden using the general page text.
        "fee_status": ["INTL"],
        "aberystwyth_graduated_2027": [True],
        "aberystwyth_grade_2_2_or_above": [True],
        "aberystwyth_staff_candidate": [False],
        "aber_grad_course_eligible": [True],
        "offer_received": [True],
        "academic_conditions_met": [True],
        "applied_by_deadline": [True],
        "external_funding": [False],
    }
    question_labels = [
        {"key": "aberystwyth_graduated_2027", "type": "boolean", "question": "Did you graduate from an Aberystwyth University degree in 2027?"},
        {"key": "aberystwyth_grade_2_2_or_above", "type": "boolean", "question": "Did you achieve at least a 2:2 in your Aberystwyth undergraduate degree?"},
        {"key": "aberystwyth_staff_candidate", "type": "boolean", "question": "Are you applying as a member of Aberystwyth University staff?"},
        {"key": "applied_by_deadline", "type": "boolean", "question": "Did you apply for the eligible postgraduate course by 31 July 2027?"},
        {"key": "external_funding", "type": "boolean", "question": "Will you receive an external scholarship or sponsorship for this course (excluding student loans)?"},
    ]
    rules = {
        "benefit": "tuition",
        "kind": "fixed",
        "value": "2000.00",
        "currency": "GBP",
        "academic_year": academic_year,
        "study_years": [1],
        "conditions": conditions,
        "award_status": "automatic",
        "stacking": "explicit",
        "compatible_ids": [],
        "compatible_names": ["global citizens scholarship"],
        "max_combined_percentage": 50,
        "percentage_basis": "original_tuition",
        "fee_basis_confirmed": True,
        "evidence_complete": True,
        "eligibility_questions": question_labels,
        "rules_status": "verified_candidate",
    }
    return [{
        "name": "Aber Grad Global Scholarship",
        "level": "PG",
        "award_type": "Annual tuition fee discount",
        "award_value": "£2,000 per eligible year",
        "currency": "GBP",
        "eligibility": (
            "For eligible 2027 Aberystwyth graduates with at least a 2:2, "
            "joining an eligible postgraduate course and applying by 31 July 2027. "
            "External scholarships or sponsorship are excluded; student loans are not."
        ),
        "requirements": (
            "Automatically assessed and applied upon enrolment. Campus-based taught Masters, "
            "MRes, MPhil, LLM by Research and PhD courses are listed as eligible; "
            "course eligibility must be established. Can combine with Global Citizens "
            "only where combined awards do not exceed 50% of proposed Masters tuition."
        ),
        "description": page_text[:10000],
        "deadline": None,
        "url": source_url,
        "rules": rules,
        "guaranteed_deductions": [],
    }]
