"""Run the configured weekly UK refresh scope."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timedelta, timezone


def acquire_lock(path):
    handle = path.open("a+b")
    handle.seek(0, 2)
    if not handle.tell():
        handle.write(b"0")
        handle.flush()
    handle.seek(0)
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def write_json(path, payload):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def resolve(root, value):
    path = Path(value)
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def run(config_path):
    config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    root = resolve(config_path.parent.parent, config.get("project_root", ".."))
    python = resolve(root, config.get("python_executable", ""))
    if not (root / "manage.py").is_file():
        raise ValueError(f"Project root does not contain manage.py: {root}")
    if not python.is_file():
        raise ValueError(f"Configured Python executable does not exist: {python}")
    ids = config.get("university_ids", [])
    expected = [f"UK{number:03d}" for number in range(1, 14)] + [
        f"UK{number:03d}" for number in range(15, 21)
    ]
    if ids != expected:
        raise ValueError("Scheduled scope must be UK001–UK013 and UK015–UK020; UK014 is temporarily paused.")
    paused = config.get("paused_university_ids", [])
    if paused != ["UK014"] or not config.get("pause_reasons", {}).get("UK014"):
        raise ValueError("UK014 must remain explicitly paused with a documented reason.")
    if config.get("database_writes") is not True or config.get("pending_records") != "watch_only":
        raise ValueError("Automatic database writes must be enabled; unresolved records must remain watch-only.")

    timeout = int(config.get("timeout_seconds", 10800))
    retention = int(config.get("log_retention_days", 180))
    if timeout < 1 or retention < 1:
        raise ValueError("Timeout and log retention must be positive.")
    logs = root / "logs" / "uk-database-refresh" / "runner"
    logs.mkdir(parents=True, exist_ok=True)
    lock = acquire_lock(logs / "runner.lock")
    if lock is None:
        print("Skipped: UK source refresh is already running.", flush=True)
        return 0
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(days=retention)
        for old in logs.glob("run-*.log"):
            if datetime.fromtimestamp(old.stat().st_mtime, timezone.utc) < cutoff:
                old.unlink()
        started = datetime.now(timezone.utc)
        stamp = started.strftime("%Y%m%dT%H%M%S%fZ")
        log_path = logs / f"run-{stamp}.log"
        status_path = logs / "last-status.json"
        status = {"started_at": started.isoformat(), "scope": ids, "paused_scope": paused,
                  "pause_reasons": config["pause_reasons"], "mode": "automatic_database_update",
                  "status": "running", "database_changes": None, "log_file": str(log_path)}
        write_json(status_path, status)
        command = [str(python), str(root / "manage.py"), "update_uk_database",
                   "--university-ids", ",".join(ids)]
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        try:
            with log_path.open("w", encoding="utf-8") as log:
                log.write("UK001–UK013, UK015–UK020 official-source automatic database refresh\n")
                log.write("Running: " + subprocess.list2cmdline(command) + "\n")
                log.flush()
                completed = subprocess.run(command, cwd=root, env=env, stdout=log,
                                           stderr=subprocess.STDOUT, timeout=timeout, check=False)
            code = completed.returncode
            updater_reports = sorted(
                (root / "logs" / "uk-database-refresh").glob("run-*.json"),
                key=lambda path: path.stat().st_mtime,
            )
            if code == 0 and updater_reports:
                try:
                    updater = json.loads(updater_reports[-1].read_text(encoding="utf-8"))
                    status["status"] = updater.get("status", "success")
                    status["database_changes"] = updater.get("database_changes")
                    status["updated_universities"] = [item["university_id"] for item in updater.get("updates", [])]
                    status["unsupported_universities"] = [item["university_id"] for item in updater.get("unsupported", [])]
                    status["pending_universities"] = [item["university_id"] for item in updater.get("pending", [])]
                    status["failed_adapters"] = updater.get("failed_adapters", [])
                    status["updater_report"] = str(updater_reports[-1])
                except (OSError, ValueError, TypeError):
                    status["status"] = "failed"
                    status["error"] = "Could not read the Django updater report."
                    code = 1
            else:
                status["status"] = "failed"
        except subprocess.TimeoutExpired:
            code = 124
            status["status"] = "timeout"
            with log_path.open("a", encoding="utf-8") as log:
                log.write("\nFAILED: source check exceeded the configured timeout.\n")
        status.update(exit_code=code, finished_at=datetime.now(timezone.utc).isoformat())
        write_json(status_path, status)
        print(f"{status['status']}: {log_path}", flush=True)
        return code
    finally:
        lock.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("uk_refresh_config.json"))
    args = parser.parse_args()
    try:
        return run(args.config.resolve())
    except Exception as exc:
        print(f"UK scheduler configuration error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
