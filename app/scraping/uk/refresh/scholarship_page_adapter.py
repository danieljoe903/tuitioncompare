"""Conservative HTML scholarship-page extractor used by UK-local adapters.

It records only tuition awards with an explicit requested academic year and an
unambiguous value. It deliberately leaves applicant conditions and stacking
rules unverified unless a university adapter can encode them explicitly.
"""

import hashlib
import re
import time
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

from app.models import Course, Tuition, University
from app.scraping.uk.refresh.scholarship_refresh import ScholarshipEvidenceError
from app.scraping.uk.refresh.verified_source_adapter import (
    _approved_url,
    _fetch,
    _official_host,
)


MAX_LINKS = 60
LINK_HINTS = ("scholarship", "bursary", "funding", "award", "financial-support")
GENERIC_TITLES = {
    "scholarships", "scholarships and bursaries", "scholarships and funding",
    "funding and scholarships", "international scholarships", "financial support",
    "fees and funding", "fees, finance and funding", "funding", "bursaries",
    "undergraduate studies", "postgraduate studies", "eligibility criteria",
    "terms and conditions", "how it works", "faqs", "log in", "student loans",
    "scholarship amount", "scholarship amount:", "eligibility", "eligibility:",
    "how to apply?", "postgraduate students", "what scholarship support is available?",
}
YEAR_PATTERN = re.compile(r"^20\d{2}/\d{2}$")


def _clean(node):
    return " ".join(node.get_text(" ", strip=True).split())


def _canonical_url(url):
    """Drop fragments so in-page anchors are never fetched as separate pages."""
    parts = urlsplit(url)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path or "/", parts.query, ""))


def _fetch_retry(url, official_host, *, attempts=3):
    """Retry transient network/server failures; do not retry permanent 4xx blocks."""
    for attempt in range(attempts):
        try:
            return _fetch(url, official_host, allow_pdf=True)
        except requests.exceptions.RequestException as exc:
            response = getattr(exc, "response", None)
            status = getattr(response, "status_code", None)
            retryable = not status or status == 429 or status >= 500
            if not retryable or attempt + 1 >= attempts:
                raise
            time.sleep(0.5 * (attempt + 1))


def _year_present(text, academic_year):
    if not YEAR_PATTERN.fullmatch(academic_year):
        return False
    start, short_end = academic_year.split("/")
    full_end = str(int(start) + 1)
    forms = (
        f"{start}/{short_end}", f"{start}-{short_end}",
        f"{start}/{full_end}", f"{start}-{full_end}",
    )
    folded = text.casefold()
    return any(form.casefold() in folded for form in forms)


def _generic_title(title):
    value = re.split(r"[|–—:]", title, maxsplit=1)[0].strip().casefold()
    normalized = " ".join(value.split())
    return (
        len(normalized) > 160
        or "?" in normalized
        or normalized.endswith((".", "!"))
        or normalized in GENERIC_TITLES
        or normalized.startswith((
            "scholarships for ", "funding for ", "benefits of ",
            "when will i know ", "award details", "award overview",
            "scholarship details", "scholarship terms", "explore our scholarship",
            "withdrawal of ", "how to apply", "what scholarship support is available",
        ))
        or normalized in {"award details", "award overview", "international scholarship information"}
        or normalized.endswith(" scholarships")
        or normalized.startswith("scholarship support available for ")
    )


def _is_named_award(title):
    return (
        not _generic_title(title)
        and bool(re.search(r"\b(scholarship|bursary|award|studentship)\b", title, re.I))
    )


def _candidate_links(html, base_url, official_host):
    soup = BeautifulSoup(html, "html.parser")
    results = []
    for anchor in soup.find_all("a", href=True):
        label = _clean(anchor).casefold()
        href = _canonical_url(urljoin(base_url, anchor["href"]))
        # Some CMS pages expose unrendered template placeholders as links.
        # They are not real source URLs and must not become 404 pending cases.
        if any(marker in unquote(href) for marker in ("{{", "}}", "<%", "%}")):
            continue
        # Aberystwyth's current scholarship index still emits legacy
        # /features/ links for these three migrated award pages. Rewrite only
        # those exact official aliases to their current canonical paths.
        parts = urlsplit(href)
        if (
            parts.hostname
            and parts.hostname.lower().removeprefix("www.") == "aber.ac.uk"
            and parts.path.startswith(
                "/en/study-with-us/international/scholarships/features/"
            )
        ):
            current_path = parts.path.replace(
                "/international/scholarships/features/",
                "/international/scholarships/",
                1,
            )
            href = _canonical_url(parts._replace(path=current_path).geturl())
        path = urlsplit(href).path.casefold()
        if not any(token in label or token in path for token in LINK_HINTS):
            continue
        if _approved_url(href, official_host) and href not in results:
            results.append(href)
        if len(results) >= MAX_LINKS:
            break
    return results


