"""Conservative live refresh engine shared by UK university adapters.

Only future intake dates, fee values and course durations with an exact,
unambiguous match on a current HTTPS page under the university's own domain
are applied. A changed intake is accepted only with a verified international
fee for the matching academic year. Ambiguous, missing, or unsupported facts
are returned as pending and left unchanged.
Scholarship awards and applicant-specific deposits are intentionally not
inferred from generic policy text.
"""

import hashlib
import io
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from decimal import Decimal
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone

from app.fee_models import TuitionSource, TuitionUpdateAudit
from app.models import Course, Tuition, University


USER_AGENT = "TuitionCompareAutoRefresh/1.0 (+official university course and fee updates)"
MAX_BYTES = 4_000_000
TIMEOUT = (12, 35)
YEAR_RE = re.compile(r"\b(20\d{2})\s*[/\-]\s*(\d{2}|20\d{2})\b")
AWARD_PREFIX_RE = re.compile(
    r"^(?:bsc|ba|beng|bmid|llb|msc|ma|mba|mres|mphil|phd|fdsc|msci|mcomp|mpharm|pgcert|pgdip)\b\s*",
    re.I,
)


class PendingSource(Exception):
    """The source did not support a safe automatic update."""


def _host(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.").rstrip(".")


def _official_host(website):
    candidate = website if "://" in website else "https://" + website
    return _host(candidate)


def _approved_url(url, official_host):
    parts = urlsplit(url)
    return (
        parts.scheme == "https"
        and bool(parts.hostname)
        and not parts.username
        and not parts.password
        and (parts.port in (None, 443))
        and (_host(url) == official_host or _host(url).endswith("." + official_host))
    )


def _fetch(url, official_host, *, allow_pdf=False):
    # Legacy course and fee records sometimes store an official URL without a
    # scheme (for example, ``www.bcu.ac.uk/course/...``). Treat that exact
    # form as HTTPS, then apply the same strict host/redirect checks below.
    # Explicit HTTP URLs remain rejected; this does not broaden the approved
    # university domain.
    url = str(url or "").strip()
    if url.startswith("//"):
        url = "https:" + url
    elif url and "://" not in url:
        url = "https://" + url.lstrip("/")
    if not _approved_url(url, official_host):
        raise PendingSource("Source URL is outside the university's HTTPS domain.")
    current = url
    for _ in range(6):
        response = requests.get(
            current,
            headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*;q=0.8"},
            timeout=TIMEOUT,
            allow_redirects=False,
            stream=True,
        )
        if response.is_redirect or response.is_permanent_redirect:
            target = response.headers.get("Location")
            response.close()
            if not target:
                raise PendingSource("Official source returned a redirect without a target.")
            current = urljoin(current, target)
            if not _approved_url(current, official_host):
                raise PendingSource("Official source redirected outside the university domain.")
            continue
        with response:
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "").lower()
            is_pdf = "application/pdf" in content_type or current.casefold().endswith(".pdf")
            if "html" not in content_type and "text/" not in content_type and not (allow_pdf and is_pdf):
                raise PendingSource("Source is not an HTML/text page supported by this adapter.")
            data = bytearray()
            for chunk in response.iter_content(64 * 1024):
                if chunk:
                    data.extend(chunk)
                    if len(data) > MAX_BYTES:
                        raise PendingSource("Source page exceeded the size limit.")
            if not data:
                raise PendingSource("Source page was empty.")
            digest = hashlib.sha256(data).hexdigest()
            if is_pdf:
                if not allow_pdf:
                    raise PendingSource("PDF sources are not enabled for this adapter.")
                try:
                    from pypdf import PdfReader
                    reader = PdfReader(io.BytesIO(bytes(data)))
                    if len(reader.pages) > 80:
                        raise PendingSource("Official PDF exceeded the 80-page extraction limit.")
                    text = "\n".join(page.extract_text() or "" for page in reader.pages)
                except Exception as exc:
                    if isinstance(exc, PendingSource):
                        raise
                    raise PendingSource(f"Official PDF text could not be extracted: {type(exc).__name__}: {exc}") from exc
                if not text.strip():
                    raise PendingSource("Official PDF contained no extractable text.")
                if len(text.encode("utf-8")) > MAX_BYTES:
                    raise PendingSource("Extracted official PDF text exceeded the size limit.")
                return text, digest, current
            return bytes(data).decode(response.encoding or "utf-8", errors="replace"), digest, current
    raise PendingSource("Official source exceeded the redirect limit.")


