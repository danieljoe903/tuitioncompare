"""Build a fresh, read-only TCD international course and fee review.

This command fetches current official catalogue and fee pages for UG and PG,
matches exact URLs/titles only, and writes a JSON review. It never reads or
changes the application database.
"""

import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from django.core.management.base import BaseCommand, CommandError


BASE_URL = "https://www.tcd.ie"
ACADEMIC_YEAR = "2027/28"
SOURCES = {
    "UG": {
        "catalogue": f"{BASE_URL}/courses/search/?type=undergraduate",
        "fees": f"{BASE_URL}/courses/undergraduate/fees/",
        "fee_header": "Non-EU Student Total Fee - Year 1",
        "fee_basis": "published_non_eu_total_year_1",
    },
    "PG": {
        "catalogue": f"{BASE_URL}/courses/search/?type=postgraduate",
        "fees": f"{BASE_URL}/courses/postgraduate/fees/",
        "fee_header": "Non-EU Student Fee - Year 1",
        "fee_basis": "published_non_eu_fee_year_1",
    },
}

POLICIES = {
    "international_application_and_intake": {
        "source_url": f"{BASE_URL}/study/international/how-to-apply/",
        "summary": (
            "TCD describes the normal international entry as September in the "
            "following year. Treat September 2027 as the general 2027/28 intake; "
            "check each course profile for exceptions and course-specific dates."
        ),
    },
    "deposit": {
        "source_url": f"{BASE_URL}/study/international/offer-holders/",
        "summary": (
            "An acceptance deposit is required after an offer. Its amount depends "
            "on course and visa requirements; the offer holder portal/letter gives "
            "the applicant-specific amount. Do not infer a universal deposit."
        ),
    },
    "scholarship_ug": {
        "source_url": f"{BASE_URL}/study/international/scholarships/undergraduate/geug.php",
        "summary": (
            "Global Excellence UG awards are competitive, require an offer and a "
            "separate application, and vary by region. Exempt course groups and "
            "school-level awards need course-specific review. No guaranteed "
            "deduction is inferred."
        ),
    },
    "scholarship_pg": {
        "source_url": f"{BASE_URL}/study/international/scholarships/postgraduate/gexpg.php",
        "summary": (
            "Global Excellence PG awards are competitive, require an offer and a "
            "separate application, and vary by region. Business, Engineering, "
            "Natural Sciences, and Computer Science & Statistics are exempt from "
            "this general award; review any separate school awards individually."
        ),
    },
}


def clean(value):
    return " ".join((value or "").split())


def normalize_title(value):
    value = unicodedata.normalize("NFKC", value or "").casefold()
    return clean(value.replace("\u2019", "'"))


def normalize_url(value):
    return clean(value).rstrip("/").casefold()


def parse_amount(raw):
    raw = clean(raw)
    match = re.fullmatch(r"€\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{2}))?", raw)
    if not match:
        return None
    return Decimal(match.group(1).replace(",", "") + "." + (match.group(2) or "00"))


