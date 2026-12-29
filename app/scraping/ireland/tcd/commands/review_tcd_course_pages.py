"""Collect course-page evidence for exact TCD fee candidates, without DB writes."""

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from django.core.management.base import BaseCommand, CommandError


def clean(value):
    return " ".join((value or "").split())


def safe_tcd_url(url):
    parsed = urlparse(url or "")
    return parsed.scheme == "https" and parsed.hostname in {"www.tcd.ie", "tcd.ie"}


def evidence_snippets(text, limit=10):
    """Return surrounding text for page-specific intake, duration and deadline review."""
    terms = re.compile(
        r"\b(intake|entry|start(?:s|ing)?|commenc(?:e|es|ing)|duration|length|"
        r"deadline|apply|application|September|January|February|March|April|May|"
        r"June|July|August|October|November|December|2027|2028)\b",
        re.I,
    )
    snippets = []
    seen = set()

    # Keep the exact intake/deadline labels first. The general keyword scan
    # below can otherwise fill its limit with navigation and overview text
    # before it reaches the course-specific admissions facts.
    priority_patterns = (
        r"\bNext\s+Intake\b",
        r"\bClosing\s+Date\b",
        r"\b(?:Full[- ]?time|Part[- ]?time|Online)\s*:?[ \t]*\d{1,2}[ /-]+[A-Za-z]{3,9}[ /-]+20\d{2}\b",
    )
    for pattern in priority_patterns:
        for match in re.finditer(pattern, text, re.I):
            start, end = max(0, match.start() - 100), min(len(text), match.end() + 180)
            snippet = clean(text[start:end])
            key = snippet.casefold()
            if snippet and key not in seen:
                snippets.append(snippet)
                seen.add(key)
            if len(snippets) >= limit:
                return snippets

    for match in terms.finditer(text):
        start, end = max(0, match.start() - 150), min(len(text), match.end() + 210)
        snippet = clean(text[start:end])
        key = snippet.casefold()
        if snippet and key not in seen:
            snippets.append(snippet)
            seen.add(key)
        if len(snippets) >= limit:
            break
    return snippets


