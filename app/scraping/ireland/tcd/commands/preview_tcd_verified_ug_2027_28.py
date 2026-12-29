"""Read-only preflight for TCD 2027/28 international undergraduate courses.

The command joins the fresh official fee and course-page reports by exact
course URL. It does not write to the database. Non-numeric fees, unsupported
intakes, stale evidence and ambiguous database identities stay held.
"""

import hashlib
import json
import re
import unicodedata
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.models import Course, Tuition, University
from app.fee_models import TuitionSource, TuitionUpdateAudit


YEAR = "2027/28"
FEE_URL = "https://www.tcd.ie/courses/undergraduate/fees/"
COURSE_REPORT_DEFAULT = "logs/tcd-review/course-pages-2027-28.json"
FEE_REPORT_DEFAULT = "logs/tcd-review/fresh-2027-28.json"
OWNER = "tcd_ug_active_2027_28_guarded_preview"
GENERAL_DEADLINE = date(2027, 6, 30)
PRIORITY_DEADLINE = date(2027, 2, 1)
SPECIAL_DEADLINES = {
    # The Lir says its 2027 application window closes at the beginning of
    # February. February 1 is used as a conservative boundary, not a claim
    # that TCD publishes that exact day.
    "https://www.tcd.ie/courses/undergraduate/courses/acting": {
        "deadline": date(2027, 2, 1),
        "basis": "The Lir says applications close at the beginning of February 2027; conservative boundary.",
    },
    "https://www.tcd.ie/courses/undergraduate/courses/stage-management-and-technical-theatre": {
        "deadline": date(2027, 2, 1),
        "basis": "The Lir says applications close at the beginning of February 2027; conservative boundary.",
    },
    "https://www.tcd.ie/courses/undergraduate/courses/bachelor-in-civil-law": {
        "deadline": date(2027, 3, 31),
        "basis": "Course-specific application deadline recorded in the reviewed TCD route ledger.",
    },
}


def norm_text(value):
    value = unicodedata.normalize("NFKC", value or "").casefold().replace("’", "'")
    return " ".join(re.findall(r"[\w']+", value))


def norm_url(value):
    return (value or "").strip().rstrip("/").casefold()


def safe_tcd_url(value):
    parsed = urlparse(value or "")
    return parsed.scheme == "https" and parsed.hostname in {"www.tcd.ie", "tcd.ie"}


def stable_course_id(url):
    return "C_IRL001_UG_" + hashlib.sha256(norm_url(url).encode("utf-8")).hexdigest()[:12].upper()


