"""Guarded Medicine preparation with read-only receipt reconciliation."""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import import10_connector, medicine_preparation, owned10
from app.scraping.uk.brunel.commands.import_brunel_guarded10 import previous_guard


def reconcile(use_reviewed=False, fetch=medicine_preparation.fetch_source):
    root = Path(settings.BASE_DIR)
    today = owned10.today_local()
    before = stable_state()
    plan = medicine_preparation.load_plan(root)
    if not import10_connector.connected(root):
        raise ValueError("Expected guarded10 ownership and comparison hooks.")
    snapshot, state = owned10.read_state(root, today)
    if state != "already_imported" or len(snapshot["sources"]) != 51:
        raise ValueError("Expected the 51 imported Brunel receipts.")
    previous_guard(root, today)

    checks = medicine_preparation.revalidate(root, plan, today, use_reviewed, fetch)
    result = medicine_preparation.report(plan, checks, today)
    result.update(
        verified_fee_guards_passed=51,
        bournemouth_retained_fee_scopes=39,
        owned51_receipt_expiry=owned10.load_plan(root)["expires_on"],
    )
    if owned10.read_state(root, today) != (snapshot, state) or stable_state() != before:
        raise ValueError("Database state changed during preparation. Review the current receipts before retrying.")
    return result


class Command(BaseCommand):
    help = "Prepare a read-only September 2027 Medicine MBBS preview."

    def add_arguments(self, parser):
        parser.add_argument(
            "--use-reviewed-source-review",
            action="store_true",
            help="Permit the unexpired pinned capture after a network failure or HTTP 403/429.",
        )

    def handle(self, *args, **options):
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                result = reconcile(options["use_reviewed_source_review"])
        except Exception as exc:
            raise CommandError(str(exc)) from exc

        folder = (
            Path(settings.BASE_DIR)
            / "logs/brunel"
            / ("medicine-preparation-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        )
        folder.mkdir(parents=True)
        path = folder / "reconciliation.json"
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        keys = (
            "assessed", "assessment_date", "run_date", "expires_on", "supported_fee_preparation_count",
            "source_status_counts", "fee_source_blockers", "deposit_source_blockers", "funding_source_blockers",
            "verified_fee_guards_passed", "pending_brunel_fee_reviews", "actionable_import_proposals", "status",
        )
        self.stdout.write(json.dumps({key: result[key] for key in keys}, indent=2))
        self.stdout.write(f"Report {path}")
        if result["evidence_recheck_required"]:
            raise CommandError("Review the blocked official sources in the preparation report.")