def _text(node):
    return " ".join(node.get_text(" ", strip=True).split())


def _normalise(value):
    text = str(value or "").casefold().replace("&", " and ")
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"\b(hons|honours|full time|full-time|part time|part-time)\b", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = " ".join(text.split())
    return AWARD_PREFIX_RE.sub("", text).strip()


def _years(text):
    found = set()
    for start, end in YEAR_RE.findall(text):
        end_year = int(end) if len(end) == 4 else int(start[:2] + end)
        if end_year == int(start) + 1:
            found.add(f"{start}/{end[-2:]}")
    return sorted(found)


def _currency_symbol(currency):
    return {"GBP": "£", "EUR": "€", "USD": "$"}.get(currency.upper())


def _money_from_cell(text, currency):
    symbol = _currency_symbol(currency)
    if not symbol:
        return None
    matches = re.findall(re.escape(symbol) + r"\s*([0-9][0-9,]*(?:\.\d{1,2})?)", text)
    if len(set(matches)) != 1:
        return None
    try:
        amount = Decimal(matches[0].replace(",", "")).quantize(Decimal("0.01"))
    except Exception:
        return None
    return amount if amount > 0 else None


def _residency_match(label, residency):
    value = label.casefold()
    if residency == "INTL":
        return any(term in value for term in ("international", "overseas", "non-uk", "non uk", "non-eu"))
    if residency == "HOME":
        if any(term in value for term in ("international", "overseas", "non-uk", "non uk", "non-eu", "eu student")):
            return False
        return any(term in value for term in ("home", "uk student", "uk fee", "england", "wales", "scotland", "northern ireland"))
    return False


_TUITION_CONTEXT_RE = re.compile(r"\btuition(?:\s+fees?)?\b", re.I)
_NON_TUITION_CONTEXT_RE = re.compile(
    r"\b(?:deposit|scholarship|bursary|accommodation|living costs?|application fee|registration fee)\b",
    re.I,
)


def _is_tuition_context(text):
    """Require explicit tuition wording and reject mixed/other charge blocks."""
    return bool(_TUITION_CONTEXT_RE.search(text) and not _NON_TUITION_CONTEXT_RE.search(text))


def _extract_table_fee(soup, title, source_name, residency, currency):
    wanted = {_normalise(title), _normalise(source_name)} - {""}
    proposals = set()
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if len(rows) < 2:
            continue
        header_row = next((row for row in rows[:3] if row.find_all(["th", "td"])), None)
        headers = [_text(cell).casefold() for cell in header_row.find_all(["th", "td"])] if header_row else []
        if not headers:
            continue
        table_text = _text(table)
        preceding = table.find_previous(["h1", "h2", "h3", "h4", "caption"])
        section_text = _text(preceding) if preceding else ""
        table_context = f"{section_text} {table_text}"
        for row in rows:
            cells = row.find_all(["th", "td"])
            values = [_text(cell) for cell in cells]
            if len(values) < 2:
                continue
            row_title = _normalise(values[0])
            if not row_title or not any(row_title == item or (len(item) > 14 and item in row_title) or (len(row_title) > 14 and row_title in item) for item in wanted):
                continue
            for index, value in enumerate(values[1:], start=1):
                header = headers[index] if index < len(headers) else ""
                row_text = " ".join(values)
                context = " ".join((header, section_text, row_text))
                # A matching amount is not enough: explicitly identify tuition
                # and keep deposits/awards/other charges out of the fee path.
                if not _is_tuition_context(context):
                    continue
                if _residency_match(header, residency) or (not any(_residency_match(h, "HOME") or _residency_match(h, "INTL") for h in headers[1:]) and _residency_match(context, residency)):
                    amount = _money_from_cell(value, currency)
                    if amount is not None:
                        proposals.add(amount)
    return next(iter(proposals)) if len(proposals) == 1 else None


def _extract_inline_fee(soup, title, source_name, residency, currency):
    # Accept only a clearly labelled fee close to an exact course-name mention.
    wanted = [_normalise(item) for item in (title, source_name) if item]
    matches = set()
    for node in soup.find_all(string=True):
        parent = getattr(node, "parent", None)
        if parent is None:
            continue
        block = parent.find_parent(["p", "li", "td", "dd", "tr"])
        snippet = _text(block or parent)
        norm = _normalise(snippet)
        if not any(item and item in norm for item in wanted):
            continue
        if not _is_tuition_context(snippet):
            continue
        if not _residency_match(snippet, residency):
            continue
        amount = _money_from_cell(snippet, currency)
        if amount is not None:
            matches.add(amount)
    return next(iter(matches)) if len(matches) == 1 else None