def fetch_course_page(url):
    if not safe_tcd_url(url):
        return {"course_url": url, "fetch_status": "rejected_non_tcd_url", "error": "URL is outside the official TCD host."}
    session = requests.Session()
    session.headers.update({"User-Agent": "TuitionCompareTCDFreshCourseReview/1.0"})
    retry = Retry(
        total=1,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    try:
        response = session.get(url, timeout=(8, 18), allow_redirects=True)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for element in soup.select("script, style, noscript, svg"):
            element.decompose()
        title = clean(soup.title.get_text(" ", strip=True)) if soup.title else ""
        h1 = clean(soup.select_one("h1").get_text(" ", strip=True)) if soup.select_one("h1") else ""
        main = soup.select_one("main") or soup.select_one("#content") or soup.body or soup
        text = clean(main.get_text(" ", strip=True))
        canonical = soup.select_one('link[rel="canonical"][href]')
        headings = [clean(h.get_text(" ", strip=True)) for h in main.select("h1, h2, h3")]
        return {
            "course_url": url,
            "final_url": response.url,
            "fetch_status": "http_200",
            "http_status": response.status_code,
            "page_title": title,
            "h1": h1,
            "canonical_url": canonical.get("href") if canonical else None,
            "headings": headings[:60],
            "page_text_length": len(text),
            "evidence_snippets": evidence_snippets(text),
        }
    except requests.RequestException as exc:
        return {"course_url": url, "fetch_status": "fetch_failed", "error": f"{type(exc).__name__}: {exc}"}
    finally:
        session.close()


class Command(BaseCommand):
    help = "Fetch TCD course-page evidence for exact 2027/28 fee candidates; never writes to the database."

    def add_arguments(self, parser):
        parser.add_argument("--source-report", default="logs/tcd-review/fresh-2027-28.json")
        parser.add_argument("--output", default="logs/tcd-review/course-pages-2027-28.json")
        parser.add_argument("--start-at", type=int, default=1, help="1-based page index for batching.")
        parser.add_argument("--limit", type=int, default=0, help="Maximum unique course pages; 0 means all.")
        parser.add_argument("--workers", type=int, default=4)

    def handle(self, *args, **options):
        source_path = Path(options["source_report"])
        output_path = Path(options["output"])
        if options["start_at"] < 1 or options["workers"] < 1 or options["workers"] > 8:
            raise CommandError("--start-at must be >= 1 and --workers must be between 1 and 8.")
        try:
            report = json.loads(source_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CommandError(f"Cannot read fresh TCD report {source_path}: {exc}") from exc
        if report.get("university_id") != "IRL001" or report.get("academic_year") != "2027/28":
            raise CommandError("Source report is not the fresh TCD 2027/28 review.")

        by_url = {}
        for level, data in report.get("levels", {}).items():
            for row in data.get("fee_rows", []):
                if row.get("match_status") != "exact_candidate":
                    continue
                candidates = row.get("candidate_courses") or []
                if len(candidates) != 1:
                    continue
                candidate = candidates[0]
                url = candidate.get("course_url") or row.get("course_url")
                if not safe_tcd_url(url):
                    continue
                page = by_url.setdefault(url, {
                    "course_url": url,
                    "catalogue_candidates": [],
                    "fee_rows": [],
                })
                catalogue_item = {
                    "level": level,
                    "title": candidate.get("title"),
                    "duration_from_catalogue": candidate.get("duration"),
                }
                if catalogue_item not in page["catalogue_candidates"]:
                    page["catalogue_candidates"].append(catalogue_item)
                page["fee_rows"].append({
                    "level": level,
                    "course_name_in_fee_table": row.get("course_name"),
                    "academic_year": row.get("academic_year"),
                    "fee_amount": row.get("fee_amount"),
                    "currency": row.get("currency"),
                    "fee_basis": row.get("fee_basis"),
                    "fee_source_url": row.get("source_url"),
                })

        urls = sorted(by_url)
        start = options["start_at"] - 1
        selected = urls[start:]
        if options["limit"]:
            selected = selected[:options["limit"]]
        if not selected:
            raise CommandError("No exact-candidate course pages remain in this batch.")

        fetched = {}
        with ThreadPoolExecutor(max_workers=options["workers"]) as executor:
            futures = {executor.submit(fetch_course_page, url): url for url in selected}
            for future in as_completed(futures):
                url = futures[future]
                try:
                    fetched[url] = future.result()
                except Exception as exc:  # Keep one page failure from losing the batch.
                    fetched[url] = {"course_url": url, "fetch_status": "fetch_failed", "error": f"{type(exc).__name__}: {exc}"}

        results = []
        for url in selected:
            item = dict(by_url[url])
            item.update(fetched[url])
            item["review_status"] = "manual_review_required" if item.get("fetch_status") == "http_200" else "source_pending"
            item["review_note"] = (
                "Page text and evidence snippets are collected for human review. This command does not approve intake, "
                "deadline, duration, deposit, scholarship eligibility, or a tuition deduction automatically."
            )
            results.append(item)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps({
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "university_id": "IRL001",
            "academic_year": "2027/28",
            "source_report": str(source_path),
            "database_changes": False,
            "all_unique_exact_candidate_pages": len(urls),
            "batch_start_at": options["start_at"],
            "batch_limit": options["limit"],
            "pages_reviewed_in_batch": len(results),
            "remaining_after_batch": max(0, len(urls) - start - len(results)),
            "status_counts": {
                "http_200_manual_review_required": sum(r["review_status"] == "manual_review_required" for r in results),
                "source_pending": sum(r["review_status"] == "source_pending" for r in results),
            },
            "results": results,
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(f"Fetched {len(results)} TCD course pages; database changes: none.")
        self.stdout.write(f"Unique exact-candidate pages: {len(urls)}; remaining after batch: {max(0, len(urls) - start - len(results))}.")
        self.stdout.write(f"Report: {output_path}")
