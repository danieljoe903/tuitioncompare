"""Preview/repair exactly three reviewed trailing backslashes; no Django imports."""
import argparse
import csv
import hashlib
import io
import json
import os
import stat
from datetime import datetime, timezone
from pathlib import Path

SPECS = (
    {"path": "data/courses.csv", "line": 9958,
     "original_sha256": "65cfc6de69a771bfe57cee0bfbb34714947d1d2fad5f9a25119c49d2bb42050f",
     "row": b'"C_UK056_200","UK056","FOUNDATION","Foundation Year in Science and Engineering (Whitechapel)","UG","2026","September","1 Year","Belfast Campus","BBB; IELTS 5.0 (5.0)","Preparatory year building STEM foundations for engineering or physics entry.","Maths for Sci, Physics Basics, Study Skills, Lab Skills","www.qub.ac.uk"'},
    {"path": "data/tuition_fees.csv", "line": 48252,
     "original_sha256": "aab729cb141cf3e38c3007304ddb01e9520f4c936aeb254fa2d12e1466eb46f0",
     "row": b'"TF_UK121_50_HOME","C_UK121_50","UK121","2026","HOME","9250.00","0.00","0.00","GBP"'},
    {"path": "data/tuition_fees_uk.csv", "line": 100,
     "original_sha256": "31bb69fe8eb2edde202813498fad4d10dfbb009ccb0335f73babddfdae7e84ee",
     "row": b'"TF_UK121_50_HOME","C_UK121_50","UK121","2026","HOME","9250.00","0.00","0.00","GBP"'},
)
MAX_BYTES = 16 * 1024 * 1024


def sha(data):
    return hashlib.sha256(data).hexdigest()


def plan_bytes(raw, spec):
    lines = raw.splitlines(keepends=True)
    index = spec["line"] - 1
    if index >= len(lines):
        raise ValueError(f"{spec['path']}: reviewed physical line is absent.")
    line = lines[index]
    ending = b"\r\n" if line.endswith(b"\r\n") else b"\n" if line.endswith(b"\n") else b""
    fixed = spec["row"] + ending
    bad = spec["row"] + b"\\" + ending
    if line == bad and sha(raw) == spec["original_sha256"]:
        lines[index] = fixed
        return b"".join(lines), "one_trailing_backslash"
    if line == fixed:
        lines[index] = bad
        if sha(b"".join(lines)) == spec["original_sha256"]:
            return raw, "already_repaired"
    raise ValueError(f"{spec['path']}: file hash or reviewed row changed. No guessed repair is permitted.")


def validate_csv(raw, name):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError as exc:
        raise ValueError(f"{name}: UTF-8 decoding failed.") from exc
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    records = 0
    try:
        for records, _ in enumerate(reader, 1):
            pass
    except csv.Error as exc:
        raise ValueError(f"{name}: corrected file still fails strict CSV parsing at physical line {reader.line_num}: {exc}") from exc
    return records


def read_local(root, name):
    path = root / name
    if root not in path.resolve().parents or any(p.is_symlink() for p in (path, *path.parents) if root in p.parents):
        raise ValueError("Symlink or outside-project path: " + name)
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Missing, nonregular or oversized CSV: " + name)
    return path.read_bytes()


