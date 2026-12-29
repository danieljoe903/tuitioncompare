"""Guarded import for City St George's UK020 September 2027 batch 12."""

import csv
import hashlib
import json
from decimal import Decimal, InvalidOperation
from datetime import date
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit


ROOT = Path(__file__).resolve().parents[5]
BATCH = ROOT / "data/universities/uk/city_st_georges/import_batch_20261215_batch12"
MANIFEST = BATCH / "uk020_verified_import_batch12_20261215.json"
COURSES = BATCH / "uk020_courses_import.csv"
FEES = BATCH / "uk020_tuition_import.csv"
LEDGER = BATCH / "uk020_course_verification_ledger_batch12.csv"
SOURCE_COURSES = ROOT / "data/courses.csv"
SOURCE_FEES = ROOT / "data/tuition_fees.csv"

IDS = {"C_UK020_134", "C_UK020_136", "C_UK020_139", "C_UK020_142"}
TITLES = {
    "C_UK020_134": "Adult Nursing MSc (Pre-registration)",
    "C_UK020_136": "Clinical Neuroscience Practice MSc",
    "C_UK020_139": "Advanced Clinical Practice (Tooting) MSc",
    "C_UK020_142": "Clinical, Social and Cognitive Neuroscience MSc",
}
EXPECTED_FEES = {
    "C_UK020_134": {"HOME": Decimal("10050.00")},
    "C_UK020_136": {"HOME": Decimal("13000.00"), "INTL": Decimal("20000.00")},
    "C_UK020_139": {"HOME": Decimal("4426.00")},
    "C_UK020_142": {"HOME": Decimal("13000.00"), "INTL": Decimal("20000.00")},
}
URLS = {
    "C_UK020_134": "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/adult-nursing-pre-registration/2027",
    "C_UK020_136": "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/clinical-neuroscience-practice",
    "C_UK020_139": "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/advanced-clinical-practice-tooting",
    "C_UK020_142": "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/clinical-social-and-cognitive-neuroscience/2027",
}
EXPECTED_STATUS = "financial_match_verified_pending_import_review"
EXPECTED_APPLICATION_DEADLINES = {
    "C_UK020_134": "2027-01-13 18:00 UK",
    "C_UK020_136": "",
    "C_UK020_139": "",
    "C_UK020_142": "",
}
EXCLUSION_START = date(2026, 12, 15)
EXCLUSION_END = date(2027, 1, 10)
DELETED_RESIDENCIES = {"C_UK020_134": {"EU", "INTL"}, "C_UK020_136": {"EU"},
                       "C_UK020_139": {"EU", "INTL"}, "C_UK020_142": {"EU"}}


def read_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def decimal(value, label, blank=False):
    if value is None or not str(value).strip():
        if blank:
            return None
        raise CommandError(f"Missing amount: {label}")
    try:
        return Decimal(str(value).replace(",", "").replace("£", "").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError) as exc:
        raise CommandError(f"Invalid amount for {label}: {value!r}") from exc


def currency_snapshot(tuition):
    return {
        "tuition_fee": str(tuition.tuition_fee),
        "scholarship": str(tuition.scholarship),
        "tuition_deposit": None if tuition.tuition_deposit is None else str(tuition.tuition_deposit),
        "currency": tuition.currency,
    }


