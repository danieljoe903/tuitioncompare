"""Guarded Home-only import for City St George's course C_UK020_192."""

import csv
import hashlib
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit


ROOT = Path(__file__).resolve().parents[5]
BATCH = ROOT / "data/universities/uk/city_st_georges/import_batch_20261216_batch13"
MANIFEST = BATCH / "uk020_verified_import_batch13_20261216.json"
COURSES = BATCH / "uk020_courses_import_batch13.csv"
FEES = BATCH / "uk020_tuition_import_batch13.csv"
LEDGER = BATCH / "uk020_course_verification_ledger_batch13.csv"
SOURCE_COURSES = ROOT / "data/courses.csv"
SOURCE_FEES = ROOT / "data/tuition_fees.csv"

COURSE_ID = "C_UK020_192"
TITLE = "BSc (Hons) Computer Science with Integrated Foundation Year"
URL = "https://www.citystgeorges.ac.uk/prospective-students/courses/foundation/computer-science-foundation/2027"
HOME_FEE = Decimal("10050.00")
EXCLUSION_START = date(2026, 12, 15)
EXCLUSION_END = date(2027, 1, 10)
EXPECTED_DEADLINE = "2027-01-13 18:00 UK time (UCAS equal-consideration date for most undergraduate routes)"
LEGACY_FEES = {
    "INTL": (Decimal("23500.00"), Decimal("3000.00"), Decimal("3000.00")),
    "EU": (Decimal("23500.00"), Decimal("3000.00"), Decimal("0.00")),
}


def read_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def amount(value, label, blank=False):
    if value is None or not str(value).strip():
        if blank:
            return None
        raise CommandError(f"Missing amount: {label}")
    try:
        return Decimal(str(value).replace(",", "").replace("£", "").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError) as exc:
        raise CommandError(f"Invalid amount for {label}: {value!r}") from exc


def snapshot(row):
    return {
        "tuition_fee": str(row.tuition_fee),
        "scholarship": str(row.scholarship),
        "tuition_deposit": None if row.tuition_deposit is None else str(row.tuition_deposit),
        "currency": row.currency,
    }


def normalized_url(value):
    parts = urlsplit(value if "://" in value else f"https://{value}")
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), "", ""))


