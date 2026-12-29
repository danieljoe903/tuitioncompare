"""Guarded import for eight verified UK020 September 2027 routes.

Dry-run by default. --apply is required for database changes. Fixed scope only:
C_UK020_84-88, 90, 92 and 99 plus their HOME/INTL tuition rows.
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
BATCH = ROOT / "data" / "universities" / "uk" / "city_st_georges" / "import_batch_20261215_batch9"
MANIFEST = BATCH / "uk020_verified_import_batch9_20261215.json"
COURSES = BATCH / "uk020_courses_import.csv"
FEES = BATCH / "uk020_tuition_import.csv"
LEDGER = BATCH / "uk020_course_verification_ledger_20261214.csv"
SOURCE_COURSES = ROOT / "data" / "courses.csv"
SOURCE_FEES = ROOT / "data" / "tuition_fees.csv"
AS_OF = date(2026, 12, 15)
EXCLUSION_START = date(2026, 12, 15)
EXCLUSION_END = date(2027, 1, 10)
APPROVED_IDS = {f"C_UK020_{n}" for n in (84, 85, 86, 87, 88, 90, 92, 99)}
EXPECTED_FEES = {
    "C_UK020_84": {"HOME": Decimal("10050.00"), "INTL": Decimal("23360.00")},
    "C_UK020_85": {"HOME": Decimal("10050.00"), "INTL": Decimal("23360.00")},
    "C_UK020_86": {"HOME": Decimal("10050.00"), "INTL": Decimal("23360.00")},
    "C_UK020_87": {"HOME": Decimal("10050.00"), "INTL": Decimal("23360.00")},
    "C_UK020_88": {"HOME": Decimal("10050.00"), "INTL": Decimal("23150.00")},
    "C_UK020_90": {"HOME": Decimal("10050.00"), "INTL": Decimal("23150.00")},
    "C_UK020_92": {"HOME": Decimal("10050.00"), "INTL": Decimal("21330.00")},
    "C_UK020_99": {"HOME": Decimal("10050.00"), "INTL": Decimal("20380.00")},
}
DURATION_FOR_DATABASE = {
    "C_UK020_84": "3 yr FT",
    "C_UK020_85": "4 yr FT",
    "C_UK020_86": "4 yr FT",
    "C_UK020_87": "4 yr FT",
    "C_UK020_88": "4 yr FT",
    "C_UK020_90": "4 yr FT",
    "C_UK020_92": "3 yr FT",
    "C_UK020_99": "3 yr FT",
}
EXPECTED_REVIEW_STATUS = "financial_match_verified_pending_import_review"
EXPECTED_DEADLINE = date(2027, 1, 13)


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def money(value, label, allow_blank=False):
    if value is None or not str(value).strip():
        if allow_blank:
            return None
        raise CommandError(f"Missing amount for {label}")
    try:
        return Decimal(str(value).replace("£", "").replace(",", "").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError) as exc:
        raise CommandError(f"Invalid amount for {label}: {value!r}") from exc


def date_values(value):
    result = []
    for raw in re.findall(r"20\d{2}-\d{2}-\d{2}", value or ""):
        try:
            result.append(date.fromisoformat(raw))
        except ValueError as exc:
            raise CommandError(f"Invalid date in reviewed deadline field: {raw}") from exc
    return result


class Command(BaseCommand):
    help = "Preview or import UK020 guarded batch 9 (eight September 2027 routes)."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Apply after reviewing the preflight.")

    def handle(self, *args, **options):
        manifest = self._manifest()
        for key, path in (("course_batch_sha256", COURSES),
                          ("tuition_batch_sha256", FEES),
                          ("verification_ledger_sha256", LEDGER),
                          ("importer_sha256", Path(__file__))):
            if not manifest.get(key) or hashlib.sha256(path.read_bytes()).hexdigest() != manifest[key]:
                raise CommandError(f"Batch integrity check failed for {path.name}.")
        ids = manifest.get("included_course_ids", [])
        if set(ids) != APPROVED_IDS or len(ids) != len(APPROVED_IDS):
            raise CommandError("Batch 9 ID list differs from its fixed approved scope.")
        course_rows = self._unique_rows(COURSES, APPROVED_IDS, "course CSV")
        source_rows = self._unique_rows(SOURCE_COURSES, APPROVED_IDS, "source course CSV")
        ledger_rows = self._unique_rows(LEDGER, APPROVED_IDS, "verification ledger")
        seed_fee_rows = self._seed_fee_rows(ledger_rows)
        fee_rows = self._fee_rows()
        plan = self._build_plan(course_rows, source_rows, ledger_rows, seed_fee_rows, fee_rows)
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
                        Tuition.objects.create(
                            course=course, residency=fee["residency"],
                            tuition_fee=fee["tuition_fee"], scholarship=Decimal("0.00"),
                            scholarship_source=None, tuition_deposit=None, currency="GBP",
                        )
                    else:
                        record.tuition_fee = fee["tuition_fee"]
                        record.scholarship = Decimal("0.00")
                        record.scholarship_source = None
                        record.tuition_deposit = None
                        record.currency = "GBP"
                        record.save(update_fields=["tuition_fee", "scholarship", "scholarship_source",
                                                   "tuition_deposit", "currency"])
        self.stdout.write(self.style.SUCCESS(
            f"Imported {len(plan)} UK020 course records and "
            f"{sum(len(x['fees']) for x in plan)} Home/International tuition records."
        ))

    def _manifest(self):
        try:
            value = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise CommandError(f"Missing batch manifest: {MANIFEST}") from exc
        if value.get("university_id") != "UK020" or value.get("batch") != "9":
            raise CommandError("Manifest does not identify UK020 batch 9.")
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

    def _seed_fee_rows(self, ledger):
        found = {cid: {} for cid in APPROVED_IDS}
        for row in read_csv(SOURCE_FEES):
            cid, residency = row.get("course_id", ""), row.get("residency", "")
            if cid not in APPROVED_IDS or residency not in {"HOME", "INTL"}:
                continue
            if residency in found[cid]:
                raise CommandError(f"Duplicate seeded tuition row: {cid}/{residency}")
            found[cid][residency] = row
        # Validate the relevant source data semantically, so CRLF/LF differences
        # in a Windows checkout do not invalidate an otherwise unchanged CSV.
        # The reviewed source snapshot has old INTL seed rows and no HOME rows;
        # any different shape requires a new review rather than a broad hash fail.
        for cid, residencies in found.items():
            if "HOME" in residencies:
                raise CommandError(f"Unexpected seeded HOME tuition row for {cid}; manual review required.")
            seed = residencies.get("INTL")
            evidence = ledger[cid]
            if seed is None:
                raise CommandError(f"Seed tuition CSV is missing the reviewed INTL baseline for {cid}.")
            if (seed.get("academic_year") != evidence.get("seed_intl_academic_year")
                    or seed.get("currency") != "GBP"
                    or money(seed.get("tuition_fee"), f"seed tuition {cid}/INTL")
                    != money(evidence.get("seed_intl_fee_gbp"), f"ledger seed tuition {cid}")
                    or money(seed.get("scholarship_amount"), f"seed scholarship {cid}/INTL")
                    != money(evidence.get("seed_scholarship_gbp"), f"ledger seed scholarship {cid}")
                    or money(seed.get("tuition_deposit"), f"seed deposit {cid}/INTL", allow_blank=True)
                    != money(evidence.get("seed_deposit_gbp"), f"ledger seed deposit {cid}", allow_blank=True)):
                raise CommandError(f"Seed INTL tuition values changed since review: {cid}.")
        return found

    def _fee_rows(self):
        found = {cid: {} for cid in APPROVED_IDS}
        rows = read_csv(FEES)
        if len(rows) != len(APPROVED_IDS) * 2:
            raise CommandError("Tuition CSV must contain exactly two rows per approved course.")
        for row in rows:
            cid, residency = row.get("course_id", ""), row.get("residency", "")
            if cid not in APPROVED_IDS or row.get("academic_year") != "2027":
                raise CommandError(f"Unexpected tuition row: {cid}/{row.get('academic_year')}")
            if residency not in {"HOME", "INTL"} or residency in found[cid]:
                raise CommandError(f"Unexpected or duplicate tuition row: {cid}/{residency}")
            found[cid][residency] = row
        for cid, values in found.items():
            if set(values) != {"HOME", "INTL"}:
                raise CommandError(f"Expected exactly HOME and INTL tuition for {cid}.")
        return found

    def _build_plan(self, courses, source, ledger, seed_fees, fees):
        plan = []
        for cid in sorted(APPROVED_IDS):
            row, original, evidence = courses[cid], source[cid], ledger[cid]
            if evidence.get("route_status") != "confirmed_match":
                raise CommandError(f"{cid} is not an explicitly confirmed route match.")
            if evidence.get("review_status") != EXPECTED_REVIEW_STATUS:
                raise CommandError(f"{cid} failed the expected financial review status check.")
            if evidence.get("database_import_authorized") != "false":
                raise CommandError(f"Unexpected import authorization state for {cid}.")
            if original.get("title") != evidence.get("stored_title"):
                raise CommandError(f"Source title changed since review: {cid}.")
            if (row.get("university_id") != "UK020" or row.get("start_year") != "2027"
                    or row.get("start_month") != "September"):
                raise CommandError(f"{cid} is not a September 2027 UK020 course row.")
            if (row.get("title") != evidence.get("matched_official_title")
                    or row.get("course_url") != evidence.get("official_course_url")
                    or row.get("duration_years") != evidence.get("verified_duration")):
                raise CommandError(f"Official title, URL or duration differs from reviewed evidence: {cid}.")
            if (evidence.get("verified_fee_academic_year") != "2027/28"
                    or evidence.get("home_fee_2027_28_gbp") != "10050.00"
                    or evidence.get("scholarship_amount_gbp") != "0.00"
                    or evidence.get("deposit_amount_gbp", "").strip()):
                raise CommandError(f"Unverified fee, award or deposit state for {cid}.")
            if date.fromisoformat(evidence.get("application_deadline", "")) != EXPECTED_DEADLINE:
                raise CommandError(f"Unexpected application deadline for {cid}.")
            if "equal-consideration" not in evidence.get("application_deadline_type", "").lower():
                raise CommandError(f"The deadline type is not the reviewed UCAS equal-consideration date for {cid}.")
            if evidence.get("registration_deadline", "").lower().find("not published") < 0:
                raise CommandError(f"Registration deadline status changed for {cid}.")
            dated = date_values(evidence.get("application_deadline", "")) + date_values(evidence.get("registration_deadline", ""))
            if any(EXCLUSION_START <= day <= EXCLUSION_END for day in dated):
                raise CommandError(f"{cid} has an application/registration deadline in the excluded window.")
            if any(day < AS_OF for day in dated):
                raise CommandError(f"{cid} has a past application/registration deadline.")

            # Check every batch fee against both the reviewed ledger and exact official amount.
            fee_plan = []
            for residency in ("HOME", "INTL"):
                fee_row = fees[cid][residency]
                if fee_row.get("university_id") != "UK020" or fee_row.get("currency") != "GBP":
                    raise CommandError(f"Unexpected university/currency for {cid}/{residency}.")
                amount = money(fee_row.get("tuition_fee"), f"{cid}/{residency}")
                if amount != EXPECTED_FEES[cid][residency]:
                    raise CommandError(f"Tuition differs from approved amount: {cid}/{residency}.")
                if money(fee_row.get("scholarship_amount"), f"scholarship {cid}/{residency}") != Decimal("0.00"):
                    raise CommandError(f"Unconfirmed scholarship deduction is not allowed: {cid}/{residency}.")
                if money(fee_row.get("tuition_deposit"), f"deposit {cid}/{residency}", allow_blank=True) is not None:
                    raise CommandError(f"Do not store an unverified deposit for {cid}/{residency}.")
                ledger_field = "home_fee_2027_28_gbp" if residency == "HOME" else "international_fee_2027_28_gbp"
                if money(evidence.get(ledger_field), f"ledger {cid}/{residency}") != amount:
                    raise CommandError(f"Tuition differs from reviewed ledger: {cid}/{residency}.")
                fee_plan.append({"residency": residency, "tuition_fee": amount, "record": None})

            course = Course.objects.filter(pk=cid, university_id="UK020").first()
            if course is None:
                raise CommandError(f"Course {cid} is missing from the database.")
            if not course.is_active:
                raise CommandError(f"Course {cid} is inactive; separate review is required.")
            expected_duration = DURATION_FOR_DATABASE[cid]
            if len(expected_duration) > Course._meta.get_field("duration").max_length:
                raise CommandError(f"Database duration is too long for {cid}.")
            if course.title not in {original.get("title"), row["title"]}:
                raise CommandError(f"Current database title changed outside the reviewed before/after values: {cid}.")
            if course.duration not in {original.get("duration_years"), expected_duration}:
                raise CommandError(f"Current database duration changed outside the reviewed before/after values: {cid}.")
            if course.start_year not in {2026, 2027} or course.start_month != "September":
                raise CommandError(f"Current database intake differs from reviewed before/after values: {cid}.")
            for fee in fee_plan:
                existing = list(Tuition.objects.filter(course=course, residency=fee["residency"]).order_by("pk"))
                if len(existing) > 1:
                    raise CommandError(f"Duplicate database tuition rows for {cid}/{fee['residency']}.")
                fee["record"] = existing[0] if existing else None
                if fee["record"] is not None:
                    current = fee["record"]
                    if current.scholarship_source_id is not None:
                        raise CommandError(f"{cid}/{fee['residency']} has a linked scholarship rule; manual review required.")
                    # Existing rows may be unchanged seed values or already at the approved 2027/28 value.
                    seed = seed_fees[cid].get(fee["residency"])
                    if seed:
                        allowed_fees = {money(seed.get("tuition_fee"), f"seed tuition {cid}/{fee['residency']}"), fee["tuition_fee"]}
                        allowed_scholarships = {money(seed.get("scholarship_amount"), f"seed scholarship {cid}/{fee['residency']}"), Decimal("0.00")}
                        allowed_deposits = {money(seed.get("tuition_deposit"), f"seed deposit {cid}/{fee['residency']}", allow_blank=True), None}
                    else:
                        allowed_fees, allowed_scholarships, allowed_deposits = {fee["tuition_fee"]}, {Decimal("0.00")}, {None}
                    if money(current.tuition_fee, f"stored tuition {cid}/{fee['residency']}") not in allowed_fees:
                        raise CommandError(f"Stored fee differs from seed and reviewed fee for {cid}/{fee['residency']}.")
                    if money(current.scholarship, f"stored scholarship {cid}/{fee['residency']}") not in allowed_scholarships:
                        raise CommandError(f"Stored scholarship differs from seed and reviewed baseline for {cid}/{fee['residency']}.")
                    current_deposit = None if current.tuition_deposit is None else money(current.tuition_deposit, f"stored deposit {cid}/{fee['residency']}")
                    if current_deposit not in allowed_deposits:
                        raise CommandError(f"Stored deposit differs from seed and reviewed unknown value for {cid}/{fee['residency']}.")
                    if current.currency not in {"GBP", seed.get("currency") if seed else "GBP"}:
                        raise CommandError(f"Stored currency is unexpected for {cid}/{fee['residency']}.")
            plan.append({"course_id": cid, "course": course, "title": row["title"],
                         "duration": expected_duration, "course_url": row["course_url"], "fees": fee_plan})
        return plan

    def _show_plan(self, plan):
        for item in plan:
            fees = ", ".join(f"{f['residency']} £{f['tuition_fee']:.2f}" for f in item["fees"])
            self.stdout.write(
                f"{item['course_id']} | {item['title']} | duration stored as {item['duration']} | "
                f"{fees} | deposit unconfirmed (NULL) | scholarship deduction £0.00"
            )
        self.stdout.write(f"Preflight passed: {len(plan)} courses; {sum(len(x['fees']) for x in plan)} tuition rows.")