def _extract_duration(html):
    soup = BeautifulSoup(html, "html.parser")
    found = set()
    labels = r"(?:duration|course length|length of course|study duration)"
    values = r"(\d+(?:\.\d+)?)\s*(years?|yrs?|months?|mos?)"
    text = _text(soup)
    for match in re.finditer(labels + r"\s*[:\-]?\s*" + values, text, re.I):
        number, unit = match.groups()
        found.add((number.rstrip("0").rstrip(".") if "." in number else number, "yr" if unit.lower().startswith(("year", "yr")) else "mo"))
    if len(found) != 1:
        return None
    number, unit = next(iter(found))
    return f"{number} {unit}"


def _extract_fixed_course_deposit(html, currency):
    """Return a single unconditional numeric deposit stated on a course page."""
    soup = BeautifulSoup(html, "html.parser")
    found = set()
    conditional = re.compile(
        r"\b(up to|may be|required for some|subject to|varies|individual|depending on|from .+ to|between|waiv(?:ed|er)?|sometimes|typically|usually|can be waived)\b",
        re.I,
    )
    for node in soup.find_all(["p", "li", "td", "dd"]):
        snippet = _text(node)
        if "deposit" not in snippet.casefold() or conditional.search(snippet):
            continue
        amount = _money_from_cell(snippet, currency)
        if amount is not None:
            found.add(amount)
    return next(iter(found)) if len(found) == 1 else None


_MONTHS = {
    "january": 1, "jan": 1,
    "february": 2, "feb": 2,
    "march": 3, "mar": 3,
    "april": 4, "apr": 4,
    "may": 5,
    "june": 6, "jun": 6,
    "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sept": 9, "sep": 9,
    "october": 10, "oct": 10,
    "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}
_MONTH_NAMES = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December",
}
_MONTH_YEAR_RE = re.compile(
    r"\b(January|Jan\.?|February|Feb\.?|March|Mar\.?|April|Apr\.?|May|"
    r"June|Jun\.?|July|Jul\.?|August|Aug\.?|September|Sept?\.?|"
    r"October|Oct\.?|November|Nov\.?|December|Dec\.?)\s+(20\d{2})\b",
    re.I,
)
_START_LABEL_RE = re.compile(
    r"\b(?:next\s+)?(?:course\s+)?(?:start(?:s|ing)?(?:\s+date)?|"
    r"intake(?:\s+date)?)\s*(?::|\bis\b|\-)?\s*",
    re.I,
)


def _next_published_intake(html, today=None):
    """Return the nearest future month/year explicitly labelled as an intake."""
    today = today or timezone.localdate()
    soup = BeautifulSoup(html, "html.parser")
    candidates = set()
    tags = ("p", "li", "dt", "dd", "th", "td", "h1", "h2", "h3", "h4", "strong", "b", "span")
    for node in soup.find_all(tags):
        text = _text(node)
        if not text or len(text) > 240:
            continue
        tails = [text[match.end():] for match in _START_LABEL_RE.finditer(text)]
        if _START_LABEL_RE.fullmatch(text.strip()) and node.name in {"dt", "th", "span", "strong", "b"}:
            sibling = node.find_next_sibling(["dd", "td", "span", "strong", "b"])
            if sibling is not None:
                tails.append(_text(sibling))
        for tail in tails:
            for match in _MONTH_YEAR_RE.finditer(tail):
                month_key = re.sub(r"\.$", "", match.group(1).casefold())
                year, month = int(match.group(2)), _MONTHS[month_key]
                # Same-month pages do not establish whether the start date has
                # already passed, so only a later calendar month is accepted.
                if (year, month) > (today.year, today.month):
                    candidates.add((year, month))
    if not candidates:
        return None
    year, month = min(candidates)
    return {"start_year": year, "start_month": _MONTH_NAMES[month]}


def _academic_year_for_intake(start_year, start_month):
    """Return the UK academic year containing a dated course intake."""
    month = _MONTHS.get(str(start_month or "").casefold())
    if month is None:
        return None
    academic_start = int(start_year) if month >= 9 else int(start_year) - 1
    return f"{academic_start}/{str(academic_start + 1)[-2:]}"


_REVIEWED_FEE_METHODS = {
    "course_page",
    "reviewed_central_default",
    "reviewed_central_policy",
    "reviewed_cohort_policy",
    "reviewed_research_subject",
}


