"""Guarded import for TCD PG routes with current intake/deadline evidence."""

import hashlib
import json
import re
import unicodedata
from copy import deepcopy
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.fee_models import TuitionSource, TuitionUpdateAudit
from app.models import Course, Tuition, University
from app.scraping.ireland.tcd.commands.refresh_tcd_financial_policy_2027_28 import POLICY as FINANCIAL_POLICY


OWNER = "tcd_pg_active_2027_28_guarded_import"
YEAR = "2027/28"
FEE_URL = "https://www.tcd.ie/courses/postgraduate/fees/"
REVIEWED_REMAINING_PG_URLS = (
    "https://www.tcd.ie/courses/postgraduate/courses/climate-adaptation-engineering-msc--pgraddip/",
    "https://www.tcd.ie/courses/postgraduate/courses/development-practice-mscpgraddip/",
    "https://www.tcd.ie/courses/postgraduate/courses/digital-arts-and-intermedia-practices-mphil/",
    "https://www.tcd.ie/courses/postgraduate/courses/genomic-medicine-msc/",
    "https://www.tcd.ie/courses/postgraduate/courses/sports-and-exercise-medicine-msc/",
    "https://www.tcd.ie/courses/postgraduate/courses/statistics-and-sustainability-msc--pgraddip/",
    "https://www.tcd.ie/courses/postgraduate/courses/theatre-and-performance-mphil/",
)
PAGE_REPORT_DEFAULT = "logs/tcd-review/course-pages-2027-28.json"
FEE_REPORT_DEFAULT = "logs/tcd-review/fresh-2027-28.json"
MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7,
    "july": 7, "aug": 8, "august": 8, "sep": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11,
    "dec": 12, "december": 12, "meitheamh": 6,
}


def norm_text(value):
    value = unicodedata.normalize("NFKC", value or "").casefold()
    value = value.replace("’", "'")
    return " ".join(re.findall(r"[\w']+", value))


def norm_url(value):
    return (value or "").rstrip("/").casefold()


def stable_course_id(url, study_mode=None):
    identity = norm_url(url)
    if study_mode:
        identity += "|" + str(study_mode).strip().upper()
    return "C_IRL001_PG_" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12].upper()


def concise_duration(row, candidate):
    """Store the selected fee-schedule mode without losing source wording."""
    schedule_duration = (row.get("duration_from_fee_schedule") or "").strip()
    schedule_mode = (row.get("study_mode") or "").strip().upper()
    match = re.search(r"(?:FULL[- ]TIME|PART[- ]TIME|ONLINE)\s*:\s*(\d+)\b", schedule_duration, re.I)
    if match:
        years = int(match.group(1))
        mode = "full-time" if "FULL" in schedule_mode else "part-time" if "PART" in schedule_mode else "online"
        return f"{years} year{'s' if years != 1 else ''}, {mode}"

    original = (candidate.get("duration_from_catalogue") or candidate.get("duration") or "").strip()
    if original and len(original) <= 50:
        return original
    return ""


def root_placeholder(url):
    if (url or "").strip().casefold().rstrip("/") in {"www.tcd.ie", "tcd.ie", "https://www.tcd.ie", "https://tcd.ie"}:
        return True
    parsed = urlparse(url or "")
    return parsed.hostname in {"www.tcd.ie", "tcd.ie"} and parsed.path.rstrip("/") == ""


def read_report(path, expected_kind):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CommandError(f"Cannot read {expected_kind} report {path}: {exc}") from exc
    if data.get("university_id") != "IRL001" or data.get("academic_year") != YEAR:
        raise CommandError(f"{expected_kind} report is not the TCD {YEAR} review.")
    return data


def report_age_days(data):
    try:
        run_at = datetime.fromisoformat(data["run_at_utc"].replace("Z", "+00:00"))
        if run_at.tzinfo is None:
            run_at = run_at.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - run_at.astimezone(timezone.utc)).total_seconds() / 86400
    except (KeyError, TypeError, ValueError) as exc:
        raise CommandError("A source report has no valid run_at_utc timestamp.") from exc


def parse_tcd_date(day, month_name, year):
    month = MONTHS.get(str(month_name).casefold())
    if not month:
        return None
    try:
        return date(int(year), month, int(day))
    except (TypeError, ValueError):
        return None