def _sections(html):
    soup = BeautifulSoup(html, "html.parser")
    headings = soup.find_all(["h1", "h2", "h3", "h4"])
    blocks = []
    for index, heading in enumerate(headings):
        title = _clean(heading)
        if not title:
            continue
        level = int(heading.name[1])
        parts = []
        for node in heading.find_all_next(["h1", "h2", "h3", "h4", "p", "li", "td", "dd"]):
            if node in headings:
                if int(node.name[1]) <= level:
                    break
                continue
            value = _clean(node)
            if value and value not in parts:
                parts.append(value)
        body = " ".join(parts)
        if body:
            blocks.append((title, body))
    if not blocks:
        # PDF text is returned as plain text. Split it into award-sized blocks
        # where lines look like named scholarship headings, avoiding one giant
        # page block that mixes several awards and amounts.
        raw_text = soup.get_text("\n", strip=True)
        lines = [" ".join(line.split()) for line in raw_text.splitlines() if line.strip()]
        award_starts = [
            index for index, line in enumerate(lines)
            if len(line) <= 180 and _is_named_award(line) and not _generic_title(line)
        ]
        if award_starts:
            for offset, start in enumerate(award_starts):
                end = award_starts[offset + 1] if offset + 1 < len(award_starts) else len(lines)
                title = lines[start]
                body = " ".join(lines[start + 1:end])
                if body:
                    blocks.append((title, body))
        else:
            body = " ".join(lines)
            heading = soup.find("title")
            blocks.append((_clean(heading) if heading else "Scholarship information", body))
    # On a single-award page the H1 is normally the offer title and its body
    # may be divided among several lower-level sections. Prefer that combined
    # page body when the H1 itself looks like a named award.
    h1 = soup.find("h1")
    if h1:
        title = _clean(h1)
        if not _generic_title(title):
            body = _clean(soup.body or soup)
            blocks.insert(0, (title, body))
    return blocks


def _level(title, body):
    text = f"{title} {body}".casefold()
    ug = bool(re.search(r"\b(undergraduate|undergraduate degree|bachelor(?:'s)?|bsc|ba \(hons\))\b", text))
    pg = bool(re.search(r"\b(postgraduate|postgraduate taught|master(?:'s)?|msc|mba|mres|phd)\b", text))
    if ug == pg:
        return None
    return "UG" if ug else "PG"


def _tuition_value(text):
    # Restrict parsing to explicit fee/tuition awards; cash grants and living
    # cost awards are not netted from course tuition.
    if not re.search(r"\b(tuition fee|tuition fees|fee reduction|fee discount|fee waiver)\b", text, re.I):
        return None
    amounts = set()
    patterns = (
        r"£\s*([0-9][0-9,]*(?:\.\d{1,2})?)\s*(?:per\s+(?:academic\s+)?year|annually|a\s+year)?\s*(?:tuition\s+fee\s+)?(?:reduction|discount|waiver)",
        r"(?:tuition\s+fee\s+)?(?:reduction|discount|waiver)\s+(?:of\s+)?£\s*([0-9][0-9,]*(?:\.\d{1,2})?)",
        r"£\s*([0-9][0-9,]*(?:\.\d{1,2})?)\s+(?:towards|off)\s+(?:your\s+)?tuition\s+fees?",
        r"£\s*([0-9][0-9,]*(?:\.\d{1,2})?)\s*(?:per\s+(?:academic\s+)?year|per\s+annum|annually)?\s+(?:award|scholarship|bursary)",
    )
    for pattern in patterns:
        amounts.update(value.replace(",", "") for value in re.findall(pattern, text, re.I))
    percentages = set(re.findall(r"(\d{1,2}(?:\.\d+)?)\s*%\s*(?:tuition\s+fee\s+)?(?:reduction|discount|waiver)", text, re.I))
    percentages.update(re.findall(
        r"(\d{1,2}(?:\.\d+)?)\s*%\s+off\s+(?:your\s+)?tuition\s+fees?",
        text,
        re.I,
    ))
    if not amounts:
        # Some official pages state the value first ("£4,000 award") and
        # explain later in the same award section that it is deducted from
        # tuition fees. Accept this only when there is one currency amount in
        # the section and the amount is explicitly attached to an award term.
        award_amounts = re.findall(
            r"£\s*([0-9][0-9,]*(?:\.\d{1,2})?)\s*(?:per\s+(?:academic\s+)?year|per\s+annum|annually)?\s+(?:award|scholarship|bursary)",
            text,
            re.I,
        )
        all_amounts = set(re.findall(r"£\s*([0-9][0-9,]*(?:\.\d{1,2})?)", text))
        if len(set(award_amounts)) == 1 and len(all_amounts) == 1:
            amounts.update(value.replace(",", "") for value in award_amounts)
    if len(amounts) + len(percentages) != 1:
        return None
    if amounts:
        number = next(iter(amounts))
        maximum = bool(re.search(r"\b(up to|maximum of|maximum)\b", text, re.I))
        return ("GBP", number, "fixed_maximum" if maximum else "fixed", f"£{number}" + (" maximum" if maximum else ""))
    number = next(iter(percentages))
    maximum = bool(re.search(r"\b(up to|maximum of|maximum)\b", text, re.I))
    return ("GBP", number, "percentage", f"{number}%" + (" maximum" if maximum else ""))