def _verified_source_marker(source):
    """Return an explicit saved verification marker, or None.

    UK importers predate one common JSON flag. Accept only positive, known
    markers written by reviewed import workflows; never infer verification
    from a non-empty fee, URL, scholarship value, or academic year alone.
    """
    raw = source.raw_fees if isinstance(source.raw_fees, dict) else {}
    if raw.get("verified") is True:
        return "raw_fees.verified"
    if raw.get("fee_verified_final") is True:
        return "raw_fees.fee_verified_final"
    for key in ("verified_fee_gbp", "verified_amount_gbp"):
        value = raw.get(key)
        try:
            if value is not None and Decimal(str(value).replace(",", "")).is_finite() and Decimal(str(value).replace(",", "")) > 0:
                return f"raw_fees.{key}"
        except Exception:
            pass
    # Bournemouth's two guarded imports store their verified web receipts
    # under evidence.sources (each receipt has its own checked_on date), not
    # evidence.checked_on. Keep this narrow to the two reviewed importers and
    # require the linked course ID, reviewed plan hash, expiry and hashed
    # source receipts. These rows were already imported through guarded plans;
    # this only makes their existing provenance visible to the refresh scope.
    importer = str(raw.get("importer") or "").strip()
    course_id = str(getattr(source.tuition, "course_id", "") or "")
    evidence = raw.get("evidence")
    if (
        importer in {"bournemouth_september35_v1", "bournemouth_supported4_v1"}
        and source.fee_basis == "tuition_year_1"
        and course_id.startswith(("C_BOU014_", "C_UK014_"))
        and raw.get("course_id") == course_id
        and re.fullmatch(r"[0-9a-f]{64}", str(raw.get("plan_sha256") or ""))
        and isinstance(raw.get("published_fee"), dict)
        and isinstance(evidence, dict)
        and evidence.get("expires_on")
        and isinstance(evidence.get("sources"), dict)
        and len(evidence["sources"]) >= 3
        and all(
            isinstance(receipt, dict)
            and receipt.get("checked_on")
            and re.fullmatch(r"[0-9a-f]{64}", str(receipt.get("sha256") or ""))
            and receipt.get("method") in {"live_http_validated", "reviewed_capture_after_http_403"}
            for receipt in evidence["sources"].values()
        )
    ):
        return f"guarded_import:{importer}"

    # Buckinghamshire New University's guarded batches use exact course IDs
    # and hashed review/portal projections instead of the generic `verified`
    # flag. Recognise only the imported record sets and provenance shapes
    # defined by those reviewed importers. The specific comparison adapters
    # still validate the complete live row before display.
    bnu_pgt12_ids = {
        "C_UK016_18", "C_UK016_193", "C_UK016_197", "C_UK016_198",
        "C_UK016_199", "C_UK016_24", "C_UK016_25", "C_UK016_45",
        "C_UK016_46", "C_UK016_50", "C_UK016_64", "C_UK016_65",
    }
    if (
        source.fee_basis == "tuition_year_1"
        and course_id == raw.get("course_id")
        and course_id.startswith("C_UK016_")
        and isinstance(raw.get("published_annual_tuition"), dict)
    ):
        if (
            importer == "bnu_pgt12_v1"
            and course_id in bnu_pgt12_ids
            and all(re.fullmatch(r"[0-9a-f]{64}", str(raw.get(key) or ""))
                    for key in ("fee_review_sha256", "portal_bindings_sha256"))
        ):
            return "guarded_import:bnu_pgt12_v1"
        if (
            importer == "bnu_pgt3_september_v1"
            and course_id in {"C_UK016_19", "C_UK016_20", "C_UK016_104"}
            and re.fullmatch(r"[0-9a-f]{64}", str(raw.get("evidence_projection_sha256") or ""))
            and re.fullmatch(
                r"[0-9a-f]{64}",
                str(raw["published_annual_tuition"].get("source_sha256") or ""),
            )
        ):
            return "guarded_import:bnu_pgt3_september_v1"
        if (
            importer == "bnu_april_supply_chain_v1"
            and course_id == "C_UK016_66"
            and all(re.fullmatch(r"[0-9a-f]{64}", str(raw.get(key) or ""))
                    for key in ("fee_review_sha256", "portal_bindings_sha256"))
        ):
            return "guarded_import:bnu_april_supply_chain_v1"
    method = str(raw.get("fee_method") or "").strip().casefold()
    if (
        source.fee_basis == "annual_tuition"
        and method in _REVIEWED_FEE_METHODS
        and raw.get("annual_tuition") not in (None, "")
    ):
        return f"raw_fees.fee_method:{method}"
    evidence = raw.get("evidence")
    if (
        raw.get("importer")
        and (raw.get("plan_sha256") or raw.get("proposal_sha256"))
        and isinstance(evidence, dict)
        and evidence.get("checked_on")
        and evidence.get("expires_on")
        and isinstance(evidence.get("sources"), dict)
        and bool(evidence["sources"])
    ):
        return "reviewed_importer_evidence"
    return None