def active_intake_and_deadline(page):
    text = " ".join(page.get("evidence_snippets") or [])
    intake_ok = bool(re.search(r"Next Intake\s+(?:September|Meán Fómhair)\s+2027\b", text, re.I))
    mode_closings = {}
    mode_pattern = re.compile(
        r"\b(full[- ]?time|part[- ]?time|online)\s*:?[ \t]*"
        r"(\d{1,2})[ /-]+([A-Za-z]{3,9})[ /-]+(\d{4})\b",
        re.I,
    )
    for match in mode_pattern.finditer(text):
        label = match.group(1).casefold().replace(" ", "-")
        mode = "FULL-TIME" if label.startswith("full") else "PART-TIME" if label.startswith("part") else "ONLINE"
        parsed = parse_tcd_date(match.group(2), match.group(3), match.group(4))
        if parsed:
            prior = mode_closings.get(mode)
            mode_closings[mode] = min(prior, parsed) if prior else parsed

    # Also parse a course-wide closing date where TCD does not publish
    # separate dates by study mode (e.g. "Closing Date 31 July 2027").
    closing = None
    closing_header = re.search(r"\bClosing\s+Date\b", text, re.I)
    if closing_header:
        section = text[closing_header.end():closing_header.end() + 260]
        date_pattern = re.compile(r"(\d{1,2})\s+([A-Za-z]{3,9})\s+(\d{4})\b", re.I)
        for match in date_pattern.finditer(section):
            before = section[max(0, match.start() - 25):match.start()]
            if re.search(r"\b(full[- ]?time|part[- ]?time|online)\s*:?\s*$", before, re.I):
                continue
            closing = parse_tcd_date(match.group(1), match.group(2), match.group(3))
            if closing:
                break
    return intake_ok, closing, mode_closings


def page_map(page_report, today):
    active, pending = {}, []
    for page in page_report.get("results", []):
        candidates = page.get("catalogue_candidates") or []
        if len(candidates) != 1 or candidates[0].get("level") != "PG":
            continue
        url = page.get("course_url") or ""
        if urlparse(url).hostname not in {"www.tcd.ie", "tcd.ie"}:
            pending.append({"course_url": url, "reason": "Course URL is outside TCD."})
            continue
        if page.get("fetch_status") != "http_200":
            pending.append({"course_url": url, "reason": page.get("error") or "Course page fetch failed."})
            continue
        intake_ok, closing, mode_closings = active_intake_and_deadline(page)
        current_deadlines = ([closing] if closing else []) + list(mode_closings.values())
        if not intake_ok or not current_deadlines or all(item < today for item in current_deadlines):
            reason = "Course page does not explicitly support September 2027 and a current/future closing date."
            if current_deadlines and all(item < today for item in current_deadlines):
                reason = "Published application closing date(s) have passed: " + ", ".join(
                    sorted({item.isoformat() for item in current_deadlines})
                )
            pending.append({"course_url": url, "title": candidates[0].get("title"), "reason": reason})
            continue
        active[norm_url(url)] = {
            "page": page,
            "candidate": candidates[0],
            "closing_date": closing,
            "closing_dates_by_mode": mode_closings,
        }
    return active, pending


