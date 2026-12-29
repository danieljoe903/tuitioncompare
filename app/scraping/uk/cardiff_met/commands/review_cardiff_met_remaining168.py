"""Reconcile all remaining Cardiff Met courses with the 7 December source review."""
import csv
from collections import Counter
from datetime import timezone as utc
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.utils import timezone

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from app.scraping.uk.bcu.duplicate_references import readonly
from ..remaining168_review import load_review, reconcile
from ..mba_retirement import (
    load_baseline as load_mba_baseline, load_receipt, db_review,
    financial_state, expected_after,
)
from .audit_cardiff_met import build_audit
from .import_cardiff_met_january4 import save_report


def snapshot():
    using = connection.alias
    course_ids = Course.objects.using(using).filter(university_id="UK018").values_list("pk", flat=True)
    fees = Tuition.objects.using(using).filter(course_id__in=course_ids).order_by("pk")
    fee_ids = fees.values_list("pk", flat=True)
    return {
        "courses": list(Course.objects.using(using).filter(pk__in=course_ids).order_by("pk").values()),
        "tuitions": list(fees.values()),
        "sources": list(TuitionSource.objects.using(using).filter(tuition_id__in=fee_ids).order_by("pk").values()),
        "audits": list(TuitionUpdateAudit.objects.using(using).filter(tuition_id__in=fee_ids).order_by("pk").values()),
    }


class Command(BaseCommand):
    help = "Read-only review of the 168 outstanding Cardiff Met records, prioritising May and September 2027."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("remaining168-review-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True)
        path = folder / "reconciliation.json"
        report = {"university_id": "UK018", "run_at": now.isoformat(),
            "source_review_mode": "captured_factual_review", "live_source_refresh_by_this_command": False,
            "database_changes": False, "csv_dataset_changes": False,
            "combined_register_changed": False, "comparison_changes": False,
            "confirmed_applicant_awards_created": 0, "applicant_deposit_quotes_created": 0,
            "actionable_import_proposals": 0}
        try:
            review = load_review(root)
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                before = snapshot()
                audit = build_audit(root, now)
                if (audit["total_course_records"], audit["active_courses"], audit["inactive_courses"], audit["verified_international_fee_receipts"], audit["outstanding_active_fee_reviews"]) != (209, 208, 1, 40, 168):
                    raise ValueError("Expected 209 total / 208 active / 1 inactive / 40 owned / 168 active pending.")
                if audit["other_international_source_course_ids"]:
                    raise ValueError("Unexpected international fee provenance requires review.")
                pending = {row["course_id"] for row in audit["outstanding_records"] if row["is_active"]}
                owned = {row["course_id"] for row in audit["verified_records"]}
                current = {row["course_id"]: row for row in before["courses"] if row["course_id"] in pending}
                report.update(reconcile(review, current, owned, now.astimezone(ZoneInfo("Africa/Lagos")).date()))
                mba_baseline = load_mba_baseline(root)
                receipt = load_receipt(root, mba_baseline)
                pair, _, _ = db_review()
                if not receipt or financial_state(pair) != expected_after(mba_baseline):
                    raise ValueError("The signed MBA retirement or its retained financial history changed.")
                if snapshot() != before:
                    raise ValueError("Cardiff Met course, tuition, source or audit data changed during review.")
            report.update({
                "reviewed_on": review["reviewed_on"], "evidence_expires_on": review["expires_on"],
                "source_status_counts": review["source_status_counts"],
                "source_capture_count": len(review["source_projections"]),
                "current_catalogue_listing_count": review["current_catalogue"]["listing_count"],
                "prior_reason_counts": dict(Counter(row["prior_review_category"] for row in review["records"])),
                "policies": review["policies"], "source_projections": review["source_projections"],
                "retained_cardiff_met_fee_receipts": 40, "active_pending_records": 168,
                "retired_duplicate_preserved": True, "financial_snapshot_unchanged": True,
                "database_scope_matches_saved_inventory": not report["stored_course_drift_ids"],
                "prior_live_quotes_refreshed": False,
                "status": "reviewed_with_outstanding_cases_separate_preparation_required",
            })
            if report["evidence_recheck_required"] or report["stored_course_drift_ids"]:
                report["status"] = "reviewed_with_source_or_record_rechecks_required"
        except (DatabaseError, OSError, ValueError, KeyError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc
        save_report(path, report)
        with (folder / "records.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["course_id", "stored_title", "stored_intake", "classification", "preparation_supported", "finding"])
            for row in report["records"]:
                actual = row["current_course"]
                writer.writerow([row["course_id"], actual["title"], f"{actual['start_month']} {actual['start_year']}", row["review_classification"], row["documentary_preparation_supported"], row["finding"]])
        self.stdout.write(f"Cardiff Met remaining168: {report['assessed']} assessed; {len(report['documentary_september_fee_candidate_ids'])} documentary September fee candidates; {len(report['may_preparation_lead_ids'])} May leads.")
        self.stdout.write("40 fee receipts and the MBA retirement retained. No imports, applicant awards, deposit quotes or register changes.")
        self.stdout.write("Captured 7 December 2026 source review; this command does not refresh pages or renew receipts.")
        self.stdout.write(f"Report {path}")
