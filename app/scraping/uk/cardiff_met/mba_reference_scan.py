"""Inspect local text and typed JSON references with explicit scan limits."""
import json
import os
import re

IDS = ("C_UK018_46", "C_UK018_100")
ID_PATTERN = re.compile(r"(?<![A-Za-z0-9_])(?:C_UK018_46|C_UK018_100)(?![A-Za-z0-9_])")
SKIP_DIRS = {".git", ".venv", "venv", "venv312", "node_modules", "__pycache__", "site-packages"}
EXTENSIONS = {".py", ".html", ".json", ".jsonl", ".csv", ".txt", ".js", ".ts", ".tsx",
              ".jsx", ".sql", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".xml", ".sh", ".ps1", ".bat"}
READER = re.compile(r"courses(?:_uk)?\.csv|tuition_fees(?:_uk)?\.csv|(?:Course|Tuition)\.objects|(?:csv\.(?:DictReader|reader)|read_csv)")

def exact_ids(value):
    if isinstance(value, (dict, list, tuple)):
        value = json.dumps(value, default=str)
    return sorted(set(ID_PATTERN.findall(str(value))))

def typed_ids(value, targets):
    """Numeric IDs count only when accompanied by an explicit model-specific key."""
    found = set()
    if isinstance(value, dict):
        for key, item in value.items():
            kind = {"tuition_id": "tuition", "source_id": "source",
                    "tuition_source_id": "source", "audit_id": "audit",
                    "tuition_update_audit_id": "audit"}.get(key)
            if kind and not isinstance(item, (dict, list, tuple, bool)):
                for cid, ids in targets.items():
                    if str(item) in {str(pk) for pk in ids[kind]}:
                        found.add(cid)
            found.update(typed_ids(item, targets))
    elif isinstance(value, (list, tuple)):
        for item in value:
            found.update(typed_ids(item, targets))
    return found

def scan_files(root):
    hits, readers, omitted = [], [], []
    scanned = 0
    total_bytes = 0
    def on_error(error):
        omitted.append({"path": str(error.filename), "reason": "directory_unreadable"})
    for folder, dirs, files in os.walk(root, followlinks=False, onerror=on_error):
        base = root / os.path.relpath(folder, root)
        kept = []
        for name in dirs:
            if name in SKIP_DIRS:
                continue
            path = base / name
            if path.is_symlink():
                omitted.append({"path": path.relative_to(root).as_posix(), "reason": "directory_symlink"})
            elif name not in {"logs", "backups", "backup"}:
                kept.append(name)
        dirs[:] = sorted(kept)
        for name in sorted(files):
            path = base / name
            if path.suffix.lower() not in EXTENSIONS:
                continue
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                omitted.append({"path": rel, "reason": "file_symlink"})
                continue
            try:
                size = path.stat().st_size
                if size > 16 * 1024 * 1024 or scanned >= 20000 or total_bytes + size > 512 * 1024 * 1024:
                    omitted.append({"path": rel, "reason": "scan_limit"})
                    continue
                blob = path.read_bytes()
                encoding = "utf-32" if blob.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")) else (
                    "utf-16" if blob.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
                text = blob.decode(encoding)
            except (OSError, UnicodeError) as exc:
                omitted.append({"path": rel, "reason": type(exc).__name__})
                continue
            scanned += 1
            total_bytes += size
            for line, content in enumerate(text.splitlines(), 1):
                ids = exact_ids(content)
                if ids:
                    hits.append({"path": rel, "line": line, "course_ids": ids})
                if path.suffix in {".py", ".js", ".ts", ".sql", ".sh", ".ps1", ".bat"} and READER.search(content):
                    readers.append({"path": rel, "line": line})
    return {"exact_course_id_hits": hits, "possible_importers_or_dataset_readers": readers,
            "omitted_paths": omitted, "scanned_files": scanned, "scanned_bytes": total_bytes,
            "scope": "Project text files excluding environments, dependencies, logs and backup directories",
            "external_systems_inspected": False}
