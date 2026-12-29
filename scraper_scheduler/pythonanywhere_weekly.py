"""PythonAnywhere daily-task entry point for the configured UK refresh scope.

Schedule this script daily at 01:00 UTC in PythonAnywhere's Tasks tab. It uses
Africa/Lagos local time to skip every day except Monday. The refresh is then
launched with the same Python interpreter used to run this script.
"""

import fcntl
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo


PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOCAL_ZONE = ZoneInfo("Africa/Lagos")
CONFIG_PATH = PROJECT_ROOT / "scraper_scheduler" / "uk_refresh_config.json"
LOG_DIR = PROJECT_ROOT / "logs" / "uk-database-refresh" / "pythonanywhere"


def scheduled_scope():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
    university_ids = config.get("university_ids", [])
    expected = [f"UK{number:03d}" for number in range(1, 14)] + [
        f"UK{number:03d}" for number in range(15, 21)
    ]
    paused = config.get("paused_university_ids", [])
    reasons = config.get("pause_reasons", {})
    if university_ids != expected or paused != ["UK014"] or not reasons.get("UK014"):
        raise ValueError("Expected scheduled scope UK001–UK013 and UK015–UK020, with UK014 explicitly paused.")
    return university_ids, paused, reasons


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def main():
    try:
        university_ids, paused_ids, pause_reasons = scheduled_scope()
    except (OSError, ValueError, TypeError) as exc:
        print(f"UK scheduler configuration error: {exc}", file=sys.stderr)
        return 2
    local_now = datetime.now(LOCAL_ZONE)
    if local_now.weekday() != 0:
        print(f"Skipped: {local_now:%A} in {LOCAL_ZONE.key}; UK refresh runs on Monday only.")
        return 0

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    lock = (LOG_DIR / "runner.lock").open("a+b")
    try:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Skipped: a PythonAnywhere UK refresh is already running.")
            return 0

        started = datetime.now(timezone.utc)
        stamp = started.strftime("%Y%m%dT%H%M%S%fZ")
        log_path = LOG_DIR / f"run-{stamp}.log"
        status_path = LOG_DIR / "last-status.json"
        status = {
            "started_at": started.isoformat(),
            "scheduled_local_time": local_now.isoformat(),
            "timezone": LOCAL_ZONE.key,
            "scope": university_ids,
            "paused_scope": paused_ids,
            "pause_reasons": pause_reasons,
            "mode": "automatic_database_update",
            "status": "running",
            "log_file": str(log_path),
        }
        write_json(status_path, status)

        command = [
            sys.executable,
            str(PROJECT_ROOT / "manage.py"),
            "update_uk_database",
            "--university-ids",
            ",".join(university_ids),
        ]
        environment = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        with log_path.open("w", encoding="utf-8") as log:
            log.write("PythonAnywhere UK001-UK013, UK015-UK020 automatic database refresh\n")
            log.write("Started locally: " + local_now.isoformat() + "\n")
            log.write("Running: " + " ".join(command) + "\n")
            log.flush()
            result = subprocess.run(
                command,
                cwd=PROJECT_ROOT,
                env=environment,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            )

        finished = datetime.now(timezone.utc)
        updater_reports = sorted(
            (PROJECT_ROOT / "logs" / "uk-database-refresh").glob("run-*.json"),
            key=lambda path: path.stat().st_mtime,
        )
        updater_report = None
        for candidate in reversed(updater_reports):
            try:
                payload = json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if (
                payload.get("mode") == "automatic_database_update"
                and payload.get("scope") == university_ids
                and payload.get("run_at")
            ):
                try:
                    report_started = datetime.fromisoformat(payload["run_at"])
                except (TypeError, ValueError):
                    continue
                if report_started >= started.replace(microsecond=0):
                    updater_report = (candidate, payload)
                    break

        if result.returncode == 0 and updater_report:
            report_path, payload = updater_report
            status.update(
                status=payload.get("status", "failed"),
                database_changes=payload.get("database_changes"),
                updated_university_count=payload.get("universities_changed", 0),
                pending_course_fee_count=len(payload.get("pending", [])),
                pending_scholarship_count=len(payload.get("scholarship_pending", [])),
                unsupported_universities=[
                    item.get("university_id") for item in payload.get("unsupported", [])
                ],
                updater_report=str(report_path),
            )
            if status["status"] not in {"success", "partial"}:
                status["status"] = "failed"
        elif result.returncode == 0:
            status.update(status="failed", error="The matching Django refresh report was not found.")
        else:
            status["status"] = "failed"
        status.update(
            exit_code=result.returncode,
            finished_at=finished.isoformat(),
        )
        write_json(status_path, status)
        print(f"{status['status']}: {log_path}")
        return result.returncode
    finally:
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        lock.close()


if __name__ == "__main__":
    sys.exit(main())
