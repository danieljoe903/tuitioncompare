"""Guarded import for five matched UK020 September 2027 routes.

Dry-run by default. Pass --apply only after reviewing the preflight. Scope is
fixed to five course rows and their HOME/INTL tuition rows. No deadlines,
EU rows, scholarships, or unrelated courses are modified.
"""
import csv
import hashlib
import json
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.models import Course, Tuition

ROOT = Path(__file__).resolve().parents[3]
BATCH = ROOT / "data" / "universities" / "uk" / "city_st_georges" / "import_batch_20261214_batch8"
MANIFEST = BATCH / "uk020_verified_import_batch8_20261214.json"
COURSES = BATCH / "uk020_courses_import.csv"
FEES = BATCH / "uk020_tuition_import.csv"
LEDGER = BATCH / "uk020_course_verification_ledger_20261214.csv"
SOURCE_COURSES = ROOT / "data" / "courses.csv"
EXCLUSION_START = date(2026, 12, 14)
EXCLUSION_END = date(2027, 1, 10)
APPROVED_IDS = {
    "C_UK020_181", "C_UK020_182", "C_UK020_184", "C_UK020_188", "C_UK020_189",
}
DURATION_FOR_DATABASE = {cid: "12 mo FT" for cid in APPROVED_IDS}
EXPECTED_FEES = {
    "C_UK020_181": {"HOME": Decimal("17000.00"), "INTL": Decimal("32500.00")},
    "C_UK020_182": {"HOME": Decimal("17000.00"), "INTL": Decimal("31000.00")},
    "C_UK020_184": {"HOME": Decimal("13000.00"), "INTL": Decimal("20000.00")},
    "C_UK020_188": {"HOME": Decimal("25000.00"), "INTL": Decimal("35750.00")},
    "C_UK020_189": {"HOME": Decimal("20500.00"), "INTL": Decimal("31000.00")},
}
EXPECTED_DEPOSITS = {
    "C_UK020_181": Decimal("2000.00"),
    "C_UK020_182": Decimal("2000.00"),
    "C_UK020_184": None,
    "C_UK020_188": Decimal("2000.00"),
    "C_UK020_189": Decimal("2000.00"),
}
EXPECTED_STATUS = {
    "C_UK020_181": "financially_verified_title_duration_correction_required",
    "C_UK020_182": "financially_verified_title_duration_correction_required",
    "C_UK020_184": "financially_verified_intake_correction_required",
    "C_UK020_188": "financially_verified_title_duration_correction_required",
    "C_UK020_189": "financially_verified_title_duration_correction_required",
}


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def money(value, label, allow_blank=False):
    if value is None or not str(value).strip():
        if allow_blank:
            return None
        raise CommandError(f"Missing amount for {label}")
    try:
        return Decimal(str(value).replace("£", "").replace(",", "").strip())
    except InvalidOperation as exc:
        raise CommandError(f"Invalid amount for {label}: {value!r}") from exc


