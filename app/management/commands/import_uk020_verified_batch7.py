"""Guarded import for UK020 September 2027 matches C_UK020_157,160,161,168–171.

Dry-run by default. Pass --apply only after reviewing the full preflight. The
command changes only the listed active UK020 Course rows and their HOME/INTL
Tuition rows; it sets no scholarship deduction and clears unsupported deposits.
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
BASE = ROOT / "data" / "universities" / "uk" / "city_st_georges"
BATCH = BASE / "import_batch_20261214_batch7"
MANIFEST = BATCH / "uk020_verified_import_batch7_20261214.json"
LEDGER = BATCH / "uk020_course_verification_ledger_20261214.csv"
COURSES = BATCH / "uk020_courses_import.csv"
FEES = BATCH / "uk020_tuition_import.csv"
SOURCE_COURSES = ROOT / "data" / "courses.csv"
EXCLUSION_START = date(2026, 12, 14)
EXCLUSION_END = date(2027, 1, 10)

APPROVED_IDS = {
    "C_UK020_157", "C_UK020_160", "C_UK020_161", "C_UK020_168",
    "C_UK020_169", "C_UK020_170", "C_UK020_171",
}
DURATION_FOR_DATABASE = {
    "C_UK020_157": "1 yr FT; PT 2 yr",
    "C_UK020_160": "1 yr FT; PT 2 yr",
    "C_UK020_161": "1 yr FT; PT 2 yr",
    "C_UK020_168": "12 mo FT; PT 24 mo",
    "C_UK020_169": "1 yr FT; PT 2 yr",
    "C_UK020_170": "1 yr FT; PT 2 yr",
    "C_UK020_171": "1 yr FT; PT 2 yr",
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
    help = "Preview or import UK020 verified September 2027 batch 7."

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply", action="store_true",
            help="Apply the preflighted changes inside a database transaction.",
        )

    def handle(self, *args, **options):
        manifest = self._read_manifest()
        for key, path in (
            ("course_batch_sha256", COURSES),
            ("tuition_batch_sha256", FEES),
            ("verification_ledger_sha256", LEDGER),
        ):
            expected_hash = manifest.get(key)
            if not expected_hash or hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
                raise CommandError(f"Batch integrity check failed for {path.name}.")

        ids = manifest.get("included_course_ids", [])
        if set(ids) != APPROVED_IDS or len(ids) != len(APPROVED_IDS):
            raise CommandError("Batch 7 ID list differs from its fixed approved scope.")
        course_rows = self._unique_rows(COURSES, APPROVED_IDS, "course CSV")
        fee_rows = self._fees(APPROVED_IDS)
        ledger_rows = self._unique_rows(LEDGER, APPROVED_IDS, "verification ledger")
        source_rows = self._unique_rows(SOURCE_COURSES, APPROVED_IDS, "source course CSV")
        plan = self._build_plan(course_rows, fee_rows, ledger_rows, source_rows)
        self._show_plan(plan)

        if not options["apply"]:
            self.stdout.write(self.style.WARNING("Dry run only; no database changes made."))
            self.stdout.write("Re-run with --apply after reviewing this output.")
            return

        with transaction.atomic():
            for item in plan:
                course = item["course"]
                course.title = item["title"]
                course.duration = item["database_duration"]
                course.start_year = 2027
                course.start_month = "September"
                course.intake_months = "September"
                course.course_url = item["course_url"]
                course.save(update_fields=[
                    "title", "duration", "start_year", "start_month",
                    "intake_months", "course_url", "updated_at",
                ])
                for fee in item["fees"]:
                    if fee["record"] is None:
                        Tuition.objects.create(
                            course=course, residency=fee["residency"],
                            tuition_fee=fee["tuition_fee"],
                            scholarship=Decimal("0.00"),
                            tuition_deposit=None, currency="GBP",
                        )
                    else:
                        record = fee["record"]
                        record.tuition_fee = fee["tuition_fee"]
                        record.scholarship = Decimal("0.00")
                        record.tuition_deposit = None
                        record.currency = "GBP"
                        record.save(update_fields=[
                            "tuition_fee", "scholarship", "tuition_deposit", "currency",
                        ])
        self.stdout.write(self.style.SUCCESS(
            f"Imported {len(plan)} UK020 course records and "
            f"{sum(len(item['fees']) for item in plan)} Home/International tuition records."
        ))

    def _read_manifest(self):
        try:
            manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise CommandError(f"Missing batch manifest: {MANIFEST}") from exc
        if manifest.get("university_id") != "UK020":
            raise CommandError("Manifest university is not UK020.")
        if manifest.get("database_write_performed") is not False:
            raise CommandError("Manifest must identify a not-yet-applied import.")
        return manifest

    @staticmethod
    def _unique_rows(path, approved_ids, label):
        found = {}
        for row in read_csv(path):
            cid = row.get("course_id", "")
            if cid in approved_ids:
                if cid in found:
                    raise CommandError(f"Duplicate {label} ID: {cid}")
                found[cid] = row
        if set(found) != approved_ids:
            raise CommandError(f"{label} is missing IDs: {sorted(approved_ids - set(found))}")
        return found

    def _fees(self, approved_ids):
        found = {cid: {} for cid in approved_ids}
        rows = read_csv(FEES)
        if len(rows) != len(approved_ids) * 2:
            raise CommandError("Tuition CSV must contain exactly two rows per approved course.")
        for row in rows:
            cid = row.get("course_id", "")
            if cid not in approved_ids or row.get("academic_year") != "2027":
                raise CommandError(f"Unexpected tuition row: {cid}/{row.get('academic_year')}")
            residency = row.get("residency", "")
            if residency not in {"HOME", "INTL"} or residency in found[cid]:
                raise CommandError(f"Unexpected or duplicate tuition row: {cid}/{residency}")
            found[cid][residency] = row
        for cid, rows_for_course in found.items():
            if set(rows_for_course) != {"HOME", "INTL"}:
                raise CommandError(f"Expected HOME and INTL tuition for {cid}.")
        return found

    @staticmethod
    def _dates(text):
        return [date.fromisoformat(value) for value in re.findall(r"20\d{2}-\d{2}-\d{2}", text or "")]

    def _build_plan(self, courses, fees, ledger, source):
        plan = []
        for cid in sorted(APPROVED_IDS):
            row, evidence, source_row = courses[cid], ledger[cid], source[cid]
            if evidence.get("route_status") not in {"confirmed_match", "confirmed_match_source_award_corrected"}:
                raise CommandError(f"{cid} is not an approved confirmed route.")
            if evidence.get("review_status") not in {
                "reviewed_financial_match_deadline_screened_no_fixed_cutoff",
                "reviewed_financial_match_source_award_corrected",
            }:
                raise CommandError(f"{cid} failed its review status check.")
            if source_row.get("title") != evidence.get("stored_title"):
                raise CommandError(f"Source row changed since review: {cid}.")
            if (row.get("university_id") != "UK020" or row.get("start_year") != "2027"
                    or row.get("start_month") != "September"):
                raise CommandError(f"{cid} is not a September 2027 course row.")
            if row.get("title") != evidence.get("matched_official_title"):
                raise CommandError(f"Course title differs from reviewed official title: {cid}.")
            if row.get("course_url") != evidence.get("official_course_url"):
                raise CommandError(f"Official URL differs from reviewed ledger: {cid}.")
            if row.get("duration_years") != evidence.get("verified_duration"):
                raise CommandError(f"Duration differs from reviewed ledger: {cid}.")

            dates = self._dates(evidence.get("application_deadline", "")) + self._dates(evidence.get("registration_deadline", ""))
            if any(EXCLUSION_START <= day <= EXCLUSION_END for day in dates):
                raise CommandError(f"{cid} has an application/registration deadline in the excluded window.")
            if any(day < date.today() for day in dates):
                raise CommandError(f"{cid} has a past application/registration deadline.")
            if not evidence.get("application_deadline_type", "").startswith("No fixed course application deadline"):
                raise CommandError(f"{cid} lacks the reviewed rolling-deadline disposition.")
            if evidence.get("deposit_amount_gbp", "").strip():
                raise CommandError(f"{cid} has an unsupported fixed deposit amount.")

            for residency, field in (("HOME", "home_fee_2027_28_gbp"), ("INTL", "international_fee_2027_28_gbp")):
                fee = fees[cid][residency]
                if fee.get("university_id") != "UK020" or fee.get("currency") != "GBP":
                    raise CommandError(f"Unexpected university/currency for {cid}/{residency}.")
                amount = money(fee.get("tuition_fee"), f"{cid}/{residency}")
                if amount != money(evidence.get(field), f"ledger {cid}/{residency}"):
                    raise CommandError(f"Tuition differs from reviewed ledger: {cid}/{residency}.")
                if money(fee.get("scholarship_amount"), f"scholarship {cid}/{residency}") != Decimal("0.00"):
                    raise CommandError(f"No default scholarship deduction is allowed: {cid}/{residency}.")
                if money(fee.get("tuition_deposit"), f"deposit {cid}/{residency}", allow_blank=True) is not None:
                    raise CommandError(f"Do not store an unverified fixed deposit: {cid}/{residency}.")

            course = Course.objects.filter(pk=cid, university_id="UK020").first()
            if course is None:
                raise CommandError(f"Course {cid} is missing from the database.")
            if not course.is_active:
                raise CommandError(f"Course {cid} is inactive; separate review is required.")
            duration = DURATION_FOR_DATABASE[cid]
            if len(duration) > Course._meta.get_field("duration").max_length:
                raise CommandError(f"Database duration mapping is too long for {cid}.")

            fee_plan = []
            for residency in ("HOME", "INTL"):
                existing = list(Tuition.objects.filter(course=course, residency=residency).order_by("pk"))
                if len(existing) > 1:
                    raise CommandError(f"Duplicate database tuition rows for {cid}/{residency}.")
                fee_plan.append({
                    "residency": residency,
                    "tuition_fee": money(fees[cid][residency]["tuition_fee"], f"{cid}/{residency}"),
                    "record": existing[0] if existing else None,
                })
            plan.append({
                "course_id": cid, "course": course,
                "title": row["title"], "database_duration": duration,
                "course_url": row["course_url"], "fees": fee_plan,
            })
        return plan

    def _show_plan(self, plan):
        for item in plan:
            fees = ", ".join(f"{fee['residency']} £{fee['tuition_fee']:.2f}" for fee in item["fees"])
            self.stdout.write(
                f"{item['course_id']} | {item['title']} | "
                f"duration stored as {item['database_duration']} | {fees}"
            )
        self.stdout.write(f"Preflight passed: {len(plan)} courses; {sum(len(x['fees']) for x in plan)} tuition rows.")