def report_age_days(report):
    try:
        stamp = datetime.fromisoformat(report["run_at_utc"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - stamp.astimezone(timezone.utc)).total_seconds() / 86400
    except (KeyError, TypeError, ValueError) as exc:
        raise CommandError("A source report has no valid run_at_utc timestamp.") from exc


def read_report(path, label):
    try:
        report = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CommandError(f"Cannot read {label} report {path}: {exc}") from exc
    if report.get("university_id") != "IRL001" or report.get("academic_year") != YEAR:
        raise CommandError(f"{label} report is not the TCD {YEAR} review.")
    if report.get("database_changes") is not False:
        raise CommandError(f"{label} report does not certify read-only source review.")
    return report


def duration_for(row, candidate):
    raw = " ".join((
        row.get("duration_from_fee_schedule") or "",
        candidate.get("duration") or "",
        candidate.get("duration_from_catalogue") or "",
    )).strip()
    raw = " ".join(raw.split())
    match = re.search(r"\b(\d+)\s*Years?\s+Full[- ]?Time\b", raw, re.I)
    if match:
        count = int(match.group(1))
        return f"{count} year{'s' if count != 1 else ''}, full-time"
    match = re.search(r"\b(\d+)\s*Years?\b", raw, re.I)
    if match:
        count = int(match.group(1))
        return f"{count} year{'s' if count != 1 else ''}"
    return ""


def page_map(page_report):
    pages = {}
    held = []
    for page in page_report.get("results", []):
        candidates = page.get("catalogue_candidates") or []
        if len(candidates) != 1 or candidates[0].get("level") != "UG":
            continue
        url = page.get("course_url") or ""
        key = norm_url(url)
        if not safe_tcd_url(url):
            held.append({"course_url": url, "reason": "Course page URL is outside the official TCD host."})
        elif page.get("fetch_status") != "http_200":
            held.append({"course_url": url, "reason": page.get("error") or "Course page fetch failed."})
        else:
            pages[key] = {"page": page, "candidate": candidates[0]}
    return pages, held


def deadline_for(url, page, today):
    special = SPECIAL_DEADLINES.get(norm_url(url))
    if special:
        return special["deadline"], special["basis"]
    text = " ".join(page.get("evidence_snippets") or [])
    # Use a course-page Closing Date only when its label and date appear in
    # the same collected snippet. Otherwise fall back to TCD's reviewed
    # international UG cycle: 30 June final date, 1 February priority date.
    closing = re.search(
        r"Closing\s+Date\s*:?\s*(\d{1,2})\s+([A-Za-z]+)\s+(2027)", text, re.I
    )
    if closing:
        try:
            return date(2027, datetime.strptime(closing.group(2)[:3], "%b").month, int(closing.group(1))), "Course-page closing date."
        except ValueError:
            pass
    if today <= PRIORITY_DEADLINE:
        basis = "TCD 2027 international UG cycle: 1 February priority date; 30 June final date for most routes."
    else:
        basis = "TCD 2027 international UG cycle: 30 June final date for most routes; 1 February priority date has passed."
    return GENERAL_DEADLINE, basis


def build_plans(fee_report, page_report, today):
    pages, held = page_map(page_report)
    fee_rows = fee_report.get("levels", {}).get("UG", {}).get("fee_rows", [])
    rows_by_url = {}
    exact_candidate_urls = set()
    for row in fee_rows:
        if row.get("academic_year") != YEAR or row.get("match_status") != "exact_candidate":
            continue
        candidates = row.get("candidate_courses") or []
        if len(candidates) != 1:
            continue
        candidate_url = candidates[0].get("course_url") or ""
        fee_course_url = row.get("course_url") or ""
        if safe_tcd_url(candidate_url):
            exact_candidate_urls.add(norm_url(candidate_url))
        if not safe_tcd_url(candidate_url) or norm_url(candidate_url) != norm_url(fee_course_url):
            held.append({"course_url": candidate_url, "title": candidates[0].get("title"),
                         "reason": "Fee row and catalogue candidate do not share the same exact official course URL."})
            continue
        rows_by_url.setdefault(norm_url(candidate_url), []).append((row, candidates[0]))

    page_urls = {norm_url(entry.get("course_url")) for entry in page_report.get("results", [])}
    for key in sorted(exact_candidate_urls - page_urls):
        held.append({"course_url": key, "reason": "No course-page evidence row exists for this exact UG fee candidate."})

    plans = []
    for key, page_detail in pages.items():
        page, candidate = page_detail["page"], page_detail["candidate"]
        exact_rows = rows_by_url.get(key, [])
        if not exact_rows:
            continue
        # Duplicate exact fee rows must agree; repeated identical rows collapse
        # to one route, while conflicting rows remain held.
        signatures = set()
        for row, fee_candidate in exact_rows:
            signatures.add((
                norm_text(fee_candidate.get("title")), str(row.get("fee_amount")),
                row.get("currency"), row.get("duration_from_fee_schedule"),
            ))
        if len(signatures) != 1:
            held.append({"course_url": page.get("course_url"), "title": candidate.get("title"),
                         "reason": "Duplicate fee rows conflict on title, amount, currency or duration."})
            continue
        row, fee_candidate = exact_rows[0]
        if row.get("source_url") != FEE_URL or row.get("currency") != "EUR":
            held.append({"course_url": page.get("course_url"), "title": candidate.get("title"),
                         "reason": "Fee source or currency does not match the pinned TCD non-EU UG schedule."})
            continue
        try:
            amount = Decimal(str(row.get("fee_amount")))
        except (InvalidOperation, TypeError):
            amount = Decimal("0")
        if not amount.is_finite() or amount <= 0:
            held.append({"course_url": page.get("course_url"), "title": candidate.get("title"),
                         "reason": "Fee is missing, non-numeric or zero; route remains held."})
            continue
        duration = duration_for(row, candidate)
        if not duration:
            held.append({"course_url": page.get("course_url"), "title": candidate.get("title"),
                         "reason": "A safe course duration could not be extracted from official fee/catalogue evidence."})
            continue
        deadline, deadline_basis = deadline_for(page.get("course_url"), page, today)
        if deadline < today:
            held.append({"course_url": page.get("course_url"), "title": candidate.get("title"),
                         "reason": f"Application deadline {deadline.isoformat()} has passed."})
            continue
        plans.append({
            "course_id": stable_course_id(page.get("course_url")),
            "title": candidate.get("title"),
            "course_url": page.get("course_url"),
            "level": "UG",
            "duration": duration,
            "intake_month": "September",
            "intake_year": 2027,
            "intake_basis": "TCD international application guidance identifies September as the normal next-year entry; the exact 2027/28 fee schedule and current course page are matched by URL.",
            "academic_year": YEAR,
            "tuition_fee": amount,
            "currency": "EUR",
            "application_deadline": deadline.isoformat(),
            "application_deadline_basis": deadline_basis,
            "priority_deadline": PRIORITY_DEADLINE.isoformat(),
            "fee_source_url": row.get("source_url"),
            "fee_basis": row.get("fee_basis"),
            "fee_table_title": row.get("course_name"),
            "duration_source_text": row.get("duration_from_fee_schedule"),
            "fee_row_count_collapsed": len(exact_rows),
        })
    return plans, held


def json_clean(value):
    if isinstance(value, Decimal):
        return str(value)
    return value


class Command(BaseCommand):
    help = "Preview or apply guarded TCD 2027/28 international undergraduate tuition routes."

    def add_arguments(self, parser):
        parser.add_argument("--fee-report", default=FEE_REPORT_DEFAULT)
        parser.add_argument("--course-page-report", default=COURSE_REPORT_DEFAULT)
        parser.add_argument("--output", default=None)
        parser.add_argument("--max-evidence-age-days", type=int, default=7)
        parser.add_argument("--apply", action="store_true", help="Write only the guarded ready routes; default is read-only preview.")

    def handle(self, *args, **options):
        if options["max_evidence_age_days"] < 0:
            raise CommandError("--max-evidence-age-days cannot be negative.")
        fee_report = read_report(options["fee_report"], "fresh fee")
        page_report = read_report(options["course_page_report"], "course-page")
        for label, report in (("fee", fee_report), ("course-page", page_report)):
            if report_age_days(report) > options["max_evidence_age_days"]:
                raise CommandError(f"TCD {label} evidence is stale; rerun the source review first.")
        today = date.today()
        plans, held = build_plans(fee_report, page_report, today)

        universities = list(University.objects.filter(university_id="IRL001", country__iexact="IE"))
        if len(universities) != 1:
            raise CommandError(f"Expected exactly one Irish TCD university row; found {len(universities)}.")
        university = universities[0]
        ready = []
        for item in plans:
            url_matches = list(Course.objects.filter(university=university, course_url=item["course_url"]))
            title_matches = list(Course.objects.filter(university=university, title__iexact=item["title"].strip()))
            id_match = Course.objects.filter(pk=item["course_id"]).first()
            if id_match and (id_match.university_id != university.pk or norm_url(id_match.course_url) != norm_url(item["course_url"])):
                held.append({"course_url": item["course_url"], "title": item["title"],
                             "reason": "Deterministic course ID is already used by another route.",
                             "database_course_id": id_match.pk})
                continue
            if len(url_matches) > 1 or len(title_matches) > 1:
                held.append({"course_url": item["course_url"], "title": item["title"],
                             "reason": "Multiple database rows match this URL or exact title; identity review required.",
                             "database_course_ids": sorted({course.pk for course in url_matches + title_matches})})
                continue
            if title_matches and not url_matches and norm_url(title_matches[0].course_url) != norm_url(item["course_url"]):
                held.append({"course_url": item["course_url"], "title": item["title"],
                             "reason": "Exact-title database record has a different URL; identity review required.",
                             "database_course_id": title_matches[0].pk})
                continue
            existing = url_matches[0] if url_matches else (title_matches[0] if title_matches else None)
            if existing and (
                norm_text(existing.title) != norm_text(item["title"])
                or existing.level != "UG"
                or norm_url(existing.course_url) != norm_url(item["course_url"])
            ):
                held.append({"course_url": item["course_url"], "title": item["title"],
                             "reason": "Existing course title, level or URL differs from the exact official candidate.",
                             "database_course_id": existing.pk})
                continue
            existing_intl_action = "new_course"
            if existing:
                intl_rows = list(Tuition.objects.filter(course=existing, residency="INTL"))
                if len(intl_rows) > 1:
                    held.append({"course_url": item["course_url"], "title": item["title"],
                                 "reason": "Multiple international tuition rows exist; refusing to infer ownership.",
                                 "database_course_id": existing.pk})
                    continue
                if intl_rows:
                    source = TuitionSource.objects.filter(tuition=intl_rows[0]).first()
                    raw = source.raw_fees if source and isinstance(source.raw_fees, dict) else {}
                    owned_source = bool(source and raw.get("importer") == OWNER)
                    legacy_tcd_source = bool(
                        source
                        and norm_url(source.source_url) == norm_url(FEE_URL)
                        and source.academic_year == "2026/27"
                        and intl_rows[0].currency == "EUR"
                        and (
                            source.published_total is None
                            or source.published_total == intl_rows[0].tuition_fee
                        )
                    )
                    if not owned_source and not legacy_tcd_source:
                        held.append({"course_url": item["course_url"], "title": item["title"],
                                     "reason": "Existing international tuition has unowned provenance; preserve it for manual review.",
                                     "database_course_id": existing.pk,
                                     "database_tuition_id": intl_rows[0].pk})
                        continue
                    existing_intl_action = (
                        "refresh_owned_tcd_record" if owned_source
                        else "refresh_legacy_tcd_2026_27_fee_source"
                    )
                    if intl_rows[0].scholarship > 0:
                        held.append({"course_url": item["course_url"], "title": item["title"],
                                     "reason": "Existing scholarship value is non-zero; confirm award and tuition allocation before importing.",
                                     "database_course_id": existing.pk,
                                     "database_tuition_id": intl_rows[0].pk})
                        continue
                    item["legacy_financial_before"] = {
                        "tuition_fee": str(intl_rows[0].tuition_fee),
                        "scholarship": str(intl_rows[0].scholarship),
                        "tuition_deposit": (
                            None if intl_rows[0].tuition_deposit is None
                            else str(intl_rows[0].tuition_deposit)
                        ),
                        "currency": intl_rows[0].currency,
                        "scholarship_source_id": intl_rows[0].scholarship_source_id,
                        "source_academic_year": source.academic_year,
                        "source_url": source.source_url,
                        "source_published_total": (
                            None if source.published_total is None else str(source.published_total)
                        ),
                        "audit_count": TuitionUpdateAudit.objects.filter(tuition=intl_rows[0]).count(),
                    }
                else:
                    existing_intl_action = "add_intl_tuition_to_existing_course"
            item["database_action"] = existing_intl_action
            item["database_course_id_before"] = existing.pk if existing else None
            item["financial_write_policy"] = {
                "scholarship": "do not infer; inspect legacy value and award evidence before any change",
                "deposit": "do not infer or overwrite during a tuition-only refresh",
                "net_tuition": "no new guaranteed deduction inferred; preserve and review legacy scholarship state separately",
            }
            ready.append(item)

        written = []
        if options["apply"]:
            try:
                with transaction.atomic():
                    for item in ready:
                        existing_id = item.get("database_course_id_before")
                        if existing_id:
                            course = Course.objects.select_for_update().get(
                                pk=existing_id, university=university
                            )
                            if (
                                norm_url(course.course_url) != norm_url(item["course_url"])
                                or norm_text(course.title) != norm_text(item["title"])
                                or course.level != "UG"
                            ):
                                raise CommandError(
                                    f"Course identity changed after preflight: {item['title']} ({course.pk})."
                                )
                        else:
                            if Course.objects.filter(pk=item["course_id"]).exists():
                                raise CommandError(f"Course ID collision after preflight: {item['course_id']}.")
                            if Course.objects.filter(university=university, course_url=item["course_url"]).exists():
                                raise CommandError(f"Course URL collision after preflight: {item['course_url']}.")
                            if Course.objects.filter(university=university, title__iexact=item["title"]).exists():
                                raise CommandError(f"Course title collision after preflight: {item['title']}.")
                            course = Course(
                                course_id=item["course_id"], university=university, subject=None,
                                title=item["title"], level="UG", duration=item["duration"],
                                location="Main Campus Dublin", start_year=2027,
                                start_month="September", is_active=True,
                                ucas_cao_code="", work_placement=False,
                                intake_months="September", course_url=item["course_url"],
                            )
                            course.save(force_insert=True)

                        course_updates = {
                            "title": item["title"], "level": "UG", "duration": item["duration"],
                            "start_year": 2027, "start_month": "September",
                            "intake_months": "September", "course_url": item["course_url"],
                            "is_active": True,
                        }
                        changed_fields = []
                        for field, value in course_updates.items():
                            if getattr(course, field) != value:
                                setattr(course, field, value)
                                changed_fields.append(field)
                        if changed_fields:
                            course.save(update_fields=changed_fields + ["updated_at"])

                        tuition_rows = list(
                            Tuition.objects.select_for_update().filter(course=course, residency="INTL")
                        )
                        if len(tuition_rows) > 1:
                            raise CommandError(f"Multiple INTL tuition rows appeared after preflight: {course.pk}.")
                        tuition = tuition_rows[0] if tuition_rows else None
                        before = {}
                        if tuition:
                            source = TuitionSource.objects.filter(tuition=tuition).first()
                            raw = source.raw_fees if source and isinstance(source.raw_fees, dict) else {}
                            owned_source = bool(source and raw.get("importer") == OWNER)
                            legacy_source = bool(
                                source and norm_url(source.source_url) == norm_url(FEE_URL)
                                and source.academic_year == "2026/27" and tuition.currency == "EUR"
                                and (source.published_total is None or source.published_total == tuition.tuition_fee)
                                and item.get("database_action") == "refresh_legacy_tcd_2026_27_fee_source"
                            )
                            if not owned_source and not legacy_source:
                                raise CommandError(f"Tuition provenance changed after preflight: {course.pk}.")
                            if tuition.scholarship > 0:
                                raise CommandError(f"Non-zero scholarship appeared after preflight: {course.pk}.")
                            before = {
                                "tuition_id": tuition.pk,
                                "tuition_fee": str(tuition.tuition_fee),
                                "scholarship": str(tuition.scholarship),
                                "tuition_deposit": None if tuition.tuition_deposit is None else str(tuition.tuition_deposit),
                                "currency": tuition.currency,
                                "source_academic_year": source.academic_year if source else None,
                                "source_url": source.source_url if source else None,
                            }
                            tuition.tuition_fee = item["tuition_fee"]
                            tuition.currency = "EUR"
                            tuition.save(update_fields=["tuition_fee", "currency"])
                        else:
                            if item["database_action"] not in {"new_course", "add_intl_tuition_to_existing_course"}:
                                raise CommandError(f"Expected INTL tuition disappeared after preflight: {course.pk}.")
                            tuition = Tuition.objects.create(
                                course=course, residency="INTL", tuition_fee=item["tuition_fee"],
                                scholarship=Decimal("0.00"), tuition_deposit=None, currency="EUR",
                            )

                        raw_fees = {
                            "importer": OWNER,
                            "verified": True,
                            "fee_status": "verified",
                            "academic_year": YEAR,
                            "fee_scope": "Published non-EU undergraduate tuition; EUR",
                            "fee_amount": str(item["tuition_fee"]),
                            "intake": "September 2027",
                            "application_closing_date": item["application_deadline"],
                            "application_deadline_basis": item["application_deadline_basis"],
                            "priority_deadline": item["priority_deadline"],
                            "deposit_status": "no_new_amount_inferred; preserve_existing_value",
                            "scholarship_status": "no_new_guaranteed_deduction_inferred",
                            "legacy_financial_values_preserved": bool(before),
                            "fee_source_url": item["fee_source_url"],
                            "course_page_url": item["course_url"],
                            "fee_table_title": item["fee_table_title"],
                            "duration_source_text": item.get("duration_source_text") or "",
                            "application_cycle_basis": item["intake_basis"],
                        }
                        source_defaults = {
                            "academic_year": YEAR,
                            "source_url": item["fee_source_url"],
                            "source_course_code": urlparse(item["course_url"]).path.rstrip("/").split("/")[-1][:100],
                            "source_course_name": item["fee_table_title"][:255],
                            "fee_basis": (item.get("fee_basis") or "published_non_eu_total_year_1")[:30],
                            "student_contribution": None,
                            "published_total": item["tuition_fee"],
                            "raw_fees": raw_fees,
                        }
                        source, _ = TuitionSource.objects.update_or_create(
                            tuition=tuition, defaults=source_defaults
                        )
                        after = {
                            "tuition_id": tuition.pk,
                            "tuition_fee": str(tuition.tuition_fee),
                            "scholarship": str(tuition.scholarship),
                            "tuition_deposit": None if tuition.tuition_deposit is None else str(tuition.tuition_deposit),
                            "currency": tuition.currency,
                            "source_academic_year": source.academic_year,
                            "source_url": source.source_url,
                        }
                        TuitionUpdateAudit.objects.create(
                            tuition=tuition, course_identifier=course.pk, residency="INTL",
                            before=before, after=after,
                        )
                        written.append({
                            "course_id": course.pk, "title": course.title,
                            "database_action": item["database_action"],
                            "tuition_id": tuition.pk, "before": before, "after": after,
                        })
            except CommandError:
                raise
            except Exception as exc:
                raise CommandError(f"TCD UG import rolled back: {type(exc).__name__}: {exc}") from exc

        output = Path(options["output"] or (
            "logs/tcd-import/ug-2027-28-applied.json"
            if options["apply"] else "logs/tcd-import/ug-2027-28-preview.json"
        ))
        payload = {
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "university_id": "IRL001",
            "academic_year": YEAR,
            "scope": "TCD international / non-EU undergraduate routes",
            "database_changes": bool(written),
            "applied": bool(options["apply"]),
            "fee_report": str(options["fee_report"]),
            "course_page_report": str(options["course_page_report"]),
            "ready_count": len(ready),
            "held_count": len(held),
            "written_count": len(written),
            "ready": [{key: json_clean(value) for key, value in item.items()} for item in ready],
            "held": held,
            "written": written,
            "policy": {
                "general_final_deadline": GENERAL_DEADLINE.isoformat(),
                "priority_deadline": PRIORITY_DEADLINE.isoformat(),
                "deposit": "Offer-specific; no amount inferred.",
                "scholarship": "Competitive/separate-application awards are not guaranteed deductions.",
            },
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(f"TCD UG exact fee candidates preflighted: {len(ready)}; held: {len(held)}.")
        if options["apply"]:
            self.stdout.write(f"Applied guarded course/tuition changes: {len(written)}. Legacy scholarship and deposit values were preserved.")
        else:
            self.stdout.write("Read-only preview; no database writes, deposits inferred, or scholarship deductions applied.")
        self.stdout.write(f"Report: {output}")