def apply_plans(root, folder, plans):
    changed = [p for p in plans if p["before"] != p["after"]]
    # Back up and stage every planned file before replacing the first destination.
    for plan in changed:
        for subdir, payload in (("before", plan["before"]), ("staged", plan["after"])):
            path = folder / subdir / plan["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
        staged = folder / "staged" / plan["path"]
        staged.chmod(stat.S_IMODE((root / plan["path"]).stat().st_mode))
    for plan in plans:
        if read_local(root, plan["path"]) != plan["before"]:
            raise ValueError("CSV changed before apply: " + plan["path"])
    replaced = []
    try:
        for plan in changed:
            if read_local(root, plan["path"]) != plan["before"]:
                raise ValueError("CSV changed during apply: " + plan["path"])
            os.replace(folder / "staged" / plan["path"], root / plan["path"])
            replaced.append(plan)
        for plan in plans:
            if read_local(root, plan["path"]) != plan["after"]:
                raise ValueError("CSV changed during final verification: " + plan["path"])
    except Exception as exc:
        unresolved = []
        for plan in reversed(replaced):
            try:
                if read_local(root, plan["path"]) != plan["after"]:
                    unresolved.append(plan["path"])
                    continue
                recovery = folder / "recovery" / plan["path"]
                recovery.parent.mkdir(parents=True, exist_ok=True)
                with recovery.open("xb") as stream:
                    stream.write(plan["before"])
                    stream.flush()
                    os.fsync(stream.fileno())
                recovery.chmod(stat.S_IMODE((root / plan["path"]).stat().st_mode))
                os.replace(recovery, root / plan["path"])
            except (OSError, ValueError):
                unresolved.append(plan["path"])
        note = " Restored files replaced by this run." if not unresolved else " Concurrent changes prevented automatic recovery for: " + ", ".join(unresolved) + ". Review backup files."
        raise ValueError(str(exc) + note) from exc
    return len(changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Back up and apply only the reviewed one-byte edits.")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--self-test", action="store_true", help="Run offline fixtures instead of reading project data.")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    root = args.root.resolve()
    if not (root / "manage.py").is_file():
        parser.error("Run beside manage.py, or supply --root with that project folder.")
    folder = root / "logs/cardiff-met" / datetime.now(timezone.utc).strftime("csv-quote-repair-%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True)
    report = {"status": "checking", "database_changes": False, "retirements": 0,
              "changed_csv_files": 0, "files": [], "combined_register_changed": False}
    plans = []
    try:
        for spec in SPECS:
            raw = read_local(root, spec["path"])
            after, state = plan_bytes(raw, spec)
            records = validate_csv(after, spec["path"])
            plans.append({"path": spec["path"], "before": raw, "after": after})
            report["files"].append({"path": spec["path"], "physical_line": spec["line"],
                "state": state, "bytes_removed": len(raw) - len(after), "records_after": records,
                "before_sha256": sha(raw), "after_sha256": sha(after)})
        for plan in plans:
            if read_local(root, plan["path"]) != plan["before"]:
                raise ValueError("CSV changed during planning: " + plan["path"])
        report["proposed_csv_changes"] = sum(p["before"] != p["after"] for p in plans)
        if args.apply:
            report["changed_csv_files"] = apply_plans(root, folder, plans)
            report["status"] = "applied" if report["changed_csv_files"] else "already_repaired"
        else:
            report["status"] = "preview" if report["proposed_csv_changes"] else "already_repaired"
    except (OSError, ValueError) as exc:
        report.update(status="blocked", reason=str(exc))
        changed = []
        for plan in plans:
            try:
                if read_local(root, plan["path"]) != plan["before"]:
                    changed.append(plan["path"])
            except (OSError, ValueError):
                changed.append(plan["path"])
        report["files_different_or_unreadable_since_planning"] = changed
        report["recovery_review_required"] = bool(changed)
        report["changed_csv_files"] = None if changed else 0
        (folder / "reconciliation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        raise SystemExit(f"Repair blocked: {exc}\nReport: {folder / 'reconciliation.json'}") from exc
    (folder / "reconciliation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"CSV quote repair: {report['status']}. Proposed {report['proposed_csv_changes']}, changed {report['changed_csv_files']} files.")
    print("No database changes, imports or retirements.")
    print(f"Report: {folder / 'reconciliation.json'}")


def self_test():
    import tempfile
    from unittest import mock
    for reviewed in SPECS:
        assert len(reviewed["original_sha256"]) == 64
        before = reviewed["row"] + b"\\\n"
        fixture = dict(reviewed, line=1, original_sha256=sha(before))
        after, _ = plan_bytes(before, fixture)
        assert after == reviewed["row"] + b"\n"
        assert validate_csv(after, reviewed["path"]) == 1
    header = b'"course_id","amount"\n'
    for ending in (b"\n", b"\r\n"):
        body = b'"fixture","9250.00"'
        before = header.replace(b"\n", ending) + body + b"\\" + ending
        spec = {"path": "data/test.csv", "line": 2, "row": body, "original_sha256": sha(before)}
        after, state = plan_bytes(before, spec)
        assert state == "one_trailing_backslash" and len(before) - len(after) == 1
        assert after == header.replace(b"\n", ending) + body + ending
        assert validate_csv(after, spec["path"]) == 2
        assert plan_bytes(after, spec) == (after, "already_repaired")
        try:
            plan_bytes(before.replace(b"9250", b"9251"), spec)
        except ValueError:
            pass
        else:
            raise AssertionError("Financial drift must block")
    try:
        validate_csv(b'a,b\n"x"oops,y\n', "fixture.csv")
    except ValueError:
        pass
    else:
        raise AssertionError("Remaining malformed CSV must block")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        folder = root / "logs/fixture"
        plans = []
        for index in range(3):
            name = f"data/{index}.csv"
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_bytes(b"before")
            plans.append({"path": name, "before": b"before", "after": b"after"})
        replace = os.replace
        attempts = 0
        def fail_second(source, destination):
            nonlocal attempts
            attempts += 1
            if attempts == 2:
                raise OSError("simulated replacement failure")
            return replace(source, destination)
        try:
            with mock.patch.object(os, "replace", side_effect=fail_second):
                apply_plans(root, folder, plans)
        except ValueError:
            pass
        else:
            raise AssertionError("Replacement failure must abort")
        assert all((root / plan["path"]).read_bytes() == b"before" for plan in plans)
        assert apply_plans(root, root / "logs/success", plans) == 3
        assert all((root / plan["path"]).read_bytes() == b"after" for plan in plans)
    print("PASS: LF/CRLF exact one-byte changes, monetary drift rejection, repeat detection, strict CSV validation, backups and failed-write recovery.")


if __name__ == "__main__":
    main()