class Command(BaseCommand):
    help = "Preview or import UK020 guarded batch 8 (five September 2027 routes)."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Apply only after reviewing the preflight.")

    def handle(self, *args, **options):
        manifest = self._manifest()
        for key, path in (("course_batch_sha256", COURSES),
                          ("tuition_batch_sha256", FEES),
                          ("verification_ledger_sha256", LEDGER)):
            if not manifest.get(key) or hashlib.sha256(path.read_bytes()).hexdigest() != manifest[key]:
                raise CommandError(f"Batch integrity check failed for {path.name}.")

        ids = manifest.get("included_course_ids", [])
        if set(ids) != APPROVED_IDS or len(ids) != len(APPROVED_IDS):
            raise CommandError("Batch 8 ID list differs from its fixed approved scope.")
        course_rows = self._unique_rows(COURSES, APPROVED_IDS, "course CSV")
        source_rows = self._unique_rows(SOURCE_COURSES, APPROVED_IDS, "source course CSV")
        ledger_rows = self._unique_rows(LEDGER, APPROVED_IDS, "verification ledger")
        fee_rows = self._fee_rows()
        plan = self._build_plan(course_rows, source_rows, ledger_rows, fee_rows)
        self._show_plan(plan)

        if not options["apply"]:
            self.stdout.write(self.style.WARNING("Dry run only; no database changes made."))
            self.stdout.write("Re-run with --apply after reviewing this output.")
            return

        with transaction.atomic():
            for item in plan:
                course = item["course"]
                course.title = item["title"]
                course.duration = item["duration"]
                course.start_year = 2027
                course.start_month = "September"
                course.intake_months = "September"
                course.course_url = item["course_url"]
                course.save(update_fields=["title", "duration", "start_year", "start_month",
                                          "intake_months", "course_url", "updated_at"])
                for fee in item["fees"]:
                    record = fee["record"]
                    if record is None:
                        Tuition.objects.create(course=course, residency=fee["residency"],
                                               tuition_fee=fee["tuition_fee"],
                                               scholarship=Decimal("0.00"),
                                               tuition_deposit=fee["tuition_deposit"], currency="GBP")
                    else:
                        record.tuition_fee = fee["tuition_fee"]
                        record.scholarship = Decimal("0.00")
                        record.tuition_deposit = fee["tuition_deposit"]
                        record.currency = "GBP"
                        record.save(update_fields=["tuition_fee", "scholarship", "tuition_deposit", "currency"])
        self.stdout.write(self.style.SUCCESS(
            f"Imported {len(plan)} UK020 course records and {sum(len(x['fees']) for x in plan)} Home/International tuition records."
        ))

    def _manifest(self):
        try:
            value = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise CommandError(f"Missing batch manifest: {MANIFEST}") from exc
        if value.get("university_id") != "UK020" or value.get("batch") != "8":
            raise CommandError("Manifest does not identify UK020 batch 8.")
        if value.get("database_write_performed") is not False:
            raise CommandError("Manifest must state that no database write has been performed.")
        return value

    @staticmethod
    def _unique_rows(path, ids, label):
        result = {}
        for row in read_csv(path):
            cid = row.get("course_id", "")
            if cid in ids:
                if cid in result:
                    raise CommandError(f"Duplicate {label} ID: {cid}")
                result[cid] = row
        if set(result) != ids:
            raise CommandError(f"{label} is missing IDs: {sorted(ids - set(result))}")
        return result

    def _fee_rows(self):
        found = {cid: {} for cid in APPROVED_IDS}
        rows = read_csv(FEES)
        if len(rows) != len(APPROVED_IDS) * 2:
            raise CommandError("Tuition CSV must contain exactly two rows per approved course.")
        for row in rows:
            cid = row.get("course_id", "")
            residency = row.get("residency", "")
            if cid not in APPROVED_IDS or row.get("academic_year") != "2027":
                raise CommandError(f"Unexpected tuition row: {cid}/{row.get('academic_year')}")
            if residency not in {"HOME", "INTL"} or residency in found[cid]:
                raise CommandError(f"Unexpected or duplicate tuition row: {cid}/{residency}")
            found[cid][residency] = row
        for cid, values in found.items():
            if set(values) != {"HOME", "INTL"}:
                raise CommandError(f"Expected exactly HOME and INTL tuition for {cid}.")
        return found

    @staticmethod
    def _dates(text):
        return [date.fromisoformat(x) for x in re.findall(r"20\d{2}-\d{2}-\d{2}", text or "")]

    def _build_plan(self, courses, source, ledger, fees):
        plan = []
        for cid in sorted(APPROVED_IDS):
            row, original, evidence = courses[cid], source[cid], ledger[cid]
            if evidence.get("route_status", "") not in {
                "confirmed_match_with_seeded_pathway_mismatch",
                "confirmed_match_with_seeded_intake_mismatch",
            }:
                raise CommandError(f"{cid} is not an explicitly approved route match.")
            if evidence.get("review_status") != EXPECTED_STATUS[cid]:
                raise CommandError(f"{cid} failed the expected review status check.")
            if original.get("title") != evidence.get("stored_title"):
                raise CommandError(f"Source title changed since review: {cid}.")
            if (row.get("university_id") != "UK020" or row.get("start_year") != "2027"
                    or row.get("start_month") != "September"):
                raise CommandError(f"{cid} is not a September 2027 UK020 course row.")
            if (row.get("title") != evidence.get("matched_official_title")
                    or row.get("course_url") != evidence.get("official_course_url")):
                raise CommandError(f"Official title/URL differs from reviewed evidence: {cid}.")
            expected_duration = evidence.get("verified_duration", "")
            if not expected_duration or row.get("duration_years") != expected_duration:
                raise CommandError(f"Duration differs from reviewed evidence: {cid}.")

            # Application/registration are checked independently of CAS and scholarship dates.
            dated = self._dates(evidence.get("application_deadline", "")) + self._dates(evidence.get("registration_deadline", ""))
            if any(EXCLUSION_START <= day <= EXCLUSION_END for day in dated):
                raise CommandError(f"{cid} has an application/registration deadline in the excluded window.")
            if any(day < date.today() for day in dated):
                raise CommandError(f"{cid} has a past application/registration deadline.")
            if cid in {"C_UK020_181", "C_UK020_182", "C_UK020_188", "C_UK020_189"}:
                if "Rolling" not in evidence.get("application_deadline_type", ""):
                    raise CommandError(f"{cid} lacks the reviewed Bayes rolling-admission disposition.")
                if evidence.get("registration_deadline", "").find("5 days before induction") < 0:
                    raise CommandError(f"{cid} lacks the reviewed Bayes registration condition.")
            elif "no exact course-specific" not in evidence.get("application_deadline_type", "").lower():
                raise CommandError(f"{cid} lacks the reviewed course-specific application-deadline status.")

            expected_deposit = EXPECTED_DEPOSITS[cid]
            for residency in ("HOME", "INTL"):
                fee_row = fees[cid][residency]
                if fee_row.get("university_id") != "UK020" or fee_row.get("currency") != "GBP":
                    raise CommandError(f"Unexpected university/currency for {cid}/{residency}.")
                amount = money(fee_row.get("tuition_fee"), f"{cid}/{residency}")
                if amount != EXPECTED_FEES[cid][residency]:
                    raise CommandError(f"Tuition differs from approved amount: {cid}/{residency}.")
                if money(fee_row.get("scholarship_amount"), f"scholarship {cid}/{residency}") != Decimal("0.00"):
                    raise CommandError(f"Unconfirmed scholarship deduction is not allowed: {cid}/{residency}.")
                deposit = money(fee_row.get("tuition_deposit"), f"deposit {cid}/{residency}", allow_blank=True)
                if deposit != expected_deposit:
                    raise CommandError(f"Deposit differs from confirmed/unknown disposition: {cid}/{residency}.")
                if expected_deposit is not None and money(evidence.get("deposit_amount_gbp"), f"ledger deposit {cid}") != expected_deposit:
                    raise CommandError(f"Ledger does not support the fixed deposit for {cid}.")
                if expected_deposit is None and fee_row.get("tuition_deposit", "").strip():
                    raise CommandError(f"Do not store an unverified deposit for {cid}.")
                fee_field = "home_fee_2027_28_gbp" if residency == "HOME" else "international_fee_2027_28_gbp"
                if money(evidence.get(fee_field), f"ledger {cid}/{residency}") != amount:
                    raise CommandError(f"Tuition differs from reviewed ledger: {cid}/{residency}.")

            course = Course.objects.filter(pk=cid, university_id="UK020").first()
            if course is None:
                raise CommandError(f"Course {cid} is missing from the database.")
            if not course.is_active:
                raise CommandError(f"Course {cid} is inactive; separate review is required.")
            duration = DURATION_FOR_DATABASE[cid]
            if len(duration) > Course._meta.get_field("duration").max_length:
                raise CommandError(f"Database duration is too long for {cid}.")
            fee_plan = []
            for residency in ("HOME", "INTL"):
                existing = list(Tuition.objects.filter(course=course, residency=residency).order_by("pk"))
                if len(existing) > 1:
                    raise CommandError(f"Duplicate database tuition rows for {cid}/{residency}.")
                fee_plan.append({"residency": residency,
                                 "tuition_fee": EXPECTED_FEES[cid][residency],
                                 "tuition_deposit": expected_deposit,
                                 "record": existing[0] if existing else None})
            plan.append({"course_id": cid, "course": course, "title": row["title"],
                         "duration": duration, "course_url": row["course_url"], "fees": fee_plan})
        return plan

    def _show_plan(self, plan):
        for item in plan:
            fees = ", ".join(f"{f['residency']} £{f['tuition_fee']:.2f}" for f in item["fees"])
            deposit = "unconfirmed (NULL)" if item["fees"][0]["tuition_deposit"] is None else "£2,000 confirmed"
            self.stdout.write(f"{item['course_id']} | {item['title']} | duration stored as {item['duration']} | {fees} | deposit {deposit} | scholarship deduction £0.00")
        self.stdout.write(f"Preflight passed: {len(plan)} courses; {sum(len(x['fees']) for x in plan)} tuition rows.")