def _award_status(text):
    if re.search(r"\b(competitive|limited number|apply for|application required|shortlisted|selected)\b", text, re.I):
        return "competitive"
    if re.search(r"\b(automatically awarded|automatically applied|automatically assessed|automatically considered|will automatically receive|automatic (?:tuition fee )?(?:scholarship|award))\b", text, re.I):
        return "automatic"
    return "conditional"


def _conditions(title, body, level):
    """Translate only explicit, standard eligibility statements.

    Anything involving an unmodelled requirement stays pending. The rule is
    scoped to the award level even when the page says no additional applicant
    restriction.
    """
    text = f"{title} {body}"
    folded = text.casefold()
    result = {"level": [level]}
    questions = []
    recognized_restrictions = []

    has_international = bool(re.search(
        r"\b(international|overseas) fee[- ]paying\b|\b(international|overseas) students?\b",
        folded,
    ))
    has_home = bool(re.search(
        r"\b(home|uk) fee[- ](status|paying|payer)\b|\bhome students?\b",
        folded,
    ))
    if has_international and has_home:
        return result, questions, False
    if has_international:
        result["fee_status"] = ["INTL"]
        recognized_restrictions.extend(("international", "overseas"))
    elif has_home:
        result["fee_status"] = ["HOME"]
        recognized_restrictions.extend(("home", "uk"))

    fact_patterns = (
        ("new_entrant", r"\b(new entrant|new student|first[- ]year entrant|commencing (?:a|their) course)\b", True,
         "Are you a new entrant to this university?"),
        ("full_time", r"\b(full[- ]time only|must be studying full[- ]time|studying full[- ]time)\b", True,
         "Will you study full-time?"),
        ("self_funded", r"\b(self[- ]funded only|must be self[- ]funded|self[- ]funded student)\b", True,
         "Will you be self-funded?"),
        ("external_funding", r"\b(no external funding|not receiving external funding|without external funding)\b", False,
         "Will you receive external funding?"),
    )
    for key, pattern, value, label in fact_patterns:
        if re.search(pattern, folded):
            result[key] = [value]
            questions.append({"key": key, "type": "boolean", "question": label})
            recognized_restrictions.extend(re.findall(r"[a-z-]+", re.search(pattern, folded).group(0)))

    # A source may mention conditions this adapter cannot faithfully map.
    # Do not promote a partial interpretation to a verified rule.
    unsupported = (
        r"\b(nationality|nationalities|country of residence|domicile|resident of|from [A-Z][a-z]+|"
        r"grade|grades|academic merit|academic excellence|first class|2:1|gpa|income|financial need|"
        r"partner institution|partner college|offer holder|application required|separate application|"
        r"interview|portfolio|audition|renewal|continuing student|progression|alumni|graduate of)\b"
    )
    unsupported_found = bool(re.search(unsupported, text, re.I))
    if unsupported_found:
        return result, questions, False

    # No restriction beyond level is safe only if the page contains no
    # eligibility language that was not mapped above.
    eligibility_terms = r"\b(eligible|eligibility|must|only applicants|applicants must|required to|based on)\b"
    if re.search(eligibility_terms, text, re.I):
        clauses = re.split(r"[.;:\n]|\b(?:and|but|although|however)\b", text, flags=re.I)
        for clause in clauses:
            if re.search(eligibility_terms, clause, re.I) and not any(
                token in clause.casefold() for token in ("international", "overseas", "home fee", "uk fee", "new entrant", "new student", "full-time", "self-funded", "external funding")
            ):
                return result, questions, False

    return result, questions, True