def _intake_order(start_year, start_month):
    month = _MONTHS.get(str(start_month or "").casefold())
    try:
        year = int(start_year)
    except (TypeError, ValueError):
        return None
    return (year, month) if month else None


def refresh_university(university_id):
    """Refresh exact future intake, verified fee rows, durations and deposits."""
    university = University.objects.get(pk=university_id, country="UK")
    official_host = _official_host(university.website)
    report = {
        "university_id": university_id,
        "official_host": official_host,
        "updated_tuition_rows": 0,
        "updated_durations": 0,
        "updated_intakes": 0,
        "updated_deposits": 0,
        "verified_tuition_rows_checked": 0,
        "matched_verified_source_pages": 0,
        "unchanged_tuition_rows": 0,
        "pending": [],
        "scholarships": "delegated_to_scholarship_page; not inferred here",
        "deposits": "not changed unless a course-specific numeric source is parsed",
    }
    fetched = {}
    course_pages = {}
    intake_proposals = {}
    tuition_years_by_course = {}
    international_fee_success = set()

    active_courses = list(Course.objects.select_for_update().filter(university_id=university_id, is_active=True).order_by("course_id"))
    active_tuition_rows = list(Tuition.objects.select_for_update().filter(course__university_id=university_id, course__is_active=True).select_related("course").order_by("course_id", "residency", "pk"))
    all_sources = {
        source.tuition_id: source
        for source in TuitionSource.objects.select_for_update().filter(tuition__course__university_id=university_id, tuition__course__is_active=True)
    }
    # Scheduled refresh scope is limited to fee records already accepted as
    # verified during scraping/review. A university adapter is not permission
    # to reconsider every active or pending catalogue record.
    verified_source_markers = {
        tuition_id: marker
        for tuition_id, source in all_sources.items()
        if (marker := _verified_source_marker(source)) is not None
    }
    verified_source_ids = set(verified_source_markers)
    tuition_rows = [row for row in active_tuition_rows if row.pk in verified_source_ids]
    verified_course_ids = {row.course_id for row in tuition_rows}
    courses = [course for course in active_courses if course.pk in verified_course_ids]
    sources = {tuition_id: all_sources[tuition_id] for tuition_id in verified_source_ids}
    report["verified_course_scope_count"] = len(courses)
    report["verified_tuition_scope_count"] = len(tuition_rows)
    report["skipped_unverified_course_count"] = len(active_courses) - len(courses)
    report["skipped_unverified_tuition_count"] = len(active_tuition_rows) - len(tuition_rows)
    marker_counts = {}
    for marker in verified_source_markers.values():
        marker_counts[marker] = marker_counts.get(marker, 0) + 1
    report["verified_source_marker_counts"] = marker_counts
    if not courses:
        report["status"] = "success"
        report["note"] = "No active course has an already-verified tuition source; unverified/pending records were skipped."
        report["source_pages_fetched"] = 0
        return report
    tuition_by_course = {}
    for tuition in tuition_rows:
        tuition_by_course.setdefault(tuition.course_id, []).append(tuition)
    urls = {course.course_url for course in courses if course.course_url}
    for tuition in tuition_rows:
        source = sources.get(tuition.pk)
        if (
            source
            and source.fee_basis in {"annual_tuition", "tuition_year_1"}
            and _verified_source_marker(source) is not None
        ):
            urls.add(source.source_url)
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(_fetch, url, official_host): url for url in sorted(urls)}
        for future in as_completed(futures):
            url = futures[future]
            try:
                fetched[url] = future.result()
            except Exception as exc:
                fetched[url] = exc

    def page_for(url):
        result = fetched.get(url)
        if result is None:
            try:
                result = _fetch(url, official_host)
            except Exception as exc:
                fetched[url] = exc
                raise
            fetched[url] = result
        if isinstance(result, Exception):
            raise result
        return result
    course_cache = {}
    for course in courses:
        course_cache[course.pk] = course
        # Older records can have a placeholder or retired course_url even
        # though their verified tuition provenance still points to an exact
        # official course page. Try those provenance URLs as fallbacks, and
        # accept one only when its H1 exactly matches the saved source course
        # name (or the current database title). Never broaden the university
        # host check or infer a match from a partial title.
        candidates = []
        if course.course_url:
            candidates.append((course.course_url, {course.title}))
        for tuition in tuition_by_course.get(course.pk, []):
            source = sources.get(tuition.pk)
            if (
                source
                and source.source_url
                and source.source_course_name
                and source.fee_basis in {"annual_tuition", "tuition_year_1"}
                and _verified_source_marker(source) is not None
            ):
                for index, (url, titles) in enumerate(candidates):
                    if url == source.source_url:
                        titles.add(source.source_course_name)
                        break
                else:
                    candidates.append((source.source_url, {source.source_course_name}))

        page = None
        page_errors = []
        for candidate_url, candidate_titles in candidates:
            try:
                html, digest, final_url = page_for(candidate_url)
                parsed_title = BeautifulSoup(html, "html.parser").find("h1")
                if parsed_title is None or _normalise(_text(parsed_title)) not in {
                    _normalise(title) for title in candidate_titles if title
                }:
                    raise PendingSource("Course page title does not exactly match the database title or verified source course name.")
                page = (html, digest, final_url, candidate_url)
                break
            except Exception as exc:
                page_errors.append({"source_url": candidate_url, "reason": f"{type(exc).__name__}: {exc}"})

        try:
            if page is None:
                reason = page_errors[-1]["reason"] if page_errors else "No course page or verified course-specific source URL is available."
                raise PendingSource(reason)
            html, digest, final_url, matched_url = page
            if matched_url != course.course_url:
                report["matched_verified_source_pages"] += 1
                report.setdefault("course_page_source_fallbacks", []).append({
                    "course_id": course.pk,
                    "database_course_url": course.course_url,
                    "verified_source_url": matched_url,
                    "final_url": final_url,
                })
            next_intake = _next_published_intake(html)
            course_pages[course.pk] = (html, digest, final_url, next_intake)
            if next_intake:
                stored_order = _intake_order(course.start_year, course.start_month)
                proposed_order = _intake_order(next_intake["start_year"], next_intake["start_month"])
                if stored_order and proposed_order and proposed_order < stored_order:
                    report["pending"].append({
                        "course_id": course.pk,
                        "field": "intake",
                        "reason": "The page's nearest future intake is earlier than the saved route; automatic refresh will not roll an existing intake backward without explicit evidence that the earlier route is open.",
                        "stored_intake": {"start_year": course.start_year, "start_month": course.start_month},
                        "proposed_intake": next_intake,
                    })
                else:
                    intake_proposals[course.pk] = next_intake
            duration = _extract_duration(html)
            if duration:
                mode = "PT" if re.search(r"\b(?:PT|part[- ]time)\b", course.duration, re.I) else "FT"
                unit_value, unit = duration.split(" ", 1)
                new_duration = f"{unit_value} {'yr' if unit == 'yr' else 'mo'} {mode}"
                if _normalise_duration(course.duration) != _normalise_duration(new_duration):
                    before = {"duration": course.duration}
                    course.duration = new_duration
                    course.save(update_fields=["duration", "updated_at"])
                    report["updated_durations"] += 1
                    report.setdefault("duration_changes", []).append({"course_id": course.pk, "before": before["duration"], "after": new_duration, "source_url": final_url, "sha256": digest})
            else:
                report["pending"].append({"course_id": course.pk, "field": "duration", "reason": "No single duration value was found on the verified course page."})
        except Exception as exc:
            pending = {"course_id": course.pk, "field": "duration", "reason": f"{type(exc).__name__}: {exc}"}
            if page_errors:
                pending["source_attempts"] = page_errors
            elif course.course_url:
                pending["source_url"] = course.course_url
            report["pending"].append(pending)

    for tuition in tuition_rows:
        source = sources.get(tuition.pk)
        if source is None or _verified_source_marker(source) is None:
            # Defensive guard: the query scope above should already exclude
            # this row. Skip it instead of turning an old pending record into
            # an automatic refresh failure or a newly verified record.
            continue
        if source.fee_basis not in {"annual_tuition", "tuition_year_1"}:
            report["pending"].append({"course_id": tuition.course_id, "field": f"tuition_{tuition.residency}", "reason": f"Unsupported fee basis: {source.fee_basis}."})
            continue
        if _verified_source_marker(source) is None:
            report["pending"].append({"course_id": tuition.course_id, "field": f"tuition_{tuition.residency}", "reason": "Tuition source is not marked verified in saved provenance."})
            continue
        if not source.source_course_name:
            report["pending"].append({"course_id": tuition.course_id, "field": f"tuition_{tuition.residency}", "reason": "Source course identity is missing."})
            continue
        try:
            html, digest, final_url = page_for(source.source_url)
            soup = BeautifulSoup(html, "html.parser")
            amount = _extract_table_fee(soup, tuition.course.title, source.source_course_name, tuition.residency, tuition.currency)
            if amount is None:
                amount = _extract_inline_fee(soup, tuition.course.title, source.source_course_name, tuition.residency, tuition.currency)
            if amount is None:
                raise PendingSource("No single exact course/residency fee could be extracted.")
            years = _years(_text(soup))
            proposed_intake = intake_proposals.get(tuition.course_id)
            expected_year = (
                _academic_year_for_intake(proposed_intake["start_year"], proposed_intake["start_month"])
                if proposed_intake else None
            )
            if expected_year:
                if expected_year not in years:
                    raise PendingSource(
                        f"Fee source year does not match the published next intake ({expected_year})."
                    )
                academic_year = expected_year
            elif len(years) > 1:
                # No new dated intake was found. Keep the existing route scoped
                # to the newest explicitly published fee year as before.
                academic_year = years[-1]
            elif len(years) == 1:
                academic_year = years[0]
            else:
                raise PendingSource("Academic year could not be extracted from the fee source.")
            if not proposed_intake and tuition.course.start_year and tuition.course.start_month:
                stored_year = _academic_year_for_intake(tuition.course.start_year, tuition.course.start_month)
                if stored_year and academic_year != stored_year:
                    raise PendingSource(
                        f"Fee source year {academic_year} does not match the saved course intake year {stored_year}; tuition was left unchanged."
                    )
            if amount != tuition.tuition_fee or academic_year != source.academic_year or final_url != source.source_url:
                before = {
                    "tuition_fee": str(tuition.tuition_fee),
                    "scholarship": str(tuition.scholarship),
                    "net_tuition_fee": str(tuition.net_tuition_fee),
                    "scholarship_source_id": tuition.scholarship_source_id,
                    "academic_year": source.academic_year,
                    "source_url": source.source_url,
                }
                old_scholarship = getattr(tuition, "scholarship_source", None)
                clear_old_year_deduction = bool(
                    old_scholarship
                    and old_scholarship.academic_year
                    and old_scholarship.academic_year != academic_year
                )
                raw = dict(source.raw_fees or {})
                if "annual_tuition" in raw:
                    raw["annual_tuition"] = str(amount)
                if "fee_amount" in raw:
                    raw["fee_amount"] = str(amount)
                raw["academic_year"] = academic_year
                raw["currency"] = tuition.currency
                raw["auto_refresh"] = {
                    **raw.get("auto_refresh", {}),
                    "checked_at": timezone.now().isoformat(),
                    "sha256": digest,
                    "source_url": final_url,
                    "method": "exact_course_residency_fee",
                }
                tuition.tuition_fee = amount
                update_fields = ["tuition_fee"]
                if clear_old_year_deduction:
                    tuition.scholarship = 0
                    tuition.scholarship_source = None
                    update_fields.extend(["scholarship", "scholarship_source"])
                tuition.save(update_fields=update_fields)
                source.academic_year = academic_year
                source.source_url = final_url
                source.raw_fees = raw
                source.save(update_fields=["academic_year", "source_url", "raw_fees", "checked_at"])
                after = {
                    "tuition_fee": str(amount),
                    "scholarship": str(tuition.scholarship),
                    "net_tuition_fee": str(tuition.net_tuition_fee),
                    "scholarship_source_id": tuition.scholarship_source_id,
                    "academic_year": academic_year,
                    "source_url": final_url,
                }
                TuitionUpdateAudit.objects.create(tuition=tuition, course_identifier=tuition.course_id, residency=tuition.residency, before=json.loads(json.dumps(before, cls=DjangoJSONEncoder)), after=json.loads(json.dumps(after, cls=DjangoJSONEncoder)))
                report["updated_tuition_rows"] += 1
                report.setdefault("tuition_changes", []).append({"course_id": tuition.course_id, "residency": tuition.residency, "before": before, "after": after, "old_year_scholarship_cleared": clear_old_year_deduction, "source_sha256": digest})
            else:
                report["unchanged_tuition_rows"] += 1
                # Keep a reliable freshness marker even when the verified
                # official value is unchanged. This lets operators distinguish
                # a live successful check from an old import.
                source.checked_at = timezone.now()
                source.save(update_fields=["checked_at"])
            report["verified_tuition_rows_checked"] += 1
            tuition_years_by_course.setdefault(tuition.course_id, set()).add(academic_year)
            if tuition.residency == "INTL":
                international_fee_success.add(tuition.course_id)
        except Exception as exc:
            report["pending"].append({"course_id": tuition.course_id, "field": f"tuition_{tuition.residency}", "source_url": source.source_url, "reason": f"{type(exc).__name__}: {exc}"})

    for tuition in (row for row in tuition_rows if row.residency == "INTL"):
        course_page = course_pages.get(tuition.course_id)
        if not course_page:
            report["pending"].append({"course_id": tuition.course_id, "field": "deposit_INTL", "reason": "Course page did not pass source and identity checks."})
            continue
        course_html, course_digest, course_url, _next_intake = course_page
        deposit = _extract_fixed_course_deposit(course_html, tuition.currency)
        if deposit is None:
            report["pending"].append({"course_id": tuition.course_id, "field": "deposit_INTL", "reason": "No single unconditional numeric deposit was found on the course page."})
            continue
        if tuition.tuition_deposit == deposit:
            continue
        before_deposit = {"tuition_deposit": None if tuition.tuition_deposit is None else str(tuition.tuition_deposit)}
        tuition.tuition_deposit = deposit
        tuition.save(update_fields=["tuition_deposit"])
        report["updated_deposits"] += 1
        source = sources.get(tuition.pk)
        if source:
            raw = dict(source.raw_fees or {})
            raw["auto_refresh"] = {
                **raw.get("auto_refresh", {}),
                "deposit_amount": str(deposit),
                "deposit_source_url": course_url,
                "deposit_sha256": course_digest,
                "deposit_method": "single_unconditional_course_page_statement",
            }
            source.raw_fees = raw
            source.save(update_fields=["raw_fees", "checked_at"])
        TuitionUpdateAudit.objects.create(
            tuition=tuition,
            course_identifier=tuition.course_id,
            residency=tuition.residency,
            before=before_deposit,
            after={"tuition_deposit": str(deposit), "source_url": course_url},
        )
        report.setdefault("deposit_changes", []).append({"course_id": tuition.course_id, "residency": tuition.residency, "before": before_deposit, "after": str(deposit), "source_url": course_url})

    # Move a stored course to a future intake only when its verified fee source
    # confirms the matching academic year. A fresh intake cannot be paired with
    # an old or ambiguous tuition quote.
    for course_id, next_intake in intake_proposals.items():
        course = course_cache[course_id]
        next_year = _academic_year_for_intake(next_intake["start_year"], next_intake["start_month"])
        observed_years = tuition_years_by_course.get(course_id, set())
        if course_id not in international_fee_success or observed_years != {next_year}:
            report["pending"].append({
                "course_id": course_id,
                "field": "intake",
                "reason": "The next published intake was found, but its exact academic-year international fee was not verified; intake was left unchanged.",
                "proposed_intake": next_intake,
                "expected_academic_year": next_year,
                "verified_fee_years": sorted(observed_years),
            })
            continue
        before = {"start_month": course.start_month, "start_year": course.start_year}
        after = {"start_month": next_intake["start_month"], "start_year": next_intake["start_year"]}
        if before != after:
            course.start_month = after["start_month"]
            course.start_year = after["start_year"]
            course.save(update_fields=["start_month", "start_year", "updated_at"])
            report["updated_intakes"] += 1
            page = course_pages.get(course_id)
            report.setdefault("intake_changes", []).append({
                "course_id": course_id,
                "before": before,
                "after": after,
                "academic_year": next_year,
                "source_url": page[2] if page else course.course_url,
                "source_sha256": page[1] if page else None,
            })

    # Scholarship amounts are refreshed by the scholarship-page workflow;
    # never convert conditional maxima to universal tuition deductions.
    # General deposit policies are not copied into a course-specific deposit.
    report["source_pages_fetched"] = len(fetched)
    report["status"] = "partial" if report["pending"] else "success"
    return report


def _normalise_duration(value):
    text = str(value or "").casefold().replace("years", "yr").replace("year", "yr").replace("months", "mo").replace("month", "mo")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())
