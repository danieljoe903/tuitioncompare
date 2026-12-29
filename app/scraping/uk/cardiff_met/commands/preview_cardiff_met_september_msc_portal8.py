"""Compare the eight reviewed portal selections with their existing fee receipts."""

from datetime import timezone as utc
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.utils import timezone

from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only
from ..september8_import import APPLICATION_STATUS, inspect, load_fees
from .import_cardiff_met_january4 import save_report
from .preview_cardiff_met_september8 import load_plan, require

OBSERVED_ON = "2026-11-13"
PORTAL_URL = "https://cis.cardiffmet.ac.uk/IOOA/Application/Create"
INTAKE_LABEL = "Year 1 Full Time September 2027"
PROPOSED_STATUS = "international_portal_intake_selectable"

# Course names and file references transcribed from the signed-in portal screenshots.
OBSERVATIONS = {
    "C_UK018_22": ("MSc Strategic Marketing", "image(20261113-222305).png"),
    "C_UK018_24": ("MSc Financial Management", "image(20261113-222355).png"),
    "C_UK018_41": ("MSc International Business Management", "image(20261113-221814).png"),
    "C_UK018_65": ("MSc Accounting and Finance", "image(20261113-222429).png"),
    "C_UK018_74": ("MSc International Supply Chain & Logistics Management", "image(20261113-222515).png"),
    "C_UK018_91": ("MSc Digital Marketing Management", "image(20261113-222548).png"),
    "C_UK018_BF_SEP27": ("MSc Banking and Finance", "image(20261113-220409).png"),
    "C_UK018_PM_SEP27": ("MSc Project Management", "image(20261113-194134).png"),
}


def build_preview(rows):
    by_id = {row["after"]["course"]["course_id"]: row for row in rows}
    require(len(rows) == len(OBSERVATIONS) and by_id.keys() == OBSERVATIONS.keys(),
            "The reviewed portal options differ from the September MSc import scope.")
    require(all(row["state"] == "already_imported" for row in rows),
            "The eight September MSc fee receipts must already be imported.")
    records = []
    for course_id, (name, screenshot) in OBSERVATIONS.items():
        row = by_id[course_id]
        course = row["after"]["course"]
        tuition = row["after"]["tuition"]
        records.append({
            "course_id": course_id,
            "stored_title": course["title"],
            "portal_course_label": name,
            "screenshot_reference": screenshot,
            "portal_intake_label": INTAKE_LABEL,
            "intake_month": course["start_month"],
            "intake_year": course["start_year"],
            "academic_year": "2027/28",
            "residency": tuition["residency"],
            "tuition_id": tuition["id"],
            "published_programme_tuition_gbp": tuition["tuition_fee"],
            "existing_receipt_application_status": APPLICATION_STATUS,
            "proposed_application_status": PROPOSED_STATUS,
            "application_deadline_confirmed": False,
            "place_availability_confirmed": False,
            "confirmed_applicant_scholarship_gbp": None,
            "confirmed_applicant_deposit_gbp": None,
        })
    return records


class Command(BaseCommand):
    help = "Preview application portal evidence against eight Cardiff Met September MSc fee receipts."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("september-msc-portal8-preview-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True, exist_ok=False)
        path = folder / "reconciliation.json"
        report = {
            "university_id": "UK018",
            "run_at": now.isoformat(),
            "portal_observed_on": OBSERVED_ON,
            "portal_url": PORTAL_URL,
            "portal_evidence_type": "reviewed_signed_in_screenshots",
            "portal_rechecked_live": False,
            "database_changes": False,
            "comparison_changes": False,
            "combined_register_changed": False,
            "matched_receipts": 0,
            "proposed_application_status_updates": 0,
        }
        try:
            plan = load_plan(root)
            fees = load_fees(root)
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                rows = inspect(plan, fees)
            records = build_preview(rows)
        except (DatabaseError, OSError, ValueError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc
        report.update(status="preview", matched_receipts=len(records),
                      proposed_application_status_updates=len(records), records=records)
        save_report(path, report)
        self.stdout.write(
            f"Cardiff Met September MSc portal preview: {len(records)} fee receipts matched, "
            f"{len(records)} proposed application-status updates, 0 changed."
        )
        self.stdout.write(f"Report {path}")
