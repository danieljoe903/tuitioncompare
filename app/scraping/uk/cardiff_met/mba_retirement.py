"""Guards and signed local receipt for the single reviewed MBA soft retirement."""
import copy
import hashlib
import json
import os
import uuid
from contextlib import contextmanager
from pathlib import Path

from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core import signing
from django.core.management.base import CommandError
from django.db import connection, transaction, DatabaseError
from django.utils import timezone

from app.models import Course, Tuition
from app.scraping.uk.bcu.duplicate_references import readonly, decode
from .mba_reference_scan import scan_files
from .mba_session_review import review_sessions
from .mba_retirement_preview import (
    KEEP, RETIRE, BASELINE_PATH, WRAPPER_PATH, EXPECTED_BASELINE_SHA256,
    read_local, importer_checks, csv_snapshot, normalized_rows, blockers_for,
)
from .commands.preview_cardiff_met_january_mba import inspect_pair
from .commands.review_cardiff_met_mba_references import targets_for
from .commands.preview_cardiff_met_mba_retirement import database_review

RECEIPT = "logs/cardiff-met/mba-retirement-receipt.json"
SALT = "tuitioncompare.cardiff_met.mba_retirement.v1"


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def financial_state(pair):
    return {
        "courses": normalized_rows(pair["course_rows"]),
        "tuitions": normalized_rows(pair["tuition_rows"], True),
        "sources": pair["tuition_source_rows"], "audits": pair["tuition_update_audit_rows"],
        "references": pair["database_reference_review"],
    }


def database_binding():
    config = connection.settings_dict
    return digest({key: str(config.get(key, "")) for key in ("ENGINE", "NAME", "HOST", "PORT")})


def load_baseline(root):
    raw = read_local(root, BASELINE_PATH)
    if hashlib.sha256(raw).hexdigest() != EXPECTED_BASELINE_SHA256:
        raise ValueError("Reviewed baseline changed; no retirement is permitted.")
    return json.loads(raw.decode("utf-8-sig"))


def expected_after(baseline):
    state = financial_state(baseline["pair"])
    for row in state["courses"]:
        if row["course_id"] == RETIRE:
            row["is_active"] = False
    return state


