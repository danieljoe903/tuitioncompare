"""Read-only reconciliation for Cardiff Met's reviewed fee and intake records."""

from collections import Counter
from datetime import timezone as utc
from hashlib import sha256
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.utils import timezone

from app.models import Course, Tuition, TuitionSource
from ..audit_select_guard import read_only
from .. import january4_import, september_ug28_comparison, september_ug28_import
from ..september8_import import load_fees
from ..september_ug28_applications import load_review, saved_application
from .import_cardiff_met_january4 import save_report
from .preview_cardiff_met_january4 import load_plan as load_january_plan
from .preview_cardiff_met_september8 import load_plan as load_msc_plan, require
from .preview_cardiff_met_september_ug28 import load_plan as load_ug_plan
from .update_cardiff_met_september_msc_portal8 import inspect_update


CASE_PATH = Path("data/universities/uk/cardiff_met/audit-review197.json")
CASE_SHA256 = "5ceacd5552954da6c004233b2e533690a126faf4b70f6c1d7274ce768c93eefe"
UG_REVIEW_CATEGORY = "September undergraduate fee candidates"


def load_cases(root):
    raw = (root / CASE_PATH).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == CASE_SHA256, "The saved Cardiff Met review differs.")
    review = json.loads(raw)
    require(len(review["records"]) == 197, "Expected 197 previously reviewed records.")
    return review