def fee_plan(fee_report, active_pages, today):
    rows_by_url = {}
    for row in fee_report.get("levels", {}).get("PG", {}).get("fee_rows", []):
        if row.get("match_status") != "exact_candidate" or row.get("academic_year") != YEAR:
            continue
        url = norm_url(row.get("course_url"))
        if url:
            rows_by_url.setdefault(url, []).append(row)

    plans, held = [], []
    for key, detail in active_pages.items():
        candidate = detail["candidate"]
        route_url = detail["page"].get("course_url") or ""
        fee_rows = rows_by_url.get(key, [])
        if not fee_rows:
            held.append({"course_url": route_url, "title": candidate.get("title"),
                         "reason": "No exact 2027/28 PG fee row matched this course URL."})
            continue
        modes = [str(row.get("study_mode") or "").strip().upper() for row in fee_rows]
        if any(not mode for mode in modes) or len(set(modes)) != len(modes):
            held.append({"course_url": route_url, "title": candidate.get("title"),
                         "reason": "Multiple fee rows do not have distinct, explicit study modes."})
            continue
        route_plans = []
        route_error = None
        for row in fee_rows:
            try:
                amount = Decimal(str(row.get("fee_amount")))
            except (InvalidOperation, TypeError):
                amount = Decimal("0")
            if not amount.is_finite() or amount <= 0:
                route_error = "Fee is blank, non-numeric, or zero; no tuition row can be imported."
                break
            if row.get("source_url") != FEE_URL or row.get("currency") != "EUR":
                route_error = "Fee source or currency does not match the pinned TCD PG schedule."
                break
            duration = concise_duration(row, candidate)
            if not duration or len(duration) > 50 or len(route_url) > 200:
                route_error = "Official mode-specific duration is missing or the course URL exceeds its field limit."
                break
            study_mode = str(row.get("study_mode") or "").strip().upper()
            closing_date = detail["closing_dates_by_mode"].get(study_mode) or detail["closing_date"]
            if not closing_date:
                route_error = f"No explicit current application closing date was captured for {study_mode or 'this study mode'}."
                break
            if closing_date < today:
                route_error = f"Published {study_mode or 'course'} application closing date {closing_date.isoformat()} has passed."
                break
            mode_variant = len(fee_rows) > 1
            route_plans.append({
                "course_url": route_url,
                "catalogue_title": candidate["title"],
                "duration": duration,
                "official_duration_text": candidate.get("duration_from_catalogue") or candidate.get("duration") or "",
                "closing_date": closing_date.isoformat(),
                "fee_table_title": row.get("course_name"),
                "fee_amount": amount,
                "fee_basis": row.get("fee_basis"),
                "fee_source_url": row["source_url"],
                "schedule_duration": row.get("duration_from_fee_schedule") or "",
                "schedule_study_mode": row.get("study_mode") or "",
                "mode_variant": mode_variant,
                "course_id": stable_course_id(route_url, row.get("study_mode") if mode_variant else None),
                "report_row": row,
            })
        if route_error:
            held.append({"course_url": route_url, "title": candidate.get("title"), "reason": route_error})
        else:
            plans.extend(route_plans)
    return plans, held


