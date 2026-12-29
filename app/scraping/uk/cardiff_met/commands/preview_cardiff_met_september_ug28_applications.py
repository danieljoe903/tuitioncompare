"""Preview the reviewed September 2027 UCAS route on the 28 existing fee receipts."""

from datetime import timezone as utc
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.utils import timezone

from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only
from app.models import TuitionSource
from ..september_ug28_applications import (
    APPLICATION_KEY, application_observation, load_review, saved_application, ucas_listing_id,
)
from ..september_ug28_import import APPLICATION_STATUS, inspect, require
from .import_cardiff_met_january4 import save_report
from .preview_cardiff_met_september_ug28 import load_plan

def inspect_applications(plan, review, *, lock=False):
    require(plan["university_id"] == review["university_id"] == "UK018"
            and plan["fee_year"] == "2027/28" and plan["entry_year_annual_tuition_gbp"] == 16000,
            "The reviewed Cardiff Met undergraduate fee scope differs.")
    rows = inspect(plan, lock=lock)
    require(len(rows) == 28 and all(row["state"] == "already_imported" for row in rows),
            "All 28 undergraduate fee receipts must already be imported.")
    evidence_rows = review["records"]
    require({row["record"]["course"]["course_id"] for row in rows} == evidence_rows.keys(),
            "The import and reviewed UCAS records differ.")

    tuition_ids = [row["after"]["tuition"]["id"] for row in rows]
    sources = TuitionSource.objects.using(connection.alias).filter(tuition_id__in=tuition_ids)
    if lock:
        sources = sources.select_for_update()
    source_by_tuition = {source.tuition_id: source for source in sources}
    require(set(source_by_tuition) == set(tuition_ids), "The 28 international fee sources are required.")

    proposals = []
    updates = []
    for row in rows:
        course = row["after"]["course"]
        course_id = course["course_id"]
        fee = row["after"]["tuition"]
        evidence = evidence_rows[course_id]
        require(course["is_active"] and course["level"] == "UG"
                and course["start_year"] == 2027 and course["start_month"] == "September"
                and course["ucas_cao_code"] == evidence["ucas_course_code"]
                and ucas_listing_id(row["record"]["ucas_url"]) == ucas_listing_id(evidence["ucas_listing_url"]),
                f"{course_id} does not match the reviewed September UCAS option.")
        source = source_by_tuition[fee["id"]]
        require(source.checked_at <= timezone.now(), f"{course_id} has a future-dated fee receipt.")
        observation = application_observation(review, course_id)
        saved = saved_application(source, review, course_id)
        if saved is None:
            updates.append((source.pk, {**source.raw_fees, APPLICATION_KEY: observation}))
        proposals.append({
            "course_id": course_id,
            "course_title": course["title"],
            "tuition_id": fee["id"],
            "verified_annual_tuition_gbp": fee["tuition_fee"],
            "academic_year": plan["fee_year"],
            "current_application_status": saved["status"] if saved else APPLICATION_STATUS,
            "proposed_application_status": observation["status"],
            "proposed_application_label": observation["label"],
            **evidence,
            "ucas_equal_consideration_deadline": review["ucas"]["equal_consideration_deadline"],
            "course_vacancies_confirmed": None,
            "direct_portal_selectable_confirmed": None,
            "confirmed_course_start_day": None,
        })
    require(len(updates) in (0, len(proposals)), "The 28 application observations have mixed state.")
    return sorted(proposals, key=lambda row: row["course_id"]), updates


class Command(BaseCommand):
    help = "Preview UCAS application metadata for 28 imported Cardiff Met undergraduate records."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("september-ug28-applications-preview-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True, exist_ok=False)
        path = folder / "reconciliation.json"
        report = {
            "university_id": "UK018", "run_at": now.isoformat(), "matched": 0, "proposed": 0,
            "changed": 0, "database_changes": False, "combined_register_changed": False,
            "live_source_refresh": False,
        }
        try:
            review = load_review(root)
            plan = load_plan(root)
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                proposals, updates = inspect_applications(plan, review)
        except (DatabaseError, OSError, ValueError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc
        report.update(
            status="preview" if updates else "already_applied", matched=len(proposals),
            proposed=len(updates), records=proposals,
            **{key: value for key, value in review.items() if key not in ("university_id", "records")},
        )
        save_report(path, report)
        self.stdout.write(
            f"Cardiff Met undergraduate application preview: {len(proposals)} matched, "
            f"{len(updates)} proposed, 0 changed."
        )
        self.stdout.write(f"Report {path}")