class Command(BaseCommand):
    help = "Preview or apply the guarded UK020 batch 12 September 2027 reconciliation."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Apply only after reviewing the full preflight output.")

    def handle(self, *args, **options):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        if (manifest.get("university_id") != "UK020" or manifest.get("batch") != "12"
                or manifest.get("database_write_performed") is not False):
            raise CommandError("Batch manifest identity/state failed.")
        for key, path in (("courses_sha256", COURSES), ("tuition_sha256", FEES),
                          ("ledger_sha256", LEDGER), ("importer_sha256", Path(__file__))):
            if hashlib.sha256(path.read_bytes()).hexdigest() != manifest.get(key):
                raise CommandError(f"Batch integrity check failed for {path.name}.")
        if set(manifest.get("included_course_ids", [])) != IDS or manifest.get("included_course_count") != 4:
            raise CommandError("Batch ID scope differs from the fixed reviewed records.")

        course_rows = self.unique(COURSES, IDS)
        ledger_rows = self.unique(LEDGER, IDS)
        source_rows = self.unique(SOURCE_COURSES, IDS)
        fee_rows = self.fee_rows()
        source_fees = self.source_fee_rows()
        plan = []

        for cid in sorted(IDS):
            course_data, evidence, seed = course_rows[cid], ledger_rows[cid], source_rows[cid]
            if evidence.get("database_import_authorized") != "false" or evidence.get("review_status") != EXPECTED_STATUS:
                raise CommandError(f"{cid} is not in the reviewed pending-import state.")
            if evidence.get("route_status") not in {"confirmed_match", "confirmed_match_home_fee_only"}:
                raise CommandError(f"{cid} route is not confirmed for this batch.")
            if evidence.get("matched_official_title") not in {TITLES[cid], "Adult Nursing MSc (pre-registration)",
                                                                "Clinical Neuroscience Practice MSc/PGCert",
                                                                "Advanced Clinical Practice (Tooting) MSc/PGDip"}:
                raise CommandError(f"Unexpected reviewed title for {cid}.")
            if course_data.get("course_id") != cid or course_data.get("university_id") != "UK020":
                raise CommandError(f"Course CSV identity mismatch for {cid}.")
            if course_data.get("title") != TITLES[cid] or course_data.get("course_url") != URLS[cid]:
                raise CommandError(f"Course title/URL mismatch for {cid}.")
            if course_data.get("start_year") != "2027" or course_data.get("start_month") != "September":
                raise CommandError(f"Intake mismatch for {cid}.")
            if evidence.get("verified_intake") != "September 2027" or evidence.get("verified_fee_academic_year") != "2027/28":
                raise CommandError(f"Reviewed intake/fee year changed for {cid}.")
            if evidence.get("application_deadline", "") != EXPECTED_APPLICATION_DEADLINES[cid]:
                raise CommandError(f"Application deadline changed for {cid}; recheck the 10 January exclusion screen.")
            if evidence.get("application_deadline", "").strip():
                deadline_day = date.fromisoformat(evidence["application_deadline"].split()[0])
                if EXCLUSION_START <= deadline_day <= EXCLUSION_END:
                    raise CommandError(f"{cid} has an application deadline in the excluded date window.")
            if not course_data.get("duration_years", "").strip():
                raise CommandError(f"Missing reviewed duration for {cid}.")
            if evidence.get("scholarship_amount_gbp") != "0" or evidence.get("deposit_amount_gbp", "").strip():
                raise CommandError(f"Unexpected confirmed award/deposit for {cid}; review the batch again.")

            old_url = seed.get("course_url", "")
            if old_url.startswith("www."):
                old_url = "https://" + old_url
            current = Course.objects.filter(pk=cid, university_id="UK020").first()
            if current is None or not current.is_active:
                raise CommandError(f"Missing or inactive course: {cid}.")
            if current.title not in {seed.get("title"), TITLES[cid]}:
                raise CommandError(f"Current database title is outside reviewed before/after values: {cid}.")
            if current.start_year not in {int(seed.get("start_year") or 0), 2027} or current.start_month not in {seed.get("start_month"), "September"}:
                raise CommandError(f"Current database intake is outside reviewed before/after values: {cid}.")
            if current.duration not in {seed.get("duration_years"), course_data.get("duration_years")}:
                raise CommandError(f"Current database duration is outside reviewed before/after values: {cid}.")
            if current.course_url not in {seed.get("course_url", ""), old_url, URLS[cid]}:
                raise CommandError(f"Current database URL is outside reviewed before/after values: {cid}.")

            db_fees = list(Tuition.objects.filter(course=current).order_by("residency", "pk"))
            by_residency = {}
            for tuition in db_fees:
                if tuition.residency in by_residency:
                    raise CommandError(f"Duplicate database tuition row for {cid}/{tuition.residency}.")
                if tuition.residency not in {"HOME", "EU", "INTL"}:
                    raise CommandError(f"Unexpected residency scope for {cid}/{tuition.residency}.")
                if tuition.scholarship_source_id is not None:
                    raise CommandError(f"Linked scholarship on {cid}/{tuition.residency}; manual review required.")
                by_residency[tuition.residency] = tuition

            deletions = []
            for residency in DELETED_RESIDENCIES[cid]:
                row = by_residency.get(residency)
                if row is None:
                    continue
                seed_fee = source_fees[cid].get(residency)
                if seed_fee is None:
                    raise CommandError(f"No exact seed baseline exists to safely clear {cid}/{residency}.")
                if (decimal(row.tuition_fee, "current legacy fee") != decimal(seed_fee.get("tuition_fee"), "seed fee")
                        or decimal(row.scholarship, "current legacy scholarship") != decimal(seed_fee.get("scholarship_amount"), "seed scholarship")
                        or decimal(row.tuition_deposit, "current legacy deposit", True) != decimal(seed_fee.get("tuition_deposit"), "seed deposit", True)
                        or row.currency != seed_fee.get("currency")):
                    raise CommandError(f"Legacy {cid}/{residency} differs from the reviewed seed; refusing to remove it.")
                if TuitionSource.objects.filter(tuition=row).exists():
                    raise CommandError(f"{cid}/{residency} has fee provenance; manual review required before clearing it.")
                deletions.append(row)

            updates = []
            for residency, expected in EXPECTED_FEES[cid].items():
                row_data = fee_rows[cid][residency]
                if (decimal(row_data.get("tuition_fee"), f"{cid}/{residency}") != expected
                        or decimal(row_data.get("scholarship_amount"), f"{cid}/{residency} award") != Decimal("0.00")
                        or row_data.get("tuition_deposit", "").strip()
                        or row_data.get("academic_year") != "2027" or row_data.get("currency") != "GBP"):
                    raise CommandError(f"Fee row mismatch for {cid}/{residency}.")
                row = by_residency.get(residency)
                seed_fee = source_fees[cid].get(residency)
                if row is not None:
                    allowed_amounts = {expected}
                    allowed_awards = {Decimal("0.00")}
                    allowed_deposits = {None}
                    if seed_fee:
                        allowed_amounts.add(decimal(seed_fee.get("tuition_fee"), "seed tuition"))
                        allowed_awards.add(decimal(seed_fee.get("scholarship_amount"), "seed award"))
                        allowed_deposits.add(decimal(seed_fee.get("tuition_deposit"), "seed deposit", True))
                    if (decimal(row.tuition_fee, "current tuition") not in allowed_amounts
                            or decimal(row.scholarship, "current scholarship") not in allowed_awards
                            or decimal(row.tuition_deposit, "current deposit", True) not in allowed_deposits
                            or row.currency != "GBP"):
                        raise CommandError(f"Current fee outside reviewed before/after values for {cid}/{residency}.")
                updates.append({"residency": residency, "amount": expected, "record": row})

            unexpected = set(by_residency) - set(EXPECTED_FEES[cid]) - DELETED_RESIDENCIES[cid]
            if unexpected:
                raise CommandError(f"Unreviewed residency rows for {cid}: {sorted(unexpected)}")
            plan.append({"cid": cid, "course": current, "course_data": course_data,
                         "fees": updates, "deletions": deletions})

        for item in plan:
            fee_text = ", ".join(f"{r['residency']} £{r['amount']:.2f}" for r in item["fees"])
            delete_text = ", ".join(row.residency for row in item["deletions"]) or "none"
            self.stdout.write(f"{item['cid']} | {TITLES[item['cid']]} | September 2027 | {fee_text} | deposits NULL | scholarship £0.00 | clear legacy rows: {delete_text}")
        planned_fee_count = sum(len(item["fees"]) for item in plan)
        planned_delete_count = sum(len(item["deletions"]) for item in plan)
        self.stdout.write(f"Preflight passed: {len(plan)} courses; {planned_fee_count} verified tuition rows; {planned_delete_count} exact-seed legacy EU/unpriced-International rows scheduled for removal.")
        if not options["apply"]:
            self.stdout.write(self.style.WARNING("Dry run only; no database changes made."))
            self.stdout.write("Re-run with --apply only after reviewing the row removals and fee values.")
            return

        with transaction.atomic():
            for item in plan:
                course = item["course"]
                data = item["course_data"]
                course.title = TITLES[item["cid"]]
                course.duration = data["duration_years"]
                course.start_year = 2027
                course.start_month = "September"
                course.intake_months = "September"
                course.course_url = URLS[item["cid"]]
                course.save(update_fields=["title", "duration", "start_year", "start_month", "intake_months", "course_url", "updated_at"])
                for row in item["deletions"]:
                    before = currency_snapshot(row)
                    TuitionUpdateAudit.objects.create(tuition=row, course_identifier=item["cid"], residency=row.residency,
                                                      before=before, after={"status": "removed_unverified_seed_fee"})
                    row.delete()
                for fee in item["fees"]:
                    tuition = fee["record"] or Tuition(course=course, residency=fee["residency"])
                    before = currency_snapshot(tuition) if tuition.pk else {}
                    tuition.tuition_fee = fee["amount"]
                    tuition.scholarship = Decimal("0.00")
                    tuition.scholarship_source = None
                    tuition.tuition_deposit = None
                    tuition.currency = "GBP"
                    tuition.save()
                    after = currency_snapshot(tuition)
                    TuitionSource.objects.update_or_create(
                        tuition=tuition,
                        defaults={"academic_year": "2027/28", "source_url": URLS[item["cid"]],
                                  "source_course_code": item["cid"], "source_course_name": TITLES[item["cid"]],
                                  "fee_basis": "annual_tuition", "student_contribution": None,
                                  "published_total": Decimal("13278.00") if item["cid"] == "C_UK020_139" else None,
                                  "raw_fees": self.raw_fee_note(item["cid"], fee["residency"], fee["amount"])}
                    )
                    TuitionUpdateAudit.objects.create(tuition=tuition, course_identifier=item["cid"], residency=fee["residency"],
                                                      before=before, after=after)
        self.stdout.write(self.style.SUCCESS(
            f"Imported {len(plan)} UK020 courses and {planned_fee_count} verified tuition rows; removed {planned_delete_count} guarded legacy rows."
        ))

    @staticmethod
    def raw_fee_note(cid, residency, amount):
        note = {"academic_year": "2027/28", "residency": residency, "verified_amount_gbp": str(amount),
                "scholarship_deduction_gbp": "0.00", "deposit": "not confirmed; store NULL"}
        if cid == "C_UK020_139":
            note.update({"official_full_course_fee_gbp": "13278.00", "annual_installment_gbp": "4426.00",
                         "installments": 3, "discount_condition": "20% alumni discount only if eligible and self-funded"})
        elif cid in {"C_UK020_134", "C_UK020_136", "C_UK020_142"}:
            note["discount_condition"] = "20% Graduate Loyalty Discount only if eligible and self-funded; not deducted"
        if cid in {"C_UK020_136", "C_UK020_142"}:
            note["part_time_fee_gbp_per_year"] = {"HOME": "6500.00", "INTL": "10000.00"}[residency]
            note["stored_fee_basis"] = "published full-time annual fee; PT fee retained in verification ledger"
        return note

    @staticmethod
    def unique(path, ids):
        found = {}
        for row in read_rows(path):
            cid = row.get("course_id", "")
            if cid in ids:
                if cid in found:
                    raise CommandError(f"Duplicate row: {cid} in {path.name}.")
                found[cid] = row
        if set(found) != ids:
            raise CommandError(f"Missing rows in {path.name}: {sorted(ids - set(found))}.")
        return found

    @staticmethod
    def fee_rows():
        found = {cid: {} for cid in IDS}
        for row in read_rows(FEES):
            cid, residency = row.get("course_id", ""), row.get("residency", "")
            if cid not in IDS or residency not in EXPECTED_FEES[cid] or residency in found[cid]:
                raise CommandError("Unexpected or duplicate verified tuition row.")
            found[cid][residency] = row
        if len(read_rows(FEES)) != 6 or any(set(found[cid]) != set(EXPECTED_FEES[cid]) for cid in IDS):
            raise CommandError("Expected exactly six verified tuition rows, with only published residency categories.")
        return found

    @staticmethod
    def source_fee_rows():
        found = {cid: {} for cid in IDS}
        with SOURCE_FEES.open(newline="", encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                cid, residency = row.get("course_id", ""), row.get("residency", "")
                if cid in IDS and residency in {"HOME", "EU", "INTL"}:
                    if residency in found[cid]:
                        raise CommandError(f"Duplicate seeded tuition row for {cid}/{residency}.")
                    found[cid][residency] = row
        return found