def session_with_retries():
    session = requests.Session()
    session.headers.update({"User-Agent": "TuitionCompareTCDFreshReview/1.0"})
    retry = Retry(
        total=3,
        backoff_factor=0.6,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def get_html(session, url):
    response = session.get(url, timeout=(10, 35))
    response.raise_for_status()
    return response.text


def extract_catalogue(session, level, max_pages):
    url = SOURCES[level]["catalogue"]
    records = []
    seen_urls = set()
    page_fingerprints = set()
    pages_read = 0
    for page in range(1, max_pages + 1):
        page_url = url if page == 1 else f"{url}&page={page}"
        soup = BeautifulSoup(get_html(session, page_url), "html.parser")
        blocks = soup.select(".course-listing-result")
        if not blocks:
            if page == 1:
                raise ValueError(f"No course listing cards found for {level}: {url}")
            break
        current = []
        for block in blocks:
            link = block.select_one(".course-title a[href]")
            if link is None:
                continue
            title = clean(link.get_text(" ", strip=True))
            course_url = urljoin(BASE_URL, link.get("href", ""))
            if not title or not course_url.startswith(BASE_URL + "/"):
                continue
            spans = [clean(span.get_text(" ", strip=True)) for span in block.select(".course-details span")]
            duration = " ".join(value for value in spans if value)
            current.append({
                "level": level,
                "title": title,
                "course_url": course_url,
                "duration": duration,
            })
        if not current:
            break
        fingerprint = tuple(sorted(normalize_url(item["course_url"]) for item in current))
        if fingerprint in page_fingerprints:
            break
        page_fingerprints.add(fingerprint)
        pages_read += 1
        for item in current:
            key = normalize_url(item["course_url"])
            if key not in seen_urls:
                seen_urls.add(key)
                records.append(item)
        if len(blocks) < 20:
            break
    else:
        raise ValueError(f"Reached max page limit ({max_pages}) for {level} catalogue.")
    return records, pages_read


def extract_fees(session, level):
    source = SOURCES[level]
    soup = BeautifulSoup(get_html(session, source["fees"]), "html.parser")
    table = soup.select_one("#csvTable")
    if table is None:
        raise ValueError(f"Official {level} fee table #csvTable was not found.")
    headers = [clean(cell.get_text(" ", strip=True)) for cell in table.select("thead th")]
    if not headers:
        header_row = table.find("tr")
        headers = [clean(cell.get_text(" ", strip=True)) for cell in header_row.find_all("th")] if header_row else []
    required = {"Academic Year", "Course Name", source["fee_header"]}
    if not required.issubset(set(headers)):
        raise ValueError(f"Unexpected {level} fee columns: {headers!r}")
    index = {header: position for position, header in enumerate(headers)}
    rows = []
    for tr in table.select("tr"):
        cells = tr.find_all("td", recursive=False)
        if not cells or len(cells) != len(headers):
            continue
        values = [clean(cell.get_text(" ", strip=True)) for cell in cells]
        if values[index["Academic Year"]] != ACADEMIC_YEAR:
            continue
        name_cell = cells[index["Course Name"]]
        course_name = values[index["Course Name"]]
        link = name_cell.find("a", href=True)
        course_url = urljoin(BASE_URL, link["href"]) if link else ""
        raw_fee = values[index[source["fee_header"]]]
        amount = parse_amount(raw_fee)
        duration_header = next((h for h in headers if "Duration" in h), None)
        duration = values[index[duration_header]] if duration_header else ""
        mode = ""
        if duration:
            mode_match = re.search(r"\b(full[- ]time|part[- ]time|online|validated for another institution)\b", duration, re.I)
            mode = clean(mode_match.group(1)).replace(" ", "-").upper() if mode_match else ""
        note = "" if amount is not None else f"Fee is not an exact numeric amount: {raw_fee or '[blank]'}"
        if amount == Decimal("0.00"):
            note = (note + "; " if note else "") + "Published fee is zero; verify route and fee status before use."
        rows.append({
            "level": level,
            "academic_year": ACADEMIC_YEAR,
            "school": values[index.get("School", index.get("School / Faculty Unit", 0))],
            "course_name": course_name,
            "course_url": course_url,
            "currency": "EUR",
            "fee_basis": source["fee_basis"],
            "fee_label": source["fee_header"],
            "fee_raw": raw_fee,
            "fee_amount": str(amount) if amount is not None else None,
            "duration_from_fee_schedule": duration,
            "study_mode": mode,
            "review_note": note,
            "source_url": source["fees"],
        })
    if not rows:
        raise ValueError(f"No {level} fee rows for {ACADEMIC_YEAR}.")
    return rows, headers


def match_records(fees, catalogue):
    by_url = defaultdict(list)
    by_title = defaultdict(list)
    for course in catalogue:
        by_url[normalize_url(course["course_url"])].append(course)
        by_title[normalize_title(course["title"])].append(course)
    source_titles_by_url = defaultdict(set)
    for fee in fees:
        url = normalize_url(fee["course_url"])
        if url:
            source_titles_by_url[url].add(normalize_title(fee["course_name"]))
    for fee in fees:
        url = normalize_url(fee["course_url"])
        title = normalize_title(fee["course_name"])
        title_candidates = by_title.get(title, [])
        url_candidates = by_url.get(url, []) if url else []
        shared_fee_url = len(source_titles_by_url.get(url, set())) > 1
        if shared_fee_url:
            candidates = title_candidates
            basis = "exact_title_on_shared_fee_url" if candidates else None
        elif len(url_candidates) == 1:
            candidates = url_candidates
            basis = "unique_official_course_url"
        elif len(url_candidates) > 1:
            candidates = title_candidates
            basis = "exact_title_on_ambiguous_catalogue_url" if candidates else None
        else:
            candidates = title_candidates
            basis = "exact_title_only" if candidates else None
        fee["candidate_courses"] = [
            {"title": item["title"], "course_url": item["course_url"], "duration": item["duration"]}
            for item in candidates
        ]
        fee["match_basis"] = basis
        fee["match_status"] = (
            "exact_candidate" if len(candidates) == 1
            else "ambiguous" if len(candidates) > 1
            else "unmatched"
        )
        if shared_fee_url and not title_candidates:
            fee["match_status"] = "shared_fee_url_unresolved"
        if not fee["course_url"]:
            fee["review_note"] = (fee.get("review_note") + "; " if fee.get("review_note") else "") + "Official course link missing."
    return fees


class Command(BaseCommand):
    help = "Fresh read-only review of current TCD international UG/PG catalogues and 2027/28 fees."

    def add_arguments(self, parser):
        parser.add_argument("--max-pages", type=int, default=20)
        parser.add_argument("--output", default="logs/tcd-review/fresh-2027-28.json")

    def handle(self, *args, **options):
        if options["max_pages"] < 1:
            raise CommandError("--max-pages must be greater than zero.")
        output_path = Path(options["output"])
        try:
            with session_with_retries() as session:
                results = {}
                for level in ("UG", "PG"):
                    catalogue, pages_read = extract_catalogue(session, level, options["max_pages"])
                    fee_rows, headers = extract_fees(session, level)
                    fee_rows = match_records(fee_rows, catalogue)
                    results[level] = {
                        "catalogue_source_url": SOURCES[level]["catalogue"],
                        "fee_source_url": SOURCES[level]["fees"],
                        "catalogue_pages_read": pages_read,
                        "catalogue_count": len(catalogue),
                        "fee_headers": headers,
                        "fee_row_count": len(fee_rows),
                        "match_counts": dict(Counter(row["match_status"] for row in fee_rows)),
                        "catalogue": catalogue,
                        "fee_rows": fee_rows,
                    }
        except (requests.RequestException, ValueError) as exc:
            raise CommandError(f"Fresh TCD review failed: {exc}") from exc
        report = {
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "university_id": "IRL001",
            "academic_year": ACADEMIC_YEAR,
            "scope": "international / non-EU fee schedules; UG and PG separated",
            "database_changes": False,
            "levels": results,
            "policy_sources": POLICIES,
            "review_rules": [
                "Only exact URL or exact title matches are candidates; no fuzzy mapping is performed.",
                "Shared or missing course links remain unresolved unless exact-title matching identifies one route.",
                "Non-numeric fees, zero fees and conflicts require manual review before import.",
                "Course-profile-specific intake dates, deposit amounts and scholarship eligibility remain unconfirmed here.",
                "Discretionary or separately applied scholarships are not treated as guaranteed deductions.",
            ],
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write("Fresh TCD source review complete. No database changes made.")
        for level in ("UG", "PG"):
            item = results[level]
            self.stdout.write(
                f"{level}: {item['catalogue_count']} catalogue routes; "
                f"{item['fee_row_count']} fee rows; matches {item['match_counts']}"
            )
        self.stdout.write(f"Report: {output_path}")
