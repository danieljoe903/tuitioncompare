"""Read-only checks for one proposed MBA soft retirement."""
import ast
import csv
import hashlib
import io
import json
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

KEEP = "C_UK018_46"
RETIRE = "C_UK018_100"
BASELINE_PATH = "data/universities/uk/cardiff_met/mba-retirement-reference-baseline.json"
WRAPPER_PATH = "app/management/commands/import_topup.py"
EXPECTED_BASELINE_SHA256 = "903be31b7f8ace90b796e11dd722a79a3f42d3c6d66f8200c5f54320838a3d2a"
TOPUP_WRAPPER = '''def handle(self, *args, **kwargs):
    from app.topup_import_guard import guarded_inputs
    with guarded_inputs():
        return self._import_checked(*args, **kwargs)
'''
OWN_REFERENCE_PATHS = {
    'README-cardiff-met-ug7-eu-import.md',
    'app/management/commands/import_cardiff_met_september_ug7_eu.py',
    'app/scraping/uk/cardiff_met/commands/import_cardiff_met_september_ug7_eu.py',
    'app/scraping/uk/cardiff_met/commands/prepare_cardiff_met_september_ug7.py',
    'app/scraping/uk/cardiff_met/guarded7_access_review.py',
    'app/scraping/uk/cardiff_met/guarded7_eu_comparison.py',
    'app/scraping/uk/cardiff_met/guarded7_eu_import.py',
    'app/scraping/uk/cardiff_met/guarded7_eu_patch.py',
    'app/scraping/uk/cardiff_met/guarded7_eu_pricing.py',
    'data/universities/uk/cardiff_met/ug7-ucas-access-review-20261207.json',
    'scripts/universities/uk/cardiff_met/test_guarded7_eu_import.py',
    'scripts/universities/uk/cardiff_met/test_guarded7_eu_rules.py',

    "app/management/commands/prepare_cardiff_met_september_ug7.py",
    "app/scraping/uk/cardiff_met/guarded7_preparation.py",
    "app/scraping/uk/cardiff_met/commands/prepare_cardiff_met_september_ug7.py",
    "data/universities/uk/cardiff_met/guarded7-preparation-20261207.json",
    "scripts/universities/uk/cardiff_met/test_guarded7_preparation.py",
    "README-cardiff-met-september-ug7-preparation.md",

    "app/management/commands/review_cardiff_met_remaining168.py",
    'app/scraping/uk/cardiff_met/remaining168_review.py',
    'app/scraping/uk/cardiff_met/commands/review_cardiff_met_remaining168.py',
    'data/universities/uk/cardiff_met/remaining168-review-20261207.json',
    'scripts/universities/uk/cardiff_met/test_remaining168_review.py',
    'README-cardiff-met-remaining168.md',
    'reports/cardiff-met-remaining168-review.md',

    BASELINE_PATH,
    "app/scraping/uk/cardiff_met/mba_retirement_preview.py",
    "app/scraping/uk/cardiff_met/commands/preview_cardiff_met_mba_retirement.py",
    "README-cardiff-met-mba-retirement-preview.md",
    "scripts/universities/uk/cardiff_met/test_mba_retirement_preview.py",
    "scripts/universities/uk/cardiff_met/repair_mba_preview_csv_quotes.py",
    "app/scraping/uk/cardiff_met/mba_retirement.py",
    "app/scraping/uk/cardiff_met/commands/retire_cardiff_met_mba_duplicate.py",
    "scripts/universities/uk/cardiff_met/test_mba_retirement.py",
    "README-cardiff-met-mba-retirement.md",
}


def ast_hash(source):
    tree = ast.parse(source)
    return hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest()


def read_local(root, name, limit=16 * 1024 * 1024):
    root = Path(root).resolve()
    path = root / name
    if root not in path.resolve().parents or any(p.is_symlink() for p in (path, *path.parents) if p != root and root in p.parents):
        raise ValueError("Symlink or outside-project input requires review: " + name)
    if not path.is_file() or path.stat().st_size > limit:
        raise ValueError("Missing, nonregular or oversized review input: " + name)
    return path.read_bytes()


def importer_checks(root, baseline):
    results = []
    for name, expected in baseline["reviewed_ast_hashes"].items():
        blob = read_local(root, name)
        observed = ast_hash(blob.decode("utf-8-sig"))
        results.append({"path": name, "scope": "complete reviewed Python AST",
                        "ast_sha256": observed, "matched": observed == expected})
    # The supplied Top-up/MRes entry point is a guard wrapper around its worker.
    source = read_local(root, WRAPPER_PATH).decode("utf-8-sig")
    tree = ast.parse(source)
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
    valid = len(classes) == 1 and classes[0].name == "Command"
    valid = valid and ast.dump(ast.Module(body=classes[0].bases, type_ignores=[]), include_attributes=False) == ast.dump(ast.Module(body=[ast.Name(id="BaseCommand", ctx=ast.Load())], type_ignores=[]), include_attributes=False)
    valid = valid and not classes[0].decorator_list and not classes[0].keywords
    valid = valid and all(isinstance(node, (ast.Import, ast.ImportFrom, ast.ClassDef)) for node in tree.body)
    if valid:
        body = classes[0].body
        methods = [node for node in body if isinstance(node, ast.FunctionDef)]
        valid = {node.name for node in methods} == {"handle", "_import_checked"} and len(methods) == 2
        valid = valid and all(isinstance(node, ast.FunctionDef) or (
            isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "help"
            and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)
        ) for node in body)
        valid = valid and all(not node.decorator_list and not node.args.defaults and not node.args.kw_defaults for node in methods)
        if valid:
            handle = next(node for node in methods if node.name == "handle")
            valid = ast.dump(handle, include_attributes=False) == ast.dump(ast.parse(TOPUP_WRAPPER).body[0], include_attributes=False)
    results.append({"path": WRAPPER_PATH, "scope": "guarded handle and class/module entry-point structure",
                    "ast_sha256": ast_hash(source), "matched": bool(valid)})
    return results


