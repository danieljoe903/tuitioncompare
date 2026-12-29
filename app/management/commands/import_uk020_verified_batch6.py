"""Guarded import for the reviewed UK020 2027/28 matching batch.

Dry-run by default. Pass --apply only after reviewing the dry-run output.
This command intentionally updates only existing, active UK020 Course rows and
HOME/INTL Tuition rows named in the approved batch manifest. It does not import
the full dataset or alter deadlines, EU fee rows, or unrelated data. It sets
scholarship deductions to zero unless a fixed applicant award is confirmed and
clears unverified fixed deposit amounts.
"""
import csv
import hashlib
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from app.models import Course, Tuition

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "data" / "universities" / "uk" / "city_st_georges"
BATCH = BASE / "import_batch_20261214_batch6"
MANIFEST = BATCH / "uk020_verified_import_batch6_20261214.json"
LEDGER = BATCH / "uk020_course_verification_ledger_20261214.csv"
COURSES = BATCH / "uk020_courses_import.csv"
FEES = BATCH / "uk020_tuition_import.csv"
EXCLUSION_START = date(2026, 12, 14)
EXCLUSION_END = date(2027, 1, 10)
DURATION_FOR_DATABASE = {
    "C_UK020_01": "3 yr FT; placement 4 yr",
    "C_UK020_02": "3 yr FT; placement/study abroad 4 yr",
    "C_UK020_03": "3 yr FT; placement/study abroad 4 yr",
    "C_UK020_04": "3 yr FT",
    "C_UK020_05": "3 yr FT",
    "C_UK020_07": "3 yr FT",
    "C_UK020_08": "3 yr FT; placement 4 yr",
    "C_UK020_09": "3 yr FT; placement/study abroad 4 yr",
    "C_UK020_11": "3 yr FT; placement/study abroad 4 yr",
    "C_UK020_12": "3 yr FT",
    "C_UK020_17": "12 mo FT; placement 24 mo; PT 27 mo",
    "C_UK020_18": "12 mo FT; placement 24 mo",
    "C_UK020_20": "12 mo FT",
    "C_UK020_21": "12 mo FT; extended 24 mo; PT 24-28 mo",
    "C_UK020_24": "1 yr FT; PT 2 or 3 yr",
    "C_UK020_27": "3 yr; placement 4 yr",
    "C_UK020_29": "3 yr FT",
    "C_UK020_31": "3 yr FT; placement 4 yr",
    "C_UK020_32": "3 yr FT",
    "C_UK020_33": "3 yr FT; placement/study abroad 4 yr",
    "C_UK020_34": "3 yr FT; placement/study abroad 4 yr",
    "C_UK020_37": "12 mo FT",
    "C_UK020_38": "12 mo FT",
    "C_UK020_39": "12 mo FT",
    "C_UK020_41": "2 yr FT",
    "C_UK020_43": "12 mo FT; placement 24 mo",
    "C_UK020_44": "1 yr FT; PT 2 yr",
    "C_UK020_49": "4 yr FT",
    "C_UK020_50": "1 yr FT; PT 2 yr",
    "C_UK020_51": "12 mo FT; PT 24 mo",
    "C_UK020_143": "12 mo FT; placement 24 mo; PT 24 mo",
    "C_UK020_144": "12 mo FT; placement 24 mo",
    "C_UK020_145": "12 mo FT; placement 24 mo; PT 27 mo",
    "C_UK020_146": "12 mo FT; placement 24 mo; PT 24 mo",
    "C_UK020_147": "12 mo FT; placement 24 mo; PT 25 mo",
    "C_UK020_149": "1 yr FT; PT 2 yr",
    "C_UK020_150": "1 yr FT; PT 2 yr",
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
    help = "Preview or import UK020 verified import batch 6."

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
            ("verification_ledger_sha256", BATCH / "uk020_course_verification_ledger_20261214.csv"),
        ):
            expected_hash = manifest.get(key)
            if not expected_hash or hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
                raise CommandError(f"Batch integrity check failed for {path.name}.")
        approved_ids = manifest.get("included_course_ids", [])
        if not approved_ids or len(approved_ids) != manifest.get("included_course_count"):
            raise CommandError("The UK020 manifest has an invalid approved-ID list.")
        if len(set(approved_ids)) != len(approved_ids):
            raise CommandError("The UK020 manifest contains duplicate course IDs.")

        courses = self._course_rows(set(approved_ids))
        fees = self._fee_rows(set(approved_ids))
        ledger = self._ledger_rows(set(approved_ids))
        plan = self._build_plan(approved_ids, courses, fees, ledger)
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
                course.start_month = item["start_month"]
                course.intake_months = item["start_month"]
                course.course_url = item["course_url"]
                course.save(update_fields=[
                    "title", "duration", "start_year", "start_month",
                    "intake_months", "course_url", "updated_at",
                ])
                for fee in item["fees"]:
                    if fee["record"] is None:
                        Tuition.objects.create(
                            course=course,
                            residency=fee["residency"],
                            tuition_fee=fee["tuition_fee"],
                            scholarship=Decimal("0.00"),
                            tuition_deposit=fee["tuition_deposit"],
                            currency="GBP",
                        )
                    else:
                        record = fee["record"]
                        record.tuition_fee = fee["tuition_fee"]
                        # No scholarship is applied unless an automatic, fixed
                        # route award is confirmed; this batch has none.
                        record.scholarship = Decimal("0.00")
                        record.tuition_deposit = fee["tuition_deposit"]
                        record.currency = "GBP"
                        record.save(update_fields=[
                            "tuition_fee", "scholarship", "tuition_deposit", "currency",
                        ])
        self.stdout.write(self.style.SUCCESS(
            f"Imported {len(plan)} UK020 course records and "
            f"{sum(len(x['fees']) for x in plan)} Home/International tuition records."
        ))

    def _read_manifest(self):
        try:
            manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise CommandError(f"Missing approved batch manifest: {MANIFEST}") from exc
        if manifest.get("university_id") != "UK020":
            raise CommandError("Manifest university is not UK020.")
        if manifest.get("database_write_performed") is not False:
            raise CommandError("Manifest does not identify a pending database import.")
        return manifest

    def _course_rows(self, approved_ids):
        found = {}
        for row in read_csv(COURSES):
            cid = row.get("course_id", "")
            if cid in approved_ids:
                if cid in found:
                    raise CommandError(f"Duplicate source course ID: {cid}")
                found[cid] = row
        if set(found) != approved_ids:
            raise CommandError(f"Course CSV is missing IDs: {sorted(approved_ids - set(found))}")
        return found

    def _fee_rows(self, approved_ids):
        found = {cid: {} for cid in approved_ids}
        for row in read_csv(FEES):
            cid = row.get("course_id", "")
            if cid in approved_ids and row.get("academic_year") == "2027":
                residency = row.get("residency", "")
                if residency not in {"HOME", "INTL"} or residency in found[cid]:
                    raise CommandError(f"Unexpected or duplicate 2027 fee row: {cid}/{residency}")
                found[cid][residency] = row
        for cid, rows in found.items():
            if set(rows) != {"HOME", "INTL"}:
                raise CommandError(f"Expected HOME and INTL 2027 fees for {cid}")
        return found

    def _ledger_rows(self, approved_ids):
        found = {}
        for row in read_csv(LEDGER):
            cid = row.get("course_id", "")
            if cid in approved_ids:
                if cid in found:
                    raise CommandError(f"Duplicate verification ledger ID: {cid}")
                found[cid] = row
        if set(found) != approved_ids:
            raise CommandError("Verification ledger does not cover the full approved batch.")
        return found

    @staticmethod
    def _identical_duplicate_source_rows(course_id):
        """Allow the reviewed duplicate-ID case only when both source rows match."""
        source_courses = ROOT / "data" / "courses.csv"
        rows = [row for row in read_csv(source_courses) if row.get("course_id") == course_id]
        return len(rows) == 2 and rows[0] == rows[1]

    def _build_plan(self, approved_ids, courses, fees, ledger):
        plan = []
        rejected = []
        for cid in approved_ids:
            row = courses[cid]
            evidence = ledger[cid]
            route_status = evidence.get("route_status", "")
            confirmed_route = route_status in {"confirmed_match", "exact_current_route_match"}
            reviewed_identical_duplicate = (
                route_status == "confirmed_match_duplicate_identical_source_rows"
                and self._identical_duplicate_source_rows(cid)
            )
            if not (confirmed_route or reviewed_identical_duplicate):
                rejected.append(cid)
                continue
            if (row.get("start_year") != "2027"
                    or row.get("start_month", "") not in evidence.get("verified_intake", "")):
                rejected.append(cid)
                continue
            if (row.get("university_id") != "UK020" or row.get("start_year") != "2027"
                    or row.get("start_month", "").lower() not in {"august", "september", "october"}):
                raise CommandError(f"Current course row no longer matches the reviewed intake: {cid}")
            expected = {
                "title": evidence.get("matched_official_title", ""),
                "duration": evidence.get("verified_duration", ""),
                "course_url": evidence.get("official_course_url", ""),
            }
            if (row.get("title") != expected["title"] or row.get("duration_years") != expected["duration"]
                    or row.get("course_url") != expected["course_url"]):
                raise CommandError(f"Course CSV differs from reviewed evidence: {cid}")

            for field, residency in (("home_fee_2027_28_gbp", "HOME"),
                                     ("international_fee_2027_28_gbp", "INTL")):
                actual = money(fees[cid][residency]["tuition_fee"], f"{cid}/{residency}")
                expected_fee = money(evidence.get(field), f"ledger {cid}/{residency}")
                if actual != expected_fee:
                    raise CommandError(f"Fee CSV differs from reviewed evidence: {cid}/{residency}")
                if money(fees[cid][residency].get("scholarship_amount"),
                         f"scholarship {cid}/{residency}") != Decimal("0.00"):
                    raise CommandError(f"Batch contains an unapproved default scholarship: {cid}/{residency}")
                expected_deposit = money(evidence.get("deposit_amount_gbp"),
                                         f"ledger deposit {cid}", allow_blank=True)
                actual_deposit = money(fees[cid][residency].get("tuition_deposit"),
                                       f"deposit {cid}/{residency}", allow_blank=True)
                if actual_deposit != expected_deposit:
                    raise CommandError(f"Deposit CSV differs from reviewed evidence: {cid}/{residency}")

            app_dates = self._dates(evidence.get("application_deadline", ""))
            reg_dates = self._dates(evidence.get("registration_deadline", ""))
            all_dates = app_dates + reg_dates
            if any(EXCLUSION_START <= d <= EXCLUSION_END for d in all_dates):
                raise CommandError(f"{cid} has a deadline inside the excluded window.")
            if any(d < date.today() for d in all_dates):
                raise CommandError(f"{cid} has a deadline that has already passed.")
            review_status = evidence.get("review_status", "")
            if "approval" in review_status or "application_opening" in review_status:
                raise CommandError(f"{cid} is not ready: {review_status}")

            db_course = Course.objects.filter(pk=cid, university_id="UK020").first()
            if db_course is None:
                raise CommandError(f"Course {cid} is missing from the database; reconcile before importing.")
            if not db_course.is_active:
                raise CommandError(f"Course {cid} is inactive; separate review is required.")
            database_duration = DURATION_FOR_DATABASE.get(cid)
            duration_limit = Course._meta.get_field("duration").max_length
            if not database_duration or len(database_duration) > duration_limit:
                raise CommandError(f"No safe database duration mapping fits {cid} ({duration_limit} chars).")
            fee_plan = []
            for residency in ("HOME", "INTL"):
                existing = list(Tuition.objects.filter(course=db_course, residency=residency).order_by("pk"))
                if len(existing) > 1:
                    raise CommandError(f"Duplicate database tuition rows for {cid}/{residency}.")
                amount = money(fees[cid][residency]["tuition_fee"], f"{cid}/{residency}")
                deposit = money(fees[cid][residency].get("tuition_deposit"), f"deposit {cid}/{residency}", allow_blank=True)
                fee_plan.append({"residency": residency, "tuition_fee": amount,
                                 "tuition_deposit": deposit,
                                 "record": existing[0] if existing else None})
            plan.append({"course_id": cid, "course": db_course, "title": expected["title"],
                         "duration": expected["duration"], "database_duration": database_duration,
                         "course_url": expected["course_url"],
                "start_month": row.get("start_month", ""),
                         "fees": fee_plan})
        if rejected:
            raise CommandError(f"Approved batch contains records that failed review checks: {sorted(rejected)}")
        if len(plan) != len(approved_ids):
            raise CommandError("Not every approved course passed preflight.")
        return plan

    @staticmethod
    def _dates(text):
        import re
        return [date.fromisoformat(value) for value in re.findall(r"20\d{2}-\d{2}-\d{2}", text or "")]

    def _show_plan(self, plan):
        for item in plan:
            fees = ", ".join(
                f"{fee['residency']} £{fee['tuition_fee']:.2f}"
                for fee in item["fees"]
            )
            self.stdout.write(
                f"{item['course_id']} | {item['title']} | "
                f"duration stored as {item['database_duration']} | {fees}"
            )
        self.stdout.write(f"Preflight passed: {len(plan)} courses; {sum(len(x['fees']) for x in plan)} tuition rows.")
