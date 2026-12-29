"""Separate guarded one-record MBA retirement; default is a read-only preview."""
from datetime import timezone as utc
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.utils import timezone

from app.models import Course
from ..mba_retirement_preview import KEEP, RETIRE, EXPECTED_BASELINE_SHA256
from ..mba_retirement import (
    RECEIPT, atomic_json, command_lock, database_binding, db_review, digest, expected_after,
    files_review, files_unchanged, financial_state, load_baseline, load_receipt,
    lock_pair, reviewed_state, serializable_transaction, verify_importer_rejection, write_receipt,
)


class Command(BaseCommand):
    help = "Preview or apply the single reviewed duplicate MBA soft retirement, preserving all tuition history."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--accept-retirement", action="store_true")

    def handle(self, *args, **options):
        applying = options.get("apply", False)
        if applying and not options.get("accept_retirement", False):
            raise CommandError("Use --apply --accept-retirement for the reviewed one-record soft retirement.")
        root = Path(settings.BASE_DIR).resolve()
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("mba-retirement-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True)
        path = folder / "reconciliation.json"
        report = {"university_id": "UK018", "run_at": now.isoformat(), "status": "checking",
            "canonical_course_id": KEEP, "retired_course_id": RETIRE,
            "changed_course_records": 0, "database_changes": False, "csv_changes": False,
            "combined_register_changed": False, "comparison_code_changes": False,
            "live_admissions_check_performed": False, "fee_or_funding_import_proposals": 0,
            "receipt_path": RECEIPT, "receipt_finalized": False,
            "transaction_committed": False, "write_attempted": False}
        payload = None
        try:
            connection.ensure_connection()
            baseline = load_baseline(root)
            initial_files = files_review(root, baseline)
            report["importer_checks"] = initial_files["importers"]
            report["csv_reference_review"] = initial_files["csv"]
            report["project_reference_review"] = initial_files["project"]
            if applying:
                with command_lock(root):
                    receipt = load_receipt(root, baseline)
                    with serializable_transaction():
                        lock_pair()
                        before, extra, sessions = db_review()
                        state = reviewed_state(before, extra, sessions, initial_files, baseline, receipt)
                        report["state_before"] = state
                        report["before"] = before
                        report["session_reference_review"] = sessions
                        report["extended_database_reference_review"] = extra
                        files_unchanged(initial_files, files_review(root, baseline))
                        atomic_json(folder / "backup.json", {
                            "pair": before, "csv_fingerprints": initial_files["csv"]["files"],
                            "reviewed_sources": initial_files["sources"], "previous_receipt": receipt,
                            "database_binding": database_binding(), "created_at": now.isoformat(),
                        })
                        payload = receipt or {
                            "version": 1, "phase": "prepared", "canonical_id": KEEP, "retired_id": RETIRE,
                            "baseline_sha256": EXPECTED_BASELINE_SHA256,
                            "database_binding": database_binding(), "after_state_sha256": digest(expected_after(baseline)),
                            "prepared_at": now.isoformat(), "backup_path": str((folder / "backup.json").relative_to(root)),
                        }
                        if state == "preview":
                            write_receipt(root, payload)
                            report["write_attempted"] = True
                            changed = Course.objects.using(connection.alias).filter(pk=RETIRE, is_active=True).update(is_active=False)
                            if changed != 1:
                                raise ValueError("The conditional retirement must update exactly one active duplicate.")
                            report["planned_database_change"] = {"course_id": RETIRE, "field": "is_active", "before": True, "after": False}
                        after, final_extra, final_sessions = db_review()
                        if financial_state(after) != expected_after(baseline):
                            raise ValueError("Post-write state contains an unexpected course, tuition or reference change; rolling back.")
                        reviewed_state(after, final_extra, final_sessions, initial_files, baseline, payload)
                        if final_extra != extra:
                            raise ValueError("Database references changed during retirement; rolling back.")
                        report["verification"] = verify_importer_rejection()
                        files_unchanged(initial_files, files_review(root, baseline))
                        report["after"] = after
                    report["transaction_committed"] = True
                    report["database_changes"] = state == "preview"
                    report["changed_course_records"] = 1 if state == "preview" else 0
                    report["status"] = "applied" if state == "preview" else "already_retired"
                    payload = dict(payload, phase="applied", verified_at=timezone.now().isoformat())
                    write_receipt(root, payload)
                    report["receipt_finalized"] = True
            else:
                receipt = load_receipt(root, baseline)
                pair, extra, sessions = db_review()
                report["status"] = reviewed_state(pair, extra, sessions, initial_files, baseline, receipt)
                report["before"] = pair
                report["session_reference_review"] = sessions
                report["extended_database_reference_review"] = extra
                files_unchanged(initial_files, files_review(root, baseline))
                final_pair, final_extra, final_sessions = db_review()
                if financial_state(final_pair) != financial_state(pair) or extra != final_extra:
                    raise ValueError("Database state changed during the preview.")
                reviewed_state(final_pair, final_extra, final_sessions, initial_files, baseline, receipt)
                if report["status"] == "already_retired":
                    report["verification"] = verify_importer_rejection()
                    report["receipt_finalized"] = receipt["phase"] == "applied"
            report["proposed_retirements"] = 1 if report["status"] == "preview" else 0
            report["retirement_applied"] = report["status"] in ("applied", "already_retired")
            report["scholarship_and_deposit_values_remain_unverified"] = True
        except (DatabaseError, OSError, ValueError, SyntaxError) as exc:
            report["reason"] = str(exc)
            outcome_unknown = False
            if report["write_attempted"] and not report["transaction_committed"]:
                try:
                    connection.ensure_connection()
                    observed, _, _ = db_review()
                    if financial_state(observed) == expected_after(baseline):
                        report.update(transaction_committed=True, database_changes=True, changed_course_records=1)
                    elif financial_state(observed) != financial_state(baseline["pair"]):
                        outcome_unknown = True
                except (DatabaseError, OSError, ValueError):
                    outcome_unknown = True
            if report["transaction_committed"]:
                report["status"] = "committed_receipt_finalization_required"
                note = "Database transaction committed; the prepared signed receipt permits verification/recovery on the next run."
            elif outcome_unknown:
                report.update(status="outcome_unconfirmed", database_changes=None, changed_course_records=None)
                note = "Database outcome could not be confirmed. Preserve the backup and prepared receipt; verify before any retry."
            else:
                report.update(status="blocked", changed_course_records=0, database_changes=False)
                note = "Retirement was not committed."
            atomic_json(path, report)
            raise CommandError(f"{exc} {note} Report {path}") from exc
        atomic_json(path, report)
        self.stdout.write(f"Cardiff Met MBA retirement: {report['status']}. Changed {report['changed_course_records']} course records.")
        self.stdout.write("Canonical MBA and all four tuition rows retained; no CSV, funding, deposit or register changes.")
        self.stdout.write(f"Report {path}")
