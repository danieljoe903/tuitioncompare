"""Exact state and reversible file staging for the BNU April Supply Chain pair."""
import csv
import hashlib
import io
import json
import os
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from app.scraping.uk.bnu import matched88 as evidence

KEEPER = "C_UK016_66"
DUPLICATE = "C_UK016_195"
PAIR = {KEEPER, DUPLICATE}
CSV_PATHS = tuple(f"data/{stem}.csv" for stem in ("courses", "tuition_fees"))
VIEW_PATH = "app/views.py"
STAGE_PATHS = (*CSV_PATHS, VIEW_PATH)
IMPORTER = "app/management/commands/import_csv.py"
IMPORTER_SHA = "78a0ec0bdc449b241f8cc00f827c4b172431717b7097712dba5aaad8bb4929d0"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_input(root, relative):
    path = root / relative
    evidence.require(path.is_file() and path.resolve() == path,
                     f"Expected a regular project file at {relative}.")
    return path.read_bytes()


def check_importer(root):
    raw = read_input(root, IMPORTER)
    evidence.require(digest(raw.replace(b"\r\n", b"\n")) == IMPORTER_SHA,
                     "The previously reviewed main CSV importer differs. Review its inactive-course preflight.")
    return digest(raw)


def inspect_state(snapshot, baseline, items, keeper):
    from app.scraping.uk.bnu.pgt12_import import inspect_batch

    original, = [row for row in baseline["courses"] if row["course_id"] == DUPLICATE]
    duplicate, = [row for row in snapshot["courses"] if row["course_id"] == DUPLICATE]
    if duplicate["is_active"]:
        evidence.require(inspect_batch(snapshot, baseline, items) == "already_imported",
                         "Expected the 12 already-imported BNU fee records.")
        return "ready"
    evidence.require(dict(duplicate, updated_at=original["updated_at"]) ==
                     dict(original, is_active=False), "The retired BNU row differs.")
    normal = deepcopy(snapshot)
    next(row for row in normal["courses"] if row["course_id"] == DUPLICATE).update(original)
    from app.scraping.uk.bnu import pgt3_import

    if any((row.get("raw_fees") or {}).get("importer") == pgt3_import.OWNER
           for row in snapshot["sources"]):
        from django.conf import settings

        later = pgt3_import.reviewed_items(Path(settings.BASE_DIR), baseline, items)
    else:
        later = []
    evidence.require(inspect_batch(normal, baseline, [*items, keeper, *later]) == "already_imported",
                     "The committed BNU fee and retirement ownership differs.")
    return "already_applied"


def require_current(keeper):
    fee = keeper["after"]["source"]["raw_fees"]["published_annual_tuition"]
    evidence.require(date.fromisoformat(fee["reviewed_on"]) <= evidence.today_local()
                     <= date.fromisoformat(fee["review_until"]),
                     "The reviewed BNU April evidence needs rechecking before staging or apply.")


def detach_rows(raw, relative):
    """Retain the original bytes for the header and every unrelated CSV record."""
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    lines = io.StringIO(raw.decode("utf-8-sig"), newline="").readlines()
    reader = csv.reader(lines)
    header = next(reader, [])
    required = {"course_id", "university_id" if relative == CSV_PATHS[0] else "residency"}
    evidence.require(required <= set(header) and len(set(header)) == len(header),
                     f"{relative}: unexpected CSV columns.")
    start = reader.line_num
    retained = lines[:start]
    removed = []
    for values in reader:
        end = reader.line_num
        row = dict(zip(header, values))
        cid = row.get("course_id", "")
        if cid.strip().upper() in PAIR:
            evidence.require(cid in PAIR and len(values) == len(header),
                             f"{relative}: malformed BNU row or unexpected ID spelling.")
            removed.append(row)
        else:
            retained.extend(lines[start:end])
        start = end
    if relative == CSV_PATHS[0]:
        evidence.require(sorted(row["course_id"] for row in removed) == sorted(PAIR)
                         and all(row["university_id"] == "UK016" for row in removed),
                         f"{relative}: expected one UK016 course row per reviewed ID.")
    else:
        evidence.require(sorted((row["course_id"], row["residency"]) for row in removed) ==
                         sorted((cid, residency) for cid in PAIR for residency in ("EU", "INTL")),
                         f"{relative}: expected one EU and one INTL tuition row per reviewed ID.")
    return bom + "".join(retained).encode("utf-8"), removed


def patch_view(raw):
    from app.scraping.uk.bnu.pgt12_public_comparison import (
        DISPLAY_BLOCK, SUPPLY_BLOCK, display_installed,
    )

    evidence.require(display_installed(raw), "Expected the installed BNU published tuition display.")
    ending = "\r\n" if b"\r\n" in raw else "\n"
    anchor = DISPLAY_BLOCK.replace("\n", ending).encode()
    block = SUPPLY_BLOCK.replace("\n", ending).encode()
    if raw.count(block + anchor) == 1:
        return raw
    evidence.require(b"BNU April Supply Chain ownership" not in raw and raw.count(anchor) == 1,
                     "The existing BNU comparison hook needs review.")
    updated = raw.replace(anchor, block + anchor, 1)
    compile(updated.decode("utf-8-sig"), VIEW_PATH, "exec")
    return updated


def write_atomic(path, data, expected=None):
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except OSError:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        if expected is not None:
            evidence.require(path.read_bytes() == expected, f"{path.name} changed during staging.")
            temp.chmod(path.stat().st_mode)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def stage_plan(root, folder):
    """Return byte-exact staging inputs and verify an existing journal if present."""
    journal_path = folder / "stage.json"
    journal = json.loads(journal_path.read_text(encoding="utf-8")) if journal_path.is_file() else None
    if journal is None:
        evidence.require(not folder.exists(), "Stage folder exists without a journal. Inspect it before retrying.")
    files = {}
    ledger = {}
    for relative in STAGE_PATHS:
        current = read_input(root, relative)
        backup = folder / (relative.rsplit("/", 1)[-1] + ".before")
        original = backup.read_bytes() if journal is not None else current
        if relative in CSV_PATHS:
            target, rows = detach_rows(original, relative)
        else:
            target, rows = patch_view(original), []
            if journal is not None and current not in (original, target):
                from app.scraping.uk.bnu.pgt3_import import view_patch

                if current == view_patch(target):
                    current = target
            evidence.require(target != original, "The comparison hook is installed without its stage journal.")
        ledger[relative] = {
            "before_sha256": digest(original), "after_sha256": digest(target),
            "backup": backup.name, "archived_rows": rows,
        }
        evidence.require(current in (original, target), f"{relative} changed outside the prepared stage.")
        files[relative] = (current, original, target)
    plan = {"owner": "bnu_april_supply_chain_v1", "importer_sha256": check_importer(root), "files": ledger}
    evidence.require(journal is None or journal == plan, "The staging journal or its backups differ.")
    return files, plan, journal is not None


def stage_files(root, folder, files, plan, existing, save):
    if not existing:
        folder.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=folder.parent) as work:
            pending = Path(work) / "stage"
            pending.mkdir()
            for relative, (_, original, _) in files.items():
                write_atomic(pending / plan["files"][relative]["backup"], original)
            save(pending / "stage.json", plan)
            pending.rename(folder)
    for relative, (current, _, target) in files.items():
        if current != target:
            write_atomic(root / relative, target, expected=current)
