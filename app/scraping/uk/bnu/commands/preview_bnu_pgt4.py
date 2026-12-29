"""Preview the four remaining supported BNU postgraduate records without writes."""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.test import RequestFactory
from django.urls import Resolver404, resolve
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import save
from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu import pgt4_preview as preview
from app.scraping.uk.bnu.pgt12_import import load_plan, load_supply_item
from app.scraping.uk.bnu.supply_chain_update import inspect_state


def check_aviation_endpoint(record):
    """Observe the installed comparison response for the current, pre-import row."""
    path = "/api/compare-tuition/"
    try:
        endpoint = resolve(path)
    except Resolver404:
        return {"status": "endpoint_unavailable"}
    query = {
        "destination": "UK", "programme": "PG", "subject": record["current_course"]["title"],
        "study_mode": "part_time", "delivery": "distance_learning",
    }
    factory = RequestFactory()
    checks = {}
    for basis in ("annual", "programme_total"):
        request = factory.get(path, dict(query, comparison_basis=basis))
        request.session = {}
        response = endpoint.func(request, *endpoint.args, **endpoint.kwargs)
        checks[basis] = {"http_status": response.status_code}
        if response.status_code != 200:
            continue
        try:
            rows = json.loads(response.content)["results"]
            matches = [row for row in rows if row["course_id"] == preview.AVIATION]
        except (AttributeError, KeyError, TypeError, ValueError):
            checks[basis]["status"] = "unexpected_response"
            continue
        checks[basis]["matched_rows"] = len(matches)
        if len(matches) == 1:
            checks[basis]["current_values"] = {key: matches[0].get(key) for key in (
                "fee_available", "tuition_fee", "fee_label", "comparison_period",
                "academic_year", "intake_year", "study_mode", "delivery", "duration_months"
            )}
    return {
        "status": "pre_import_observation",
        "checks": checks,
        "post_import_annual_and_programme_total_checks_required": True,
    }


class Command(BaseCommand):
    help = "Read-only preview of the reviewed four BNU postgraduate courses."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        folder = root / "logs/bnu" / ("pgt4-preview-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        path = folder / "reconciliation.json"
        report = {"university_id": "UK016", "database_changes": False, "csv_changes": False,
                  "comparison_code_changes": False, "combined_register_changed": False,
                  "authorised_imports": 0, "live_sources_refreshed": False}
        try:
            today = evidence.today_local()
            review = preview.load_review(root, today)
            baseline, _, prior_items = load_plan(root)
            keeper = load_supply_item(root, baseline)
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                snapshot = export_school("UK016")
                evidence.require(inspect_state(snapshot, baseline, prior_items, keeper) == "already_applied",
                                 "Apply the previously reviewed April Supply Chain update before this preview.")
                rows = preview.build_rows(review, snapshot, prior_items)
                aviation, = [row for row in rows if row["course_id"] == preview.AVIATION]
                observation = check_aviation_endpoint(aviation)
                evidence.require(export_school("UK016") == snapshot, "BNU data changed during the preview.")
            report.update(
                state="preview", run_date=today.isoformat(), evidence_reviewed_on=review["reviewed_on"],
                evidence_expires_on=review["review_until"], review_sha256=preview.REVIEW_SHA256,
                reviewed_records=len(rows), fee_receipts_verified=len(prior_items) + 1,
                proposed_records=rows, held_record=review["held_record"],
                application_guide=review["guide"], application_form=review["application_form"],
                funding_sources=review["funding_sources"],
                scholarship_page_questions=review["scholarship_questions"],
                aviation_duration_sources=review["aviation_duration_sources"],
                aviation_current_endpoint=observation,
            )
        except (DatabaseError, OSError, ValueError, KeyError, TypeError) as exc:
            save(path, dict(report, state="blocked", error=str(exc)))
            raise CommandError(f"{exc} Report: {path}") from exc
        save(path, report)
        self.stdout.write(f"BNU PGT4 preview: {len(rows)} proposed, 0 changed, 13 existing fee receipts verified.")
        self.stdout.write("Data Science requires intake-month approval. Digital Marketing Leadership remains held.")
        self.stdout.write("Aviation comparison recorded before import. See report for its proposed annual display.")
        self.stdout.write(f"Report {path}")