def clean(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def snapshot_tuition(tuition, source):
    if tuition is None:
        return None
    return clean({
        "tuition_id": tuition.pk,
        "course_id": tuition.course_id,
        "residency": tuition.residency,
        "tuition_fee": tuition.tuition_fee,
        "scholarship": tuition.scholarship,
        "tuition_deposit": tuition.tuition_deposit,
        "currency": tuition.currency,
        "scholarship_source_id": tuition.scholarship_source_id,
        "source": ({
            "academic_year": source.academic_year,
            "source_url": source.source_url,
            "raw_fees": source.raw_fees,
        } if source else None),
    })


def source_defaults(item, fee_report_sha, page_report_sha):
    return {
        "academic_year": YEAR,
        "source_url": item["fee_source_url"],
        "source_course_code": urlparse(item["course_url"]).path.rstrip("/").split("/")[-1][:100],
        "source_course_name": item["fee_table_title"][:255],
        "fee_basis": item["fee_basis"][:30],
        "student_contribution": None,
        "published_total": item["fee_amount"],
        "raw_fees": {
            "importer": OWNER,
            "verified": True,
            "fee_status": "verified",
            "academic_year": YEAR,
            "fee_scope": "Non-EU published first-year PG fee; EUR",
            "fee_amount": str(item["fee_amount"]),
            "study_mode": item["schedule_study_mode"],
            "schedule_duration": item["schedule_duration"],
            "catalogue_duration": item["duration"],
            "official_course_duration_text": item.get("official_duration_text") or "",
            "mode_variant": item.get("mode_variant", False),
            "intake": "September 2027",
            "application_closing_date": item["closing_date"],
            "policy_reviewed_at": FINANCIAL_POLICY["reviewed_at"],
            "deposit_status": "offer_portal_specific_not_inferred",
            "scholarship_status": "competitive_separate_application_no_guaranteed_deduction",
            "deposit_policy": deepcopy(FINANCIAL_POLICY["deposit"]),
            "scholarship_policy": deepcopy(FINANCIAL_POLICY["scholarships"]),
            "legacy_unverified_financial_fields_preserved": bool(
                item.get("preserve_legacy_financial_fields", False)
            ),
            "fee_source_url": item["fee_source_url"],
            "course_page_url": item["course_url"],
            "fee_report_sha256": fee_report_sha,
            "course_page_report_sha256": page_report_sha,
        },
    }


class Command(BaseCommand):
    help = "Preview/apply only safely matched TCD 2027/28 PG fee rows with current course-page evidence."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Write the preflighted subset; default is preview only.")
        parser.add_argument("--fee-report", default=FEE_REPORT_DEFAULT)
        parser.add_argument("--course-page-report", default=PAGE_REPORT_DEFAULT)
        parser.add_argument("--max-evidence-age-days", type=int, default=7)
        parser.add_argument(
            "--course-url",
            action="append",
            default=[],
            help="Scope this run to an exact TCD course URL. Repeat for multiple routes; omit to review all candidates.",
        )
        parser.add_argument(
            "--reviewed-remaining-pg",
            action="store_true",
            help="Scope this preview to the seven remaining PG routes reviewed on 2026-12-28.",
        )

    def handle(self, *args, **options):
        if options["max_evidence_age_days"] < 0:
            raise CommandError("--max-evidence-age-days cannot be negative.")
        fee_path, page_path = Path(options["fee_report"]), Path(options["course_page_report"])
        fee_report = read_report(fee_path, "fresh fee")
        page_report = read_report(page_path, "course-page")
        if report_age_days(fee_report) > options["max_evidence_age_days"] or report_age_days(page_report) > options["max_evidence_age_days"]:
            raise CommandError("TCD source evidence is stale. Rerun review_tcd_fresh and review_tcd_course_pages before importing.")
        if fee_report.get("database_changes") is not False or page_report.get("database_changes") is not False:
            raise CommandError("A source review report unexpectedly says it changed the database.")
        today = date.today()
        active_pages, page_pending = page_map(page_report, today)
        if options["reviewed_remaining_pg"] and options["course_url"]:
            raise CommandError("Use either --reviewed-remaining-pg or --course-url, not both.")
        selected_urls = (
            list(REVIEWED_REMAINING_PG_URLS)
            if options["reviewed_remaining_pg"]
            else options["course_url"]
        )
        requested_urls = [norm_url(url) for url in selected_urls if str(url).strip()]
        if requested_urls:
            invalid_urls = [
                url for url in selected_urls
                if urlparse(url).hostname not in {"www.tcd.ie", "tcd.ie"}
            ]
            if invalid_urls:
                raise CommandError("--course-url accepts only official www.tcd.ie or tcd.ie course URLs.")
            requested_urls = list(dict.fromkeys(requested_urls))
            available_urls = {
                norm_url(page.get("course_url"))
                for page in page_report.get("results", [])
                if page.get("course_url")
            }
            unknown_urls = [url for url in requested_urls if url not in available_urls]
            if unknown_urls:
                raise CommandError(
                    "Requested TCD course URL(s) are absent from the course-page report: "
                    + ", ".join(unknown_urls)
                )
            active_pages = {
                url: detail for url, detail in active_pages.items()
                if url in requested_urls
            }
            page_pending = [
                item for item in page_pending
                if norm_url(item.get("course_url")) in requested_urls
            ]
            accounted_urls = set(active_pages) | {
                norm_url(item.get("course_url"))
                for item in page_pending
                if item.get("course_url")
            }
            for url in requested_urls:
                if url not in accounted_urls:
                    page_pending.append({
                        "course_url": url,
                        "reason": "Selected URL was present in the source report but did not produce one unique PG course candidate.",
                    })
        plans, held = fee_plan(fee_report, active_pages, today)
        held.extend(page_pending)

        universities = list(University.objects.filter(slug="trinity-college-dublin", country__iexact="IE"))
        if len(universities) != 1:
            raise CommandError(f"Expected exactly one Irish Trinity College Dublin university row; found {len(universities)}.")
        university = universities[0]
        db_items = []
        for item in plans:
            course_id = item["course_id"]
            course = Course.objects.filter(pk=course_id, university=university).first()
            is_new = course is None
            preserve_legacy_financial_fields = False
            legacy_financial_before = None
            if course is None:
                same_url_courses = list(Course.objects.filter(university=university, course_url=item["course_url"]))
                title_matches = list(Course.objects.filter(university=university, level__in=["PG", "PGT", "MRES"]))
                title_matches = [c for c in title_matches if norm_text(c.title) == norm_text(item["catalogue_title"])]

                # A TCD course with separate schedule modes is represented as
                # one comparison route per mode. Reuse an owned same-mode row;
                # permit owned sibling modes, but do not cross an unowned row.
                if item.get("mode_variant") and same_url_courses:
                    owned_modes = []
                    unsafe_siblings = []
                    for existing in same_url_courses:
                        existing_tuition = Tuition.objects.filter(course=existing, residency="INTL").first()
                        existing_source = TuitionSource.objects.filter(tuition=existing_tuition).first() if existing_tuition else None
                        existing_raw = existing_source.raw_fees if existing_source and isinstance(existing_source.raw_fees, dict) else {}
                        if existing_source is None or existing_raw.get("importer") != OWNER:
                            unsafe_siblings.append(existing.pk)
                            continue
                        existing_mode = str(existing_raw.get("study_mode") or "").strip().upper()
                        if existing_mode == str(item["schedule_study_mode"]).strip().upper():
                            owned_modes.append(existing)
                    if unsafe_siblings:
                        held.append({"course_url": item["course_url"], "title": item["catalogue_title"],
                                     "reason": "A sibling study-mode record has unowned tuition provenance; manual review required before adding a mode variant.",
                                     "database_course_ids": unsafe_siblings})
                        continue
                    if len(owned_modes) == 1:
                        course = owned_modes[0]
                        is_new = False
                    elif len(owned_modes) > 1:
                        held.append({"course_url": item["course_url"], "title": item["catalogue_title"],
                                     "reason": "Multiple owned database records match the same study mode.",
                                     "database_course_ids": [c.pk for c in owned_modes]})
                        continue
                    elif title_matches and any(c.course_url != item["course_url"] for c in title_matches):
                        held.append({"course_url": item["course_url"], "title": item["catalogue_title"],
                                     "reason": "An exact-title course exists under another URL; manual identity reconciliation required.",
                                     "database_course_ids": [c.pk for c in title_matches]})
                        continue
                elif same_url_courses:
                    held.append({"course_url": item["course_url"], "title": item["catalogue_title"],
                                 "reason": f"Existing course rows at this URL do not match the expected record ID ({len(same_url_courses)})."})
                    continue
                elif title_matches:
                    if len(title_matches) == 1 and root_placeholder(title_matches[0].course_url):
                        placeholder = title_matches[0]
                        placeholder_tuitions = list(
                            Tuition.objects.filter(course=placeholder, residency="INTL")
                        )
                        placeholder_source = (
                            TuitionSource.objects.filter(tuition=placeholder_tuitions[0]).first()
                            if len(placeholder_tuitions) == 1 else None
                        )
                        matching_mode_plans = [
                            plan for plan in plans
                            if norm_url(plan.get("course_url")) == norm_url(item["course_url"])
                            and norm_text(plan.get("catalogue_title")) == norm_text(item["catalogue_title"])
                            and len(placeholder_tuitions) == 1
                            and plan.get("fee_amount") == placeholder_tuitions[0].tuition_fee
                        ]
                        clean_legacy_placeholder = (
                            item.get("mode_variant")
                            and len(placeholder_tuitions) == 1
                            and placeholder_tuitions[0].currency == "EUR"
                            and placeholder_source is None
                            and not TuitionUpdateAudit.objects.filter(
                                tuition=placeholder_tuitions[0]
                            ).exists()
                            and len(matching_mode_plans) == 1
                        )
                        if clean_legacy_placeholder:
                            if item["fee_amount"] == placeholder_tuitions[0].tuition_fee:
                                # The existing amount uniquely matches one
                                # official mode. Adopt only its fee/course
                                # identity; leave unverified award/deposit
                                # fields intact and mark them as unverified.
                                course = placeholder
                                is_new = False
                                preserve_legacy_financial_fields = True
                                legacy_tuition = placeholder_tuitions[0]
                                legacy_financial_before = {
                                    "course_id": legacy_tuition.course_id,
                                    "tuition_fee": str(legacy_tuition.tuition_fee),
                                    "scholarship": str(legacy_tuition.scholarship),
                                    "tuition_deposit": (
                                        None if legacy_tuition.tuition_deposit is None
                                        else str(legacy_tuition.tuition_deposit)
                                    ),
                                    "currency": legacy_tuition.currency,
                                    "scholarship_source_id": legacy_tuition.scholarship_source_id,
                                }
                            elif len(matching_mode_plans) == 1:
                                # A sibling fee mode uniquely owns the
                                # placeholder. This mode gets a new row.
                                pass
                            else:
                                held.append({
                                    "course_url": item["course_url"],
                                    "title": item["catalogue_title"],
                                    "reason": "Legacy placeholder fee does not uniquely identify a published study mode.",
                                    "database_course_id": placeholder.pk,
                                })
                                continue
                        elif not item.get("mode_variant") and placeholder_source is None and len(placeholder_tuitions) == 0:
                            course = placeholder
                            is_new = False
                        else:
                            held.append({"course_url": item["course_url"], "title": item["catalogue_title"],
                                         "reason": "An exact-title course exists under a non-placeholder or ambiguous URL; manual identity review required.",
                                         "database_course_ids": [c.pk for c in title_matches]})
                            continue
                    else:
                        held.append({"course_url": item["course_url"], "title": item["catalogue_title"],
                                     "reason": "An exact-title course exists under a non-placeholder or ambiguous URL; manual identity review required.",
                                     "database_course_ids": [c.pk for c in title_matches]})
                        continue

                if course is None:
                    id_collision = Course.objects.filter(pk=course_id).first()
                    if id_collision:
                        held.append({"course_url": item["course_url"], "title": item["catalogue_title"],
                                     "reason": "Deterministic study-mode course ID is already used by another route.", "database_course_id": course_id})
                        continue
                    if len(item["catalogue_title"]) > 255 or len(item["duration"]) > 50 or len(item["course_url"]) > 200:
                        held.append({"course_url": item["course_url"], "title": item["catalogue_title"],
                                     "reason": "Official title, normalized duration, or URL exceeds the current Course field limit."})
                        continue
            if course is not None and (
                norm_text(course.title) != norm_text(item["catalogue_title"])
                or course.level not in {"PG", "PGT", "MRES"}
                or (course.course_url != item["course_url"] and not root_placeholder(course.course_url))
            ):
                held.append({"course_url": item["course_url"], "title": item["catalogue_title"],
                             "reason": "Existing course title, level, or URL differs from the fresh official candidate; manual identity review required.",
                             "database_course_id": course.pk, "database_title": course.title, "database_level": course.level})
                continue
            tuitions = list(Tuition.objects.filter(course=course, residency="INTL")) if course is not None else []
            source = TuitionSource.objects.filter(tuition_id=tuitions[0].pk).first() if len(tuitions) == 1 else None
            if len(tuitions) > 1:
                held.append({"course_url": item["course_url"], "title": item["catalogue_title"], "reason": "Multiple INTL tuition rows already exist for this course."})
                continue
            if tuitions and (source is None or not isinstance(source.raw_fees, dict) or source.raw_fees.get("importer") != OWNER):
                if not preserve_legacy_financial_fields:
                    held.append({"course_url": item["course_url"], "title": item["catalogue_title"], "reason": "Existing international tuition is unowned or has other provenance; refusing to overwrite it.", "database_course_id": course.pk})
                    continue
            if source is not None and isinstance(source.raw_fees, dict):
                preserve_legacy_financial_fields = bool(
                    source.raw_fees.get("legacy_unverified_financial_fields_preserved")
                )
                if preserve_legacy_financial_fields and tuitions:
                    legacy_tuition = tuitions[0]
                    legacy_financial_before = {
                        "course_id": legacy_tuition.course_id,
                        "tuition_fee": str(legacy_tuition.tuition_fee),
                        "scholarship": str(legacy_tuition.scholarship),
                        "tuition_deposit": (
                            None if legacy_tuition.tuition_deposit is None
                            else str(legacy_tuition.tuition_deposit)
                        ),
                        "currency": legacy_tuition.currency,
                        "scholarship_source_id": legacy_tuition.scholarship_source_id,
                    }
            item["preserve_legacy_financial_fields"] = preserve_legacy_financial_fields
            if tuitions and item.get("mode_variant") and source is not None:
                saved_mode = str((source.raw_fees or {}).get("study_mode") or "").strip().upper()
                planned_mode = str(item.get("schedule_study_mode") or "").strip().upper()
                if saved_mode != planned_mode:
                    held.append({
                        "course_url": item["course_url"],
                        "title": item["catalogue_title"],
                        "reason": "Owned tuition source study mode differs from the fresh fee-schedule mode; refusing to overwrite it.",
                        "database_course_id": course.pk,
                        "saved_study_mode": saved_mode,
                        "planned_study_mode": planned_mode,
                    })
                    continue
            db_items.append({"plan": item, "course": course, "course_id": course.pk if course else course_id,
                             "new_course": is_new, "tuition": tuitions[0] if tuitions else None, "source": source,
                             "preserve_legacy_financial_fields": preserve_legacy_financial_fields,
                             "legacy_financial_before": legacy_financial_before})

        fee_sha = hashlib.sha256(fee_path.read_bytes()).hexdigest()
        page_sha = hashlib.sha256(page_path.read_bytes()).hexdigest()
        result_items = []
        for entry in db_items:
            item, course, tuition = entry["plan"], entry["course"], entry["tuition"]
            source = entry["source"]
            preserve_legacy = entry["preserve_legacy_financial_fields"]
            stored_scholarship = tuition.scholarship if tuition and preserve_legacy else Decimal("0.00")
            stored_deposit = tuition.tuition_deposit if tuition and preserve_legacy else None
            stored_scholarship_source_id = tuition.scholarship_source_id if tuition and preserve_legacy else None
            before = snapshot_tuition(tuition, source)
            course_before = None if course is None else {"duration": course.duration, "start_year": course.start_year, "start_month": course.start_month, "intake_months": course.intake_months, "is_active": course.is_active, "course_url": course.course_url}
            course_after = {"duration": item["duration"][:50], "start_year": 2027, "start_month": "September", "intake_months": "September", "is_active": True}
            after = {
                "course_id": entry["course_id"],
                "course": course_after,
                "tuition": {
                    "residency": "INTL",
                    "tuition_fee": str(item["fee_amount"]),
                    "scholarship": str(stored_scholarship),
                    "net_tuition_fee": str(item["fee_amount"] - stored_scholarship),
                    "comparison_net_tuition_fee": str(item["fee_amount"]),
                    "tuition_deposit": None if stored_deposit is None else str(stored_deposit),
                    "scholarship_source_id": stored_scholarship_source_id,
                    "currency": "EUR",
                    "legacy_financial_fields_preserved": preserve_legacy,
                },
                "source": source_defaults(item, fee_sha, page_sha),
            }
            result_items.append({"course_id": entry["course_id"], "title": item["catalogue_title"], "course_url": item["course_url"], "new_course": entry["new_course"], "closing_date": item["closing_date"], "before": before, "course_before": course_before, "after": after})

        report = {
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "university_id": university.university_id,
            "academic_year": YEAR,
            "database_changes": False,
            "applied": False,
            "apply_requested": bool(options["apply"]),
            "requested_course_urls": requested_urls,
            "safe_exact_page_candidates": len(active_pages),
            "safe_fee_candidates_before_database_guards": len(plans),
            "database_guard_passed": len(db_items),
            "held_count": len(held),
            "legacy_unverified_financial_rows_preserved": sum(
                1 for entry in db_items
                if entry["preserve_legacy_financial_fields"]
            ),
            "deposit_amounts_inferred": 0,
            "guaranteed_scholarship_deductions_inferred": 0,
            "source_report_hashes": {"fee_report_sha256": fee_sha, "course_page_report_sha256": page_sha},
            "items": result_items,
            "held": held,
        }

        output_dir = Path("logs/tcd-import") / ("pg-2027-28-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
        output_dir.mkdir(parents=True, exist_ok=True)
        report_path = output_dir / "reconciliation.json"
        report_path.write_text(json.dumps(clean(report), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        if options["apply"] and db_items:
            with transaction.atomic():
                University.objects.select_for_update().get(pk=university.pk)
                for entry in db_items:
                    course = Course.objects.select_for_update().filter(pk=entry["course_id"]).first()
                    if course is None:
                        if not entry["new_course"]:
                            raise CommandError(f"Course disappeared during apply: {entry['course_id']}; transaction rolled back.")
                        item = entry["plan"]
                        course = Course.objects.create(
                            course_id=entry["course_id"], university=university, subject=None,
                            title=item["catalogue_title"], level="PG", overview="", modules="",
                            entry_requirements="", duration=item["duration"], location="Dublin, Ireland",
                            start_year=2027, start_month="September", is_active=True,
                            ucas_cao_code="", work_placement=False, intake_months="September",
                            course_url=item["course_url"],
                        )
                    current_tuitions = list(Tuition.objects.select_for_update().filter(course=course, residency="INTL"))
                    if current_tuitions and len(current_tuitions) != 1:
                        raise CommandError("An INTL tuition row became ambiguous during apply; transaction rolled back.")
                    tuition = current_tuitions[0] if current_tuitions else None
                    source = TuitionSource.objects.select_for_update().filter(tuition=tuition).first() if tuition else None
                    item = entry["plan"]
                    preserve_legacy = entry["preserve_legacy_financial_fields"]
                    if tuition and (source is None or not isinstance(source.raw_fees, dict) or source.raw_fees.get("importer") != OWNER):
                        if not preserve_legacy or source is not None:
                            raise CommandError(f"Tuition provenance changed during apply for {course.pk}; transaction rolled back.")
                        current_legacy_values = {
                            "course_id": tuition.course_id,
                            "tuition_fee": str(tuition.tuition_fee),
                            "scholarship": str(tuition.scholarship),
                            "tuition_deposit": None if tuition.tuition_deposit is None else str(tuition.tuition_deposit),
                            "currency": tuition.currency,
                            "scholarship_source_id": tuition.scholarship_source_id,
                        }
                        if (
                            current_legacy_values != entry["legacy_financial_before"]
                            or TuitionUpdateAudit.objects.filter(tuition=tuition).exists()
                            or tuition.tuition_fee != item["fee_amount"]
                        ):
                            raise CommandError(f"Legacy TCD fee/award/deposit changed after preflight for {course.pk}; transaction rolled back.")
                    before = snapshot_tuition(tuition, source)
                    item_defaults = source_defaults(item, fee_sha, page_sha)
                    course_before = None if entry["new_course"] else {"duration": course.duration, "start_year": course.start_year, "start_month": course.start_month, "intake_months": course.intake_months, "is_active": course.is_active, "course_url": course.course_url}
                    course.course_url = item["course_url"]
                    course.duration = item["duration"][:50]
                    course.start_year, course.start_month, course.intake_months = 2027, "September", "September"
                    course.is_active = True
                    course.save(update_fields=["course_url", "duration", "start_year", "start_month", "intake_months", "is_active", "updated_at"])
                    if tuition is None:
                        tuition = Tuition.objects.create(course=course, residency="INTL", tuition_fee=item["fee_amount"], scholarship=Decimal("0.00"), tuition_deposit=None, currency="EUR", scholarship_source=None)
                    elif preserve_legacy:
                        # Keep unsupported historical scholarship/deposit
                        # values intact for review. TCD comparison logic
                        # excludes them and uses the verified gross fee.
                        tuition.tuition_fee = item["fee_amount"]
                        tuition.currency = "EUR"
                        tuition.save(update_fields=["tuition_fee", "currency"])
                    else:
                        tuition.tuition_fee = item["fee_amount"]
                        tuition.scholarship = Decimal("0.00")
                        tuition.tuition_deposit = None
                        tuition.currency = "EUR"
                        tuition.scholarship_source = None
                        tuition.save(update_fields=["tuition_fee", "scholarship", "tuition_deposit", "currency", "scholarship_source"])
                    source, _ = TuitionSource.objects.update_or_create(tuition=tuition, defaults=item_defaults)
                    after = {"course": {"duration": course.duration, "start_year": course.start_year, "start_month": course.start_month, "intake_months": course.intake_months, "is_active": course.is_active}, "tuition": snapshot_tuition(tuition, source), "deposit_status": "offer-specific", "scholarship_status": "competitive; no guaranteed deduction"}
                    TuitionUpdateAudit.objects.create(tuition=tuition, course_identifier=course.pk, residency="INTL", before={"tuition": before, "course": course_before}, after=clean(after))
                report["database_changes"] = True
                report["applied"] = True

        report_path.write_text(json.dumps(clean(report), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        preserved_legacy = sum(
            1 for entry in db_items
            if entry["preserve_legacy_financial_fields"]
        )
        self.stdout.write(f"TCD PG routes with date evidence: {len(active_pages)}; safe fee/mode entries: {len(plans)}; database guards passed: {len(db_items)}; held: {len(held)}; legacy scholarship/deposit values preserved: {preserved_legacy}.")
        self.stdout.write("No deposit amount or guaranteed scholarship deduction inferred.")
        self.stdout.write(f"Report: {report_path}")
        self.stdout.write("Applied." if report["applied"] else "Preview only; no database writes.")
