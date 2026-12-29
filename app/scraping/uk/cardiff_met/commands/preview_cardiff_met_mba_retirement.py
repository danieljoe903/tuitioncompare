"""Repeat MBA references and propose one soft retirement, without applying it."""
import csv
import hashlib
import json
from datetime import timezone as utc
from pathlib import Path

from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.utils import timezone

from app.scraping.uk.bcu.duplicate_references import decode, readonly
from ..mba_reference_scan import scan_files
from ..mba_session_review import review_sessions
from ..mba_retirement_preview import (
    KEEP, RETIRE, BASELINE_PATH, WRAPPER_PATH, EXPECTED_BASELINE_SHA256, read_local, importer_checks,
    csv_snapshot, blockers_for,
)
from .import_cardiff_met_january4 import save_report
from .preview_cardiff_met_january_mba import inspect_pair
from .review_cardiff_met_mba_references import targets_for, scan_database


def database_review(targets):
    result = scan_database(targets)
    # Sessions are decoded and counted separately. Never export their row PKs.
    result["text_and_typed_json_hits"] = [x for x in result["text_and_typed_json_hits"] if x.get("model") != "sessions.Session"]
    result["omissions"] = [x for x in result["omissions"] if x.get("model") != "sessions.Session"]
    return result


class Command(BaseCommand):
    help = "Read-only guarded preview: keep the standard MBA and propose soft retirement of its duplicate."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("mba-retirement-preview-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True)
        path = folder / "reconciliation.json"
        report = {
            "university_id": "UK018", "run_at": now.isoformat(), "mode": "read_only_retirement_preview",
            "status": "checking", "canonical_candidate": KEEP, "retirement_candidate": RETIRE,
            "retirement_approved": False, "retirements_applied": 0, "changed_course_records": 0,
            "database_changes": False, "csv_changes": False, "combined_register_changed": False,
            "comparison_changes": False, "live_admissions_check_performed": False,
            "fee_or_funding_import_proposals": 0, "proposals": [], "blockers": [],
        }
        try:
            if settings.SESSION_ENGINE != "django.contrib.sessions.backends.db":
                raise ValueError("Only the reviewed database session backend is supported; other storage needs review.")
            if settings.SESSION_SERIALIZER != "django.contrib.sessions.serializers.JSONSerializer":
                raise ValueError("Custom session serializer requires separate review.")
            raw_baseline = read_local(root, BASELINE_PATH)
            if hashlib.sha256(raw_baseline).hexdigest() != EXPECTED_BASELINE_SHA256:
                raise ValueError("Reviewed MBA baseline changed; restore the supplied baseline before review.")
            baseline = json.loads(raw_baseline.decode("utf-8-sig"))
            report["baseline_sha256"] = hashlib.sha256(raw_baseline).hexdigest()
            report["importer_checks"] = importer_checks(root, baseline)
            watched = {BASELINE_PATH, WRAPPER_PATH, *baseline["reviewed_ast_hashes"]}
            source_state = {name: hashlib.sha256(read_local(root, name)).hexdigest() for name in watched}
            datasets = csv_snapshot(root, decode)
            report["csv_reference_review"] = datasets
            if datasets["parse_errors"]:
                report["blockers"].append("csv_parse_errors_require_review")
                first = datasets["parse_errors"][0]
                raise ValueError(
                    f"CSV parse error in {first['path']} at physical line {first['physical_line']} "
                    f"(CSV record {first['attempted_csv_record']}): {first['reason']}. "
                    f"{len(datasets['parse_errors'])} file(s) failed strict parsing; "
                    "see csv_reference_review.parse_errors. No retirement proposed."
                )
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                if Session._meta.db_table not in connection.introspection.table_names():
                    raise ValueError("Database session table is absent.")
                pair = inspect_pair()
                report["pair"] = pair
                targets = targets_for(pair)
                extended = database_review(targets)
                sessions = review_sessions(
                    Session.objects.using(connection.alias).values_list("session_data", "expire_date").iterator(chunk_size=200),
                    targets, now, SessionStore().key_salt,
                )
            report["extended_database_reference_review"] = extended
            report["session_reference_review"] = sessions
            report["project_reference_review"] = scan_files(root)
            report["blockers"] = blockers_for(pair, extended, sessions, datasets,
                report["project_reference_review"], report["importer_checks"], baseline)
            # Repeat database and session observations after the filesystem scan.
            with connection.execute_wrapper(readonly):
                if inspect_pair() != pair or database_review(targets) != extended:
                    report["blockers"].append("database_references_changed_during_preview")
                final_sessions = review_sessions(
                    Session.objects.using(connection.alias).values_list("session_data", "expire_date").iterator(chunk_size=200),
                    targets, timezone.now(), SessionStore().key_salt,
                )
                if not final_sessions["active_session_reference_check_passed"]:
                    report["blockers"].append("active_session_references_or_decode_gaps_at_final_check")
                report["final_session_reference_review"] = final_sessions
            if csv_snapshot(root, decode) != datasets:
                report["blockers"].append("csv_inputs_changed_during_preview")
            if source_state != {name: hashlib.sha256(read_local(root, name)).hexdigest() for name in watched}:
                report["blockers"].append("review_inputs_changed_during_preview")
            if importer_checks(root, baseline) != report["importer_checks"]:
                report["blockers"].append("importer_checks_changed_during_preview")
            final_project = scan_files(root)
            for key in ("exact_course_id_hits", "possible_importers_or_dataset_readers", "omitted_paths"):
                if final_project[key] != report["project_reference_review"][key]:
                    report["blockers"].append("project_reference_inventory_changed_during_preview")
                    break
            report["blockers"] = sorted(set(report["blockers"]))
            report["status"] = "blocked" if report["blockers"] else "preview_passed_retirement_pending"
            report["future_import_behavior"] = {
                "csv_rows_retained": True,
                "main_importer": "After soft retirement, a retained inactive ID in either main CSV blocks the entire legacy import before writes.",
                "topup_mres_importer": "An inactive ID added to any of the four guarded datasets is rejected before import writes.",
                "inactive_database_row_must_be_retained": True,
                "no_bulk_import_executed_for_this_preview": True,
                "concurrent_bulk_import_not_certified": True,
            }
            if not report["blockers"]:
                report["proposals"] = [{"course_id": RETIRE, "field": "is_active", "before": True,
                    "after": False, "canonical_course_id": KEEP,
                    "reason": "Reviewed duplicate of the standard January MBA; retain tuition history and CSV import protection."}]
            report["proposed_retirements"] = len(report["proposals"])
            report["preservation_plan"] = {
                "canonical_course_details_unchanged": True,
                "all_four_tuition_rows_retained_unchanged": True,
                "csv_rows_retained_unchanged": True,
                "historical_review_files_retained": True,
                "scholarship_and_deposit_amounts_remain_unverified": True,
                "apply_requires_fresh_reference_and_drift_checks": True,
            }
        except (DatabaseError, OSError, ValueError, csv.Error, SyntaxError) as exc:
            report.update(status="blocked", reason=str(exc), proposals=[], proposed_retirements=0)
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc
        save_report(path, report)
        self.stdout.write(f"Cardiff Met MBA retirement: {report['status']}. Proposed {report['proposed_retirements']}, changed 0.")
        self.stdout.write(f"Reference blockers: {len(report['blockers'])}. No database, CSV, comparison or register changes.")
        self.stdout.write(f"Report {path}")
        if report["blockers"]:
            raise CommandError("Retirement preview blocked; inspect reconciliation.json. No retirement applied.")