def _study_years(text):
    """Return the first comparison year only when the source states its scope."""
    if re.search(r"\b(first year|year 1|year one|entry year|first year of study)\b", text, re.I):
        return [1]
    if re.search(r"\b(per year|each academic year|annual(?:ly)?|a year)\b", text, re.I):
        # Compare currently displays the first-year annual amount. Future
        # continuation years can be added when the course's duration is known.
        return [1]
    return []


def _offer(title, body, url, academic_year, *, year_confirmed=False, university=None):
    if _generic_title(title) or not year_confirmed or not _is_named_award(title):
        return None
    level = _level(title, body)
    value = _tuition_value(body)
    if not level or not value:
        return None
    currency, number, kind, display = value
    status = _award_status(body)
    conditions, questions, conditions_complete = _conditions(title, body, level)
    years = _study_years(body)
    # A simple offer is eligible for profile-aware calculation only when its
    # amount, study period, fee basis, and all stated restrictions were parsed.
    evidence_complete = bool(conditions_complete and years)
    stacking = "exclusive"
    if re.search(r"\b(can be combined|may be combined|can be held alongside|may be held alongside)\b", body, re.I):
        # Named compatible awards are needed for safe stacking. This parser
        # cannot prove the complete list, so it leaves the offer pending.
        evidence_complete = False
    rule = {
        "benefit": "tuition",
        "kind": kind,
        "value": number,
        "currency": currency,
        "academic_year": academic_year,
        "study_years": years,
        "conditions": conditions,
        "award_status": status,
        "stacking": stacking,
        "compatible_ids": [],
        "percentage_basis": "original_tuition",
        "fee_basis_confirmed": bool(years),
        "evidence_complete": evidence_complete,
        "eligibility_questions": questions,
        "rules_status": "verified_candidate" if evidence_complete else "pending_review",
    }
    guaranteed_deductions = []
    # Only a plainly universal, automatic first-year award can be written as a
    # shared Tuition discount. Applicant-specific awards remain in the rules
    # and are calculated from the applicant's answers at comparison time.
    all_international = bool(re.search(
        r"\b(all|every) (?:eligible )?(?:international|overseas) students?\b",
        body, re.I,
    ))
    if (
        university is not None
        and
        evidence_complete
        and all_international
        and status == "automatic"
        and kind == "fixed"
        and conditions.get("fee_status") == ["INTL"]
        and set(conditions).issubset({"level", "fee_status"})
    ):
        for course in Course.objects.filter(
            university=university,
            level=level,
        ).only("course_id"):
            tuition_rows = Tuition.objects.filter(course=course, residency="INTL", currency=currency)
            for tuition in tuition_rows:
                try:
                    fee = Decimal(str(tuition.tuition_fee))
                    amount = Decimal(number)
                except (InvalidOperation, ValueError, TypeError):
                    continue
                if fee.is_finite() and fee > 0 and amount <= fee:
                    guaranteed_deductions.append({
                        "course_id": course.course_id,
                        "residency": "INTL",
                        "amount": number,
                    })
    return {
        "name": title[:255],
        "level": level,
        "award_type": "Tuition fee discount"[:100],
        "award_value": display[:50],
        "currency": currency,
        "eligibility": body[:10000],
        "requirements": (
            "Structured award rule verified from the official source."
            if evidence_complete else
            "Official terms retained. A missing or unparsed eligibility, award period, or combination rule keeps calculation pending."
        ),
        "description": body[:10000],
        "deadline": None,
        "url": url,
        "rules": rule,
        "guaranteed_deductions": guaranteed_deductions,
    }