def csv_snapshot(root, decode):
    files, hits, errors = [], [], []
    for folder in (root / "data", root / "static/data"):
        if folder.is_symlink():
            raise ValueError("CSV directory is a symlink: " + str(folder))
        for path in sorted(folder.glob("*.csv")):
            name = path.relative_to(root).as_posix()
            raw = read_local(root, name)
            files.append({"path": name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
            reader = csv.reader(io.StringIO(decode(raw), newline=""), strict=True)
            completed_records = 0
            try:
                for record, row in enumerate(reader, 1):
                    completed_records = record
                    found = sorted({KEEP, RETIRE} & {cell.strip() for cell in row})
                    if found:
                        hits.append({"path": name, "csv_record": record, "course_ids": found})
            except csv.Error as exc:
                errors.append({"path": name, "physical_line": reader.line_num,
                               "attempted_csv_record": completed_records + 1,
                               "reason": str(exc), "reference_scan_complete": False})
    return {"files": files, "matches": hits, "parse_errors": errors,
            "reference_scan_complete": not errors}


def normalized_rows(rows, money=False):
    result = []
    for row in rows:
        out = dict(row)
        for field in ("created_at", "updated_at"):
            if field in out:
                value = out[field]
                if value is not None:
                    if not isinstance(value, datetime):
                        value = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
                    out[field] = value.astimezone(timezone.utc).isoformat()
        if money:
            for field in ("tuition_fee", "scholarship", "tuition_deposit"):
                value = out.get(field)
                out[field] = str(Decimal(str(value)).normalize()) if value is not None else None
        result.append(out)
    return sorted(result, key=lambda row: str(row.get("course_id")) + "/" + str(row.get("id", "")))


def hit_counts(hits):
    return Counter((hit["path"], cid) for hit in hits for cid in hit["course_ids"])


def blockers_for(pair, extended, sessions, datasets, project, importers, baseline):
    blockers = []
    if datasets.get("parse_errors") or datasets.get("reference_scan_complete") is False:
        blockers.append("csv_parse_errors_require_review")
    expected = baseline["pair"]
    if normalized_rows(pair["course_rows"]) != normalized_rows(expected["course_rows"]):
        blockers.append("course_rows_changed_since_review")
    if normalized_rows(pair["tuition_rows"], True) != normalized_rows(expected["tuition_rows"], True):
        blockers.append("tuition_rows_changed_since_review")
    if pair["tuition_source_rows"] or pair["tuition_update_audit_rows"]:
        blockers.append("new_tuition_source_or_audit_requires_review")
    refs = pair["database_reference_review"]
    order = lambda value: json.dumps(value, sort_keys=True, default=str)
    if sorted(refs["links"], key=order) != sorted(expected["database_reference_review"]["links"], key=order):
        blockers.append("foreign_key_references_changed")
    if refs["unmapped_tables"]:
        blockers.append("unmapped_database_tables")
    if not pair["baseline_mba_identity_matches"] or pair["provisional_canonical_candidate"] != KEEP:
        blockers.append("canonical_identity_or_subject_mapping_changed")
    if extended["text_and_typed_json_hits"] or extended["generic_reference_hits"]:
        blockers.append("additional_database_references_require_review")
    if [x for x in extended["omissions"] if x.get("model") != "sessions.Session"]:
        blockers.append("database_reference_scan_incomplete")
    if not sessions["active_session_reference_check_passed"]:
        blockers.append("active_session_references_or_decode_gaps")
    if hit_counts(datasets["matches"]) != hit_counts(baseline["csv_reference_matches"]):
        blockers.append("csv_references_changed_since_review")
    if project["omitted_paths"]:
        blockers.append("project_reference_scan_incomplete")
    allowed = set(baseline["project_reference_paths"]) | OWN_REFERENCE_PATHS
    if any(hit["path"] not in allowed for hit in project["exact_course_id_hits"]):
        blockers.append("additional_project_references_require_review")
    readers = set(baseline["reader_candidate_paths"]) | OWN_REFERENCE_PATHS
    if any(hit["path"] not in readers for hit in project["possible_importers_or_dataset_readers"]):
        blockers.append("new_importer_or_dataset_reader_requires_review")
    if any(not item["matched"] for item in importers):
        blockers.append("reviewed_importer_or_reference_helper_changed")
    return blockers