def _build_prior40_audit(root, now):
    prior_review = load_cases(root)
    january = load_january_plan(root)
    msc = load_msc_plan(root)
    ug = load_ug_plan(root)
    raw_views = (root / "app/views.py").read_bytes()
    require(september_ug28_comparison.patch(raw_views, ug) == raw_views,
            "The Cardiff Met comparison hooks must be installed.")

    january_rows = january4_import.inspect(january)
    msc_rows, unapplied = inspect_update(msc, load_fees(root))
    ug_rows = september_ug28_import.inspect(ug)
    require(len(january_rows) == 4 and all(row["state"] == "already_imported" for row in january_rows),
            "The four January fee receipts must already be imported.")
    require(len(msc_rows) == 8 and not unapplied, "All eight MSc portal observations must be applied.")
    require(len(ug_rows) == 28 and all(row["state"] == "already_imported" for row in ug_rows),
            "The 28 undergraduate fee receipts must already be imported.")

    january_ids = {row["course_id"] for row in january_rows}
    msc_by_id = {row["course_id"]: row for row in msc_rows}
    ug_by_id = {row["record"]["course"]["course_id"]: row["record"] for row in ug_rows}
    owned = january_ids | set(msc_by_id) | set(ug_by_id)
    require(len(owned) == 40, "The three validated Cardiff Met batches overlap.")
    cases = prior_review["records"]
    require({pk for pk, case in cases.items() if case["review_category"] == UG_REVIEW_CATEGORY} == ug_by_id.keys(),
            "The imported undergraduate batch differs from the previous review.")
    require(set(cases) & owned == ug_by_id.keys(), "The review overlaps an unexpected receipt.")

    stored = Course.objects.using(connection.alias).filter(university_id="UK018").order_by("pk")
    courses = {row["course_id"]: row for row in stored.values(
        "course_id", "title", "level", "duration", "start_month", "start_year", "is_active",
    )}
    expected = set(cases) | owned
    require(courses.keys() == expected,
            f"Cardiff Met inventory drift. Missing: {sorted(expected - courses.keys())}. "
            f"Unexpected: {sorted(courses.keys() - expected)}.")
    require(all(courses[pk]["is_active"] for pk in owned), "A course with a verified receipt is inactive.")

    tuition_rows = Tuition.objects.using(connection.alias).filter(
        course__university_id="UK018", residency="INTL",
    )
    stored_fees = Counter(tuition_rows.values_list("course_id", flat=True))
    receipts = TuitionSource.objects.using(connection.alias).select_related("tuition").filter(
        tuition__in=tuition_rows,
    ).order_by("tuition__course_id")
    sources = {source.tuition.course_id: source for source in receipts if source.tuition.course_id in owned}
    require(sources.keys() == owned, "A verified international tuition source is missing.")
    require(all(source.checked_at <= now for source in sources.values()), "A verified receipt is future-dated.")
    other_source_ids = [source.tuition.course_id for source in receipts if source.tuition.course_id not in owned]

    deadline = january4_import.deadline(january)
    application_review = load_review(root)
    application_queue = []
    verified = []
    for pk, source in sorted(sources.items()):
        if pk in january_ids:
            application = {"status": "published_deadline_recorded",
                           "deadline_uk": deadline.isoformat(), "deadline_reached": now >= deadline}
        elif pk in msc_by_id:
            application = msc_by_id[pk]["portal_observation"]
        else:
            application = saved_application(source, application_review, pk)
            if application is None:
                application_queue.append(pk)
                application = {
                    "status": "course_specific_application_opening_unconfirmed",
                    "course_url": ug_by_id[pk]["course_url"], "ucas_url": ug_by_id[pk]["ucas_url"],
                    "ucas_code": ug_by_id[pk]["ucas_code"],
                }
        verified.append({
            **courses[pk], "tuition_id": source.tuition_id, "source_id": source.pk,
            "fee_amount_gbp": source.tuition.tuition_fee, "academic_year": source.academic_year,
            "fee_basis": source.fee_basis, "fee_source_url": source.source_url,
            "fee_receipt_checked_at": source.checked_at.isoformat(), "application": application,
        })

    outstanding = [
        {**courses[pk], **cases[pk], "stored_international_tuition_rows": stored_fees[pk]}
        for pk in sorted(expected - owned)
    ]
    active_cases = [row for row in outstanding if row["is_active"]]
    return {
        "status": "reviewed_with_outstanding_cases" if outstanding else "reviewed",
        "prior_review_date": prior_review["reviewed_on"],
        "total_course_records": len(courses),
        "active_courses": sum(row["is_active"] for row in courses.values()),
        "inactive_courses": sum(not row["is_active"] for row in courses.values()),
        "verified_international_fee_receipts": len(verified),
        "receipt_counts": {"january_msc": len(january_ids), "september_msc": len(msc_by_id),
                           "september_undergraduate": len(ug_by_id)},
        "outstanding_fee_reviews": len(outstanding),
        "outstanding_active_fee_reviews": len(active_cases),
        "outstanding_active_reason_counts": dict(sorted(Counter(row["review_category"] for row in active_cases).items())),
        "other_international_source_course_ids": sorted(set(other_source_ids)),
        "missing_stored_international_tuition_course_ids": sorted(expected - stored_fees.keys()),
        "verified_records": verified,
        "outstanding_records": outstanding,
        "undergraduate_published_ucas_routes": len(ug_by_id) - len(application_queue),
        "application_verification_queue": application_queue,
        "undergraduate_course_vacancy_checks_pending": sorted(ug_by_id),
        "actionable_import_proposals_from_reviewed_evidence": 0,
    }


class Command(BaseCommand):
    help = "Audit Cardiff Met's three fee batches and remaining cases without changing database rows."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("audit-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True, exist_ok=False)
        path = folder / "reconciliation.json"
        report = {
            "university_id": "UK018", "run_at": now.isoformat(),
            "database_changes": False, "live_source_refresh": False, "combined_register_changed": False,
        }
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                report.update(build_audit(root, now))
        except (DatabaseError, OSError, SyntaxError, ValueError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc
        save_report(path, report)
        self.stdout.write(
            f"Cardiff Met read-only audit: {report['total_course_records']} records, "
            f"{report['verified_international_fee_receipts']} verified fee receipts, "
            f"{report['outstanding_active_fee_reviews']} active fee reviews outstanding."
        )
        self.stdout.write(
            f"{len(report['application_verification_queue'])} undergraduate application checks queued. "
            "No database or register changes."
        )
        self.stdout.write(f"Report {path}")

# Cardiff Met seven-course conditional EU audit extension v1
def build_audit(root, now):
    from ..guarded7_eu_import import augment_audit
    return augment_audit(root, now, _build_prior40_audit(root, now))

# Cardiff Met May MSc signed fee audit extension v1
def build_audit(root, now):
    from ..may_acs_import import augment_audit
    return augment_audit(root, now, _build_prior40_audit(root, now))