def refresh_from_sources(university_id, *, academic_year, source_urls, ignore_urls=()):
    """Fetch university-owned scholarship pages and normalize confirmed awards.

    A page must explicitly mention the requested academic year. An empty or
    ambiguous result raises an evidence error so the scheduler reports pending
    instead of interpreting missing content as a zero scholarship.
    """
    if not YEAR_PATTERN.fullmatch(academic_year):
        raise ScholarshipEvidenceError(f"Invalid scholarship academic year: {academic_year}.")
    university = University.objects.get(pk=university_id, country="UK")
    official_host = _official_host(university.website or "")
    if not source_urls:
        raise ScholarshipEvidenceError("No official scholarship source URLs are configured.")

    seed_urls = {_canonical_url(url) for url in source_urls}
    ignored_urls = {_canonical_url(url) for url in ignore_urls}
    pages = {}
    queue = list(dict.fromkeys(_canonical_url(url) for url in source_urls))
    attempted = set()
    payload = bytearray()
    pending_sources = []
    while queue and len(attempted) < MAX_LINKS + len(seed_urls):
        url = _canonical_url(queue.pop(0))
        if url in attempted:
            continue
        if not _approved_url(url, official_host):
            raise ScholarshipEvidenceError(f"Configured source is outside the official university domain: {url}")
        attempted.add(url)
        try:
            html, _, final_url = _fetch_retry(url, official_host)
        except Exception as exc:
            pending_sources.append({
                "url": url,
                "reason": f"{type(exc).__name__}: {exc}",
            })
            continue
        final_url = _canonical_url(final_url)
        if final_url in pages:
            continue
        pages[final_url] = html
        payload.extend(final_url.encode("utf-8"))
        payload.extend(html.encode("utf-8", errors="replace"))
        if url in seed_urls:
            for child in _candidate_links(html, final_url, official_host):
                if child not in ignored_urls and child not in attempted and child not in queue:
                    queue.append(child)

    source_hash = hashlib.sha256(payload).hexdigest()
    offers = []
    pending_offers = []
    seen = set()
    pending_seen = {}
    year_pages = 0
    for page_url, html in pages.items():
        soup = BeautifulSoup(html, "html.parser")
        page_text = _clean(soup.body or soup)
        page_year_confirmed = _year_present(page_text, academic_year)
        if page_year_confirmed:
            year_pages += 1
        for title, body in _sections(html):
            # A specific award section may inherit the year from its page's
            # title/intro; the offer still needs a named heading and a clear fee.
            year_confirmed = _year_present(body, academic_year) or page_year_confirmed
            if not year_confirmed:
                continue
            offer = _offer(
                title, body, page_url, academic_year,
                year_confirmed=year_confirmed,
                university=university,
            )
            if not offer:
                if (
                    year_confirmed
                    and not _generic_title(title)
                    and _is_named_award(title)
                    and re.search(r"\b(tuition fee|tuition fees|fee reduction|fee discount|fee waiver)\b", body, re.I)
                ):
                    pending_key = (title.casefold(), _level(title, body))
                    if pending_key not in pending_seen:
                        item = {
                            "name": title[:255],
                            "level": _level(title, body),
                            "url": page_url,
                            "source_urls": [page_url],
                            "reason": "Named tuition award found, but its exact amount, level, or rule could not be safely extracted.",
                        }
                        pending_seen[pending_key] = item
                        pending_offers.append(item)
                    elif page_url not in pending_seen[pending_key]["source_urls"]:
                        pending_seen[pending_key]["source_urls"].append(page_url)
                continue
            key = (offer["name"].casefold(), offer["level"])
            if key not in seen:
                seen.add(key)
                offers.append(offer)

    if seen:
        pending_offers = [
            item for item in pending_offers
            if (str(item.get("name", "")).casefold(), item.get("level")) not in seen
        ]

    if not year_pages:
        failures = "; ".join(
            f"{item['url']}: {item['reason']}" for item in pending_sources[:5]
        )
        suffix = f" Fetch failures: {failures}" if failures else ""
        raise ScholarshipEvidenceError(
            f"Official pages did not confirm scholarship information for {academic_year}.{suffix}"
        )
    if not offers and not pending_offers and not pending_sources:
        raise ScholarshipEvidenceError(
            f"Official pages mention {academic_year}, but no unambiguous tuition-award amount and level could be extracted."
        )

    return {
        "schema_version": 1,
        "university_id": university_id,
        "academic_year": academic_year,
        "status": "offers_confirmed",
        "source_url": next(
            (url for url, html in pages.items() if _year_present(_clean(BeautifulSoup(html, "html.parser").body or BeautifulSoup(html, "html.parser")), academic_year)),
            next(iter(pages), _canonical_url(source_urls[0])),
        ),
        "source_sha256": source_hash,
        "offers": offers,
        "pending_offers": pending_offers,
        "pending_sources": pending_sources,
        "withdrawn_offers": [],
        "confirmed_zero_scope": [],
    }
