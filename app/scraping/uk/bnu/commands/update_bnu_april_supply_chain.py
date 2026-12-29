"""Preview, stage, or apply the exact BNU April Supply Chain update."""
import csv
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.models import Course, Tuition, University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables, save
from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu import supply_chain_update as update
from app.scraping.uk.bnu.commands.import_bnu_pgt12 import write_items
from app.scraping.uk.bnu.pgt12_import import load_plan, load_supply_item
from app.scraping.uk.bnu.supply_chain_review import csv_references, database_references, pair_records


def references(root, snapshot, files):
    _, targets = pair_records(snapshot)
    database = database_references(targets)
    evidence.require(not database["unmapped_tables"]
                     and all(ref["financial_or_audit_link"] for ref in database["references"]),
                     "New operational database references or unscanned tables need review.")
    scans = csv_references(root, targets)
    expected = {(rel, cid, count) for rel, count in zip(update.CSV_PATHS, (1, 2))
                for cid in update.PAIR if files[rel][0] == files[rel][1]}
    actual = {(ref["path"], ref["course_id"], ref["rows"]) for ref in scans["references"]}
    evidence.require(expected == actual, "The reviewed CSV reference inventory changed.")
    return {"database": database, "csv": scans}


class Command(BaseCommand):
    help = "Preview, stage CSV detachment, or apply the exact BNU April Supply Chain update."

    def add_arguments(self, parser):
        action = parser.add_mutually_exclusive_group()
        action.add_argument("--stage", action="store_true", help="Back up and detach CSV rows and install the comparison hook.")
        action.add_argument("--apply", action="store_true", help="Commit the exact database update after staging.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        logs = root / "logs/bnu"
        folder = logs / ("april-supply-chain-update-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        staging = logs / "april-supply-chain-stage-v1"
        report_path = folder / "reconciliation.json"
        report = {"database_changes": False, "changed_records": 0, "stage_folder": str(staging),
                  "live_sources_refreshed": False}
        try:
            baseline, _, items = load_plan(root)
            keeper = load_supply_item(root, baseline)
            connection.ensure_connection()
            files, plan, existing = update.stage_plan(root, staging)
            with connection.execute_wrapper(readonly):
                snapshot = export_school("UK016")
                state = update.inspect_state(snapshot, baseline, items, keeper)
                refs = references(root, snapshot, files)
            staged = existing and all(current == target for current, _, target in files.values())
            fee = keeper["after"]["source"]["raw_fees"]["published_annual_tuition"]
            today = evidence.today_local()
            report.update(state="preview", staging_complete=staged, stage_plan=plan,
                          run_date=today.isoformat(), evidence_expires_on=fee["review_until"],
                          source_recheck_required=not date.fromisoformat(fee["reviewed_on"]) <= today
                          <= date.fromisoformat(fee["review_until"]),
                          reference_review=refs, proposed_keeper=keeper, retire_id=update.DUPLICATE,
                          duplicate_after={"is_active": False}, retained_prior_fee_receipts=12)
            if state == "already_applied":
                evidence.require(staged, "Applied database state found, but staged files differ.")
                report["state"] = state
            elif options["stage"]:
                update.require_current(keeper)
                update.stage_files(root, staging, files, plan, existing, save)
                current_files, _, _ = update.stage_plan(root, staging)
                evidence.require(all(current == target for current, _, target in current_files.values()),
                                 "File staging is incomplete. Rerun --stage.")
                report.update(state="staged", staging_complete=True)
            elif options["apply"]:
                evidence.require(staged, "Complete --stage before applying database changes.")
                update.require_current(keeper)
                require_atomic_tables()
                with transaction.atomic(durable=True):
                    University.objects.select_for_update().get(pk="UK016")
                    list(Course.objects.select_for_update().filter(university_id="UK016").order_by("pk"))
                    list(Tuition.objects.select_for_update().filter(course__university_id="UK016").order_by("pk"))
                    locked = export_school("UK016")
                    evidence.require(update.inspect_state(locked, baseline, items, keeper) == "ready",
                                     "BNU database changed before the update.")
                    files, _, _ = update.stage_plan(root, staging)
                    evidence.require(all(current == target for current, _, target in files.values()),
                                     "Staged files changed before apply.")
                    references(root, locked, files)
                    update.require_current(keeper)
                    save(folder / "recovery-before.json", dict(report, pair_before=pair_records(locked)[0]))
                    write_items([keeper])
                    evidence.require(Course.objects.filter(pk=update.DUPLICATE, university_id="UK016",
                                                           is_active=True).update(
                        is_active=False, updated_at=timezone.now()) == 1, "Expected one duplicate retirement.")
                    evidence.require(update.inspect_state(export_school("UK016"), baseline, items, keeper)
                                     == "already_applied", "BNU post-write verification failed.")
                    latest_files, _, _ = update.stage_plan(root, staging)
                    evidence.require(all(current == target for current, _, target in latest_files.values()),
                                     "Staged files changed during the database update.")
                report.update(state="applied", database_changes=True, changed_records=2)
        except (OSError, ValueError, KeyError, SyntaxError, csv.Error, DatabaseError) as exc:
            save(report_path, dict(report, state="blocked", error=str(exc)))
            raise CommandError(f"{exc} Report: {report_path}") from exc
        try:
            save(report_path, report)
        except OSError as exc:
            if report["database_changes"]:
                raise CommandError(f"Database committed. Recovery record: {folder / 'recovery-before.json'}") from exc
            raise
        self.stdout.write(f"BNU April Supply Chain: {report['state']}. "
                          f"Changed course records: {report['changed_records']}. "
                          f"File staging complete: {report['staging_complete']}.")
        self.stdout.write(f"Report {report_path}")
