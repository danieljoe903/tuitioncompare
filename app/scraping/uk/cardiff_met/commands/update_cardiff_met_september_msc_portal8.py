"""Preview or atomically record the eight reviewed September MSc portal options."""

from datetime import timezone as utc
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from app.models import TuitionSource
from app.scraping.uk.bcu.retirement_service import require_atomic_tables
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only
from .. import september8_comparison, september8_portal as portal
from ..september8_import import inspect, load_fees
from .import_cardiff_met_january4 import save_report
from .preview_cardiff_met_september8 import load_plan, require
from .preview_cardiff_met_september_msc_portal8 import (
    INTAKE_LABEL, OBSERVED_ON, PORTAL_URL, PROPOSED_STATUS, build_preview,
)


def inspect_update(plan, fees, *, lock=False):
    records = build_preview(inspect(plan, fees, lock=lock))
    sources = TuitionSource.objects.using(connection.alias).filter(
        tuition_id__in=[record["tuition_id"] for record in records]
    )
    if lock:
        sources = sources.select_for_update()
    by_tuition = {source.tuition_id: source for source in sources}
    require(len(by_tuition) == len(records), "The eight original tuition sources are required.")
    updates = []
    for record in records:
        source = by_tuition[record["tuition_id"]]
        require(source.checked_at <= timezone.now(), "A fee receipt is dated in the future.")
        observed = portal.observation(record["course_id"])
        record["portal_observation"] = observed
        if portal.KEY in source.raw_fees:
            require(source.raw_fees[portal.KEY] == observed, "Existing portal evidence differs.")
        else:
            updates.append((source.pk, {**source.raw_fees, portal.KEY: observed}))
    require(len(updates) in (0, len(records)), "The eight portal observations have mixed state.")
    return records, updates


class Command(BaseCommand):
    help = "Preview or record dated Cardiff Met September 2027 MSc portal evidence for eight receipts."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Save the eight observations atomically.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("september-msc-portal8-update-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True, exist_ok=False)
        path = folder / "reconciliation.json"
        report = {
            "university_id": "UK018", "run_at": now.isoformat(),
            "portal_observed_on": portal.OBSERVED_ON, "portal_rechecked_live": False,
            "application_open_confirmed": False, "combined_register_changed": False,
            "changed": 0, "database_changes": False,
        }
        try:
            require((OBSERVED_ON, PORTAL_URL, INTAKE_LABEL, PROPOSED_STATUS)
                    == (portal.OBSERVED_ON, portal.PORTAL_URL, portal.INTAKE_LABEL, portal.STATUS),
                    "The installed portal preview uses different evidence.")
            plan = load_plan(root)
            fees = load_fees(root)
            views = root / "app/views.py"
            raw = views.read_bytes()
            require(september8_comparison.patch(raw) == raw, "The September comparison hook must be installed.")
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                records, updates = inspect_update(plan, fees)
            report.update(records=records, matched_receipts=len(records), proposed=len(updates),
                          status="preview" if updates else "already_applied")
            if options["apply"] and updates:
                require_atomic_tables()
                save_report(path, {**report, "status": "validated_before_apply"})
                with transaction.atomic():
                    _, locked = inspect_update(plan, fees, lock=True)
                    require(views.read_bytes() == raw, "The comparison hook changed during apply.")
                    for pk, payload in locked:
                        affected = TuitionSource.objects.using(connection.alias).filter(pk=pk).update(raw_fees=payload)
                        require(affected == 1, "A portal observation did not update one tuition source.")
                    _, remaining = inspect_update(plan, fees, lock=True)
                    require(not remaining, "Portal evidence failed verification after update.")
                report.update(status="applied" if locked else "already_applied",
                              changed=len(locked), database_changes=bool(locked))
        except (DatabaseError, OSError, SyntaxError, ValueError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc

        try:
            save_report(path, report)
        except OSError as exc:
            raise CommandError(
                f"State {report['status']}; {report['changed']} records changed. "
                f"Could not write the final report at {path}: {exc}"
            ) from exc
        self.stdout.write(
            f"Cardiff Met September MSc portal update: {report['status']}. "
            f"Matched {report['matched_receipts']}, proposed {report['proposed']}, changed {report['changed']}."
        )
        self.stdout.write(f"Report {path}")