def load_receipt(root, baseline):
    path = root / RECEIPT
    if not path.exists():
        if path.is_symlink():
            raise ValueError("Receipt path is a symlink.")
        return None
    raw = read_local(root, RECEIPT, limit=1024 * 1024)
    try:
        token = json.loads(raw.decode("utf-8"))["signed_receipt"]
        payload = signing.loads(token, salt=SALT, serializer=signing.JSONSerializer)
    except (ValueError, TypeError, KeyError, signing.BadSignature) as exc:
        raise ValueError("Retirement receipt is malformed or its signature is invalid.") from exc
    expected = {
        "version": 1, "canonical_id": KEEP, "retired_id": RETIRE,
        "baseline_sha256": EXPECTED_BASELINE_SHA256,
        "database_binding": database_binding(), "after_state_sha256": digest(expected_after(baseline)),
    }
    if not isinstance(payload, dict) or any(payload.get(key) != value for key, value in expected.items()) or payload.get("phase") not in ("prepared", "applied"):
        raise ValueError("Retirement receipt has the wrong database, course, baseline or expected state.")
    return payload


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise ValueError("Report/receipt path is a symlink.")
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as stream:
            os.chmod(temporary, 0o600)
            stream.write(json.dumps(value, indent=2, default=str).encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def write_receipt(root, payload):
    token = signing.dumps(payload, salt=SALT, serializer=signing.JSONSerializer, compress=True)
    atomic_json(root / RECEIPT, {"signed_receipt": token})


@contextmanager
def command_lock(root):
    path = root / "logs/cardiff-met/mba-retirement.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.parent.is_symlink():
        raise ValueError("Retirement lock directory is a symlink.")
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError("Another retirement run or a stale retirement lock exists. Check the earlier run before removing its lock file.") from exc
    try:
        os.write(descriptor, str(os.getpid()).encode())
        yield
    finally:
        os.close(descriptor)
        path.unlink()


def files_review(root, baseline):
    imports = importer_checks(root, baseline)
    watched = {BASELINE_PATH, WRAPPER_PATH, *baseline["reviewed_ast_hashes"]}
    sources = {name: hashlib.sha256(read_local(root, name)).hexdigest() for name in sorted(watched)}
    return {"importers": imports, "sources": sources,
            "csv": csv_snapshot(root, decode), "project": scan_files(root)}


def files_unchanged(before, after):
    for key in ("importers", "sources", "csv"):
        if before[key] != after[key]:
            raise ValueError("CSV or reviewed source files changed during the retirement check.")
    for key in ("exact_course_id_hits", "possible_importers_or_dataset_readers", "omitted_paths"):
        if before["project"][key] != after["project"][key]:
            raise ValueError("Project references changed during the retirement check.")


def db_review():
    if settings.SESSION_ENGINE != "django.contrib.sessions.backends.db" or settings.SESSION_SERIALIZER != "django.contrib.sessions.serializers.JSONSerializer":
        raise ValueError("Only the reviewed database-backed JSON sessions are supported.")
    with connection.execute_wrapper(readonly):
        if Session._meta.db_table not in connection.introspection.table_names():
            raise ValueError("Database session table is missing.")
        pair = inspect_pair()
        targets = targets_for(pair)
        extra = database_review(targets)
        sessions = review_sessions(
            Session.objects.using(connection.alias).values_list("session_data", "expire_date").iterator(chunk_size=200),
            targets, timezone.now(), SessionStore().key_salt,
        )
    return pair, extra, sessions


def reviewed_state(pair, extra, sessions, files, baseline, receipt):
    working = copy.deepcopy(pair)
    by_id = {row["course_id"]: row for row in working["course_rows"]}
    retired = by_id[RETIRE]["is_active"] is False
    if retired:
        if not receipt:
            raise ValueError("Duplicate is already inactive without this command's valid signed receipt; review its history.")
        if financial_state(pair) != expected_after(baseline):
            raise ValueError("Retired course, canonical row, tuition history or references drifted from the receipt state.")
        # The original identity helper requires both rows active. Only this one
        # owned inactive flag is normalised for repeat reference validation.
        by_id[RETIRE]["is_active"] = True
        working["baseline_mba_identity_matches"] = True
        working["provisional_canonical_candidate"] = KEEP
    elif receipt and receipt["phase"] == "applied":
        raise ValueError("Previously retired duplicate is active again; automatic re-retirement is blocked.")
    blockers = blockers_for(working, extra, sessions, files["csv"], files["project"], files["importers"], baseline)
    if blockers:
        raise ValueError("Retirement blocked: " + ", ".join(sorted(set(blockers))))
    return "already_retired" if retired else "preview"


@contextmanager
def serializable_transaction():
    if connection.in_atomic_block or not connection.get_autocommit():
        raise ValueError("Apply must start outside an existing transaction.")
    previous = None
    if connection.vendor == "mysql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE'")
            unsupported = [name for name, engine in cursor.fetchall() if str(engine).upper() != "INNODB"]
            if unsupported:
                raise ValueError("Apply requires transactional InnoDB tables: " + ", ".join(unsupported))
            cursor.execute("SELECT @@SESSION.transaction_isolation")
            previous = str(cursor.fetchone()[0]).upper().replace("-", " ")
            if previous not in {"READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"}:
                raise ValueError("Unrecognised MySQL session isolation setting.")
            cursor.execute("SET SESSION TRANSACTION ISOLATION LEVEL SERIALIZABLE")
    elif connection.vendor != "sqlite":
        raise ValueError("This retirement has been prepared for MySQL/InnoDB and SQLite only.")
    try:
        with transaction.atomic(durable=True):
            yield
    finally:
        if previous is not None:
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SET SESSION TRANSACTION ISOLATION LEVEL " + previous)
            except DatabaseError:
                # Do not return a connection with an unconfirmed session setting
                # to a caller, or hide a successfully committed retirement.
                connection.close()


def lock_pair():
    with connection.execute_wrapper(readonly):
        if connection.vendor == "mysql":
            with connection.cursor() as cursor:
                cursor.execute("SELECT @@transaction_isolation")
                if str(cursor.fetchone()[0]).upper() != "SERIALIZABLE":
                    raise ValueError("Serializable transaction isolation was not established.")
        list(Course.objects.using(connection.alias).select_for_update().filter(pk__in=[KEEP, RETIRE]).order_by("pk").values_list("pk", flat=True))
        list(Tuition.objects.using(connection.alias).select_for_update().filter(course_id__in=[KEEP, RETIRE]).order_by("pk").values_list("pk", flat=True))


def verify_importer_rejection():
    from app.management.commands.import_csv import Command as CSVCommand
    from app.topup_import_guard import database_lookup
    with connection.execute_wrapper(readonly):
        try:
            CSVCommand().reject_inactive_courses({RETIRE}, "retirement verification (no import)")
        except CommandError as exc:
            if RETIRE not in str(exc):
                raise ValueError("Main importer did not identify the retired duplicate.") from exc
        else:
            raise ValueError("Main importer failed to reject the inactive duplicate.")
        if (RETIRE, "inactive course") not in database_lookup([RETIRE]):
            raise ValueError("Top-up/MRes guard failed to identify the inactive duplicate.")
        if Course.objects.using(connection.alias).filter(pk=RETIRE, is_active=True).exists():
            raise ValueError("Duplicate is still present in the active-course queryset.")
    return {"main_csv_guard_rejects_duplicate": True, "topup_guard_rejects_duplicate": True,
            "duplicate_absent_from_active_course_queryset": True, "bulk_imports_executed": False,
            "comparison_api_requests_performed": 0}