class Command(BaseCommand):
    help = "Preview or apply guarded Home-only UK020 batch 13 for C_UK020_192."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Write only after reviewing the dry-run output.")

    def handle(self, *args, **options):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        if (manifest.get("university_id") != "UK020" or manifest.get("batch") != "13"
                or manifest.get("database_write_performed") is not False
                or manifest.get("database_import_authorized") is not True):
            raise CommandError("Batch manifest identity/state failed.")
        for key, path in (("courses_sha256", COURSES), ("tuition_sha256", FEES),
                          ("ledger_sha256", LEDGER), ("importer_sha256", Path(__file__))):
            if hashlib.sha256(path.read_bytes()).hexdigest() != manifest.get(key):
                raise CommandError(f"Batch integrity check failed for {path.name}.")
        if manifest.get("included_course_ids") != [COURSE_ID] or manifest.get("included_course_count") != 1:
            raise CommandError("Batch scope is not the single reviewed C_UK020_192 record.")

        course_rows = [r for r in read_rows(COURSES) if r.get("course_id") == COURSE_ID]
        fee_rows = [r for r in read_rows(FEES) if r.get("course_id") == COURSE_ID]
        ledger_rows = [r for r in read_rows(LEDGER) if r.get("course_id") == COURSE_ID]
        seed_rows = [r for r in read_rows(SOURCE_COURSES) if r.get("course_id") == COURSE_ID]
        seed_fee_rows = [r for r in read_rows(SOURCE_FEES) if r.get("course_id") == COURSE_ID]
        if len(course_rows) != 1 or len(fee_rows) != 1 or len(ledger_rows) != 1 or len(seed_rows) != 1:
            raise CommandError("Expected exactly one course, one Home fee, one ledger row, and one seed course row.")
        data, fee_data, evidence, seed = course_rows[0], fee_rows[0], ledger_rows[0], seed_rows[0]
        if data.get("university_id") != "UK020" or data.get("title") != TITLE or data.get("course_url") != URL:
            raise CommandError("Course ID/title/official URL differs from the reviewed exact route.")
        if data.get("start_year") != "2027" or data.get("start_month") != "September" or data.get("duration_years") != "4 Years":
            raise CommandError("Reviewed September 2027 intake or four-year duration changed.")
        if (evidence.get("database_import_authorized") not in {"false", "true"}
                or evidence.get("review_status") != "ready_for_guarded_import_review"
                or evidence.get("route_status") != "integrated_foundation_route_confirmed_home_only"):
            raise CommandError("Ledger does not mark this exact Home-only route as a pending guarded-import candidate.")
        if (evidence.get("verified_fee_academic_year") != "2027/28"
                or not evidence.get("verified_intake", "").startswith("September 2027")):
            raise CommandError("Verified intake or tuition year changed in the ledger.")
        if evidence.get("application_deadline") != EXPECTED_DEADLINE:
            raise CommandError("Application deadline changed; recheck the 10 January exclusion screen.")
        deadline_day = date.fromisoformat(evidence["application_deadline"].split()[0])
        if EXCLUSION_START <= deadline_day <= EXCLUSION_END:
            raise CommandError("Application deadline falls inside the excluded date window.")
        if fee_data.get("residency") != "HOME" or fee_data.get("academic_year") != "2027/28":
            raise CommandError("The import must contain exactly the verified Home fee for 2027/28.")
        if (amount(fee_data.get("tuition_fee"), "Home fee") != HOME_FEE
                or amount(fee_data.get("scholarship_amount"), "scholarship") != Decimal("0.00")
                or fee_data.get("tuition_deposit", "").strip() or fee_data.get("currency") != "GBP"):
            raise CommandError("Home fee row differs from the reviewed fee, zero confirmed award, or NULL deposit.")
        if len(fee_rows) != 1:
            raise CommandError("Home-only batch must contain exactly one tuition row; International is N/A.")

        course = Course.objects.filter(pk=COURSE_ID, university_id="UK020").first()
        if course is None or not course.is_active:
            raise CommandError("C_UK020_192 is missing or inactive; keep it pending for database review.")
        old_url = seed.get("course_url", "")
        if old_url.startswith("www."):
            old_url = "https://" + old_url
        if (course.title not in {seed.get("title"), TITLE}
                or course.start_year not in {int(seed.get("start_year") or 0), 2027}
                or course.start_month not in {seed.get("start_month"), "September"}
                or course.duration not in {seed.get("duration_years"), data.get("duration_years")}
                or normalized_url(course.course_url) not in {normalized_url(seed.get("course_url", "")), normalized_url(old_url), normalized_url(URL)}):
            raise CommandError("Current course details are outside the reviewed before/after values.")

        current_fees = list(Tuition.objects.filter(course=course).order_by("residency", "pk"))
        by_residency = {}
        home_source = None
        for row in current_fees:
            if row.residency in by_residency or row.residency not in {"HOME", "EU", "INTL"}:
                raise CommandError(f"Duplicate or unreviewed current tuition scope: {row.residency}.")
            if row.scholarship_source_id is not None:
                raise CommandError(f"Linked scholarship on {row.residency}; manual review required.")
            source = TuitionSource.objects.filter(tuition=row).first()
            if source is not None and row.residency != "HOME":
                raise CommandError(f"Existing tuition source on {row.residency}; manual reconciliation required.")
            if source is not None:
                expected_raw = {
                    "academic_year": "2027/28", "residency": "HOME", "verified_fee_gbp": "10050.00",
                    "scholarship_deduction_gbp": "0.00", "net_fee_gbp": "10050.00",
                    "deposit": "not published; store NULL",
                    "international_status": "N/A; route currently Home-student only",
                    "discount_note": "Conditional alumni discount not deducted without confirmed eligibility/award",
                }
                if (source.academic_year != "2027/28" or source.source_url != URL
                        or source.source_course_code != COURSE_ID or source.source_course_name != TITLE
                        or source.fee_basis != "annual_tuition" or source.student_contribution is not None
                        or source.published_total is not None or source.raw_fees != expected_raw):
                    raise CommandError("Existing Home tuition provenance differs from this batch; manual review required.")
                home_source = source
            by_residency[row.residency] = row

        deletions = []
        for residency, expected in LEGACY_FEES.items():
            row = by_residency.get(residency)
            if row is None:
                continue
            legacy_seed = next((r for r in seed_fee_rows if r.get("residency") == residency), None)
            if legacy_seed is None:
                raise CommandError(f"No source baseline exists to safely clear {residency} legacy tuition.")
            actual = (amount(row.tuition_fee, "legacy tuition"), amount(row.scholarship, "legacy scholarship"),
                      amount(row.tuition_deposit, "legacy deposit", True))
            seeded = (amount(legacy_seed.get("tuition_fee"), "seed tuition"),
                      amount(legacy_seed.get("scholarship_amount"), "seed scholarship"),
                      amount(legacy_seed.get("tuition_deposit"), "seed deposit", True))
            if actual != expected or seeded != expected or row.currency != "GBP" or legacy_seed.get("currency") != "GBP":
                raise CommandError(f"{residency} row differs from exact legacy seed values; refusing removal.")
            deletions.append(row)

        home = by_residency.get("HOME")
        if home is not None:
            seed_home = next((r for r in seed_fee_rows if r.get("residency") == "HOME"), None)
            if (amount(home.tuition_fee, "current Home fee") != HOME_FEE
                    or amount(home.scholarship, "current Home scholarship") != Decimal("0.00")
                    or home.tuition_deposit is not None or home.currency != "GBP"):
                if seed_home is None or (
                    amount(home.tuition_fee, "current Home fee") != amount(seed_home.get("tuition_fee"), "seed Home fee")
                    or amount(home.scholarship, "current Home scholarship") != amount(seed_home.get("scholarship_amount"), "seed Home award")
                    or amount(home.tuition_deposit, "current Home deposit", True) != amount(seed_home.get("tuition_deposit"), "seed Home deposit", True)
                    or home.currency != seed_home.get("currency")
                ):
                    raise CommandError("Current Home tuition differs from the reviewed target and seed baseline.")
        unexpected = set(by_residency) - {"HOME", "EU", "INTL"}
        if unexpected:
            raise CommandError(f"Unreviewed current residency rows: {sorted(unexpected)}")

        self.stdout.write(f"{COURSE_ID} | {TITLE} | September 2027 | 4 Years FT | HOME £{HOME_FEE:.2f} | INTL N/A (route currently Home-student only) | scholarship £0.00 | net Home £{HOME_FEE:.2f} | deposit NULL | UCAS equal-consideration 13 Jan 2027 18:00 UK time")
        self.stdout.write(f"Guarded legacy removals: {', '.join(row.residency for row in deletions) or 'none'}; Home row: {'update existing' if home else 'create'}.")
        self.stdout.write("Preflight passed: 1 course; 1 Home tuition row; no International/EU fee rows in the target batch.")
        if home is not None and home_source is not None and not deletions:
            self.stdout.write("Batch 13 is already applied; saved Home fee and provenance match. No re-import is needed.")
            return
        if not options["apply"]:
            self.stdout.write(self.style.WARNING("Dry run only; no database changes made."))
            self.stdout.write("Re-run with --apply only after reviewing this output.")
            return

        with transaction.atomic():
            course.title = TITLE
            course.duration = data["duration_years"]
            course.start_year = 2027
            course.start_month = "September"
            course.intake_months = "September"
            course.course_url = URL
            course.save(update_fields=["title", "duration", "start_year", "start_month", "intake_months", "course_url", "updated_at"])
            for row in deletions:
                TuitionUpdateAudit.objects.create(tuition=row, course_identifier=COURSE_ID, residency=row.residency,
                                                  before=snapshot(row), after={"status": "removed_home_only_route_ineligible_legacy_fee"})
                row.delete()
            tuition = home or Tuition(course=course, residency="HOME")
            before = snapshot(tuition) if tuition.pk else {}
            tuition.tuition_fee = HOME_FEE
            tuition.scholarship = Decimal("0.00")
            tuition.scholarship_source = None
            tuition.tuition_deposit = None
            tuition.currency = "GBP"
            tuition.save()
            after = snapshot(tuition)
            TuitionSource.objects.update_or_create(
                tuition=tuition,
                defaults={"academic_year": "2027/28", "source_url": URL, "source_course_code": COURSE_ID,
                          "source_course_name": TITLE, "fee_basis": "annual_tuition", "student_contribution": None,
                          "published_total": None,
                          "raw_fees": {"academic_year": "2027/28", "residency": "HOME", "verified_fee_gbp": "10050.00",
                                       "scholarship_deduction_gbp": "0.00", "net_fee_gbp": "10050.00",
                                       "deposit": "not published; store NULL", "international_status": "N/A; route currently Home-student only",
                                       "discount_note": "Conditional alumni discount not deducted without confirmed eligibility/award"}}
            )
            TuitionUpdateAudit.objects.create(tuition=tuition, course_identifier=COURSE_ID, residency="HOME",
                                              before=before, after=after)
        self.stdout.write(self.style.SUCCESS(
            f"Imported {COURSE_ID} with one verified Home tuition row; removed {len(deletions)} guarded legacy rows."
        ))
