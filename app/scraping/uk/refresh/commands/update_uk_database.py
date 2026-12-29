"""Automatically refresh UK university facts for which live adapters exist.

Each university is isolated in its own database transaction. A failed or
unsupported adapter is reported as pending, without undoing another
university's successful refresh.
"""

import json
from importlib import import_module
from importlib.util import find_spec
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.fee_models import TuitionSource
from app.models import ScholarshipRefreshAudit
from app.scraping.uk.refresh.scholarship_refresh import apply_snapshot


# Only add an institution after its scraper fetches current official data,
# validates course identity and academic year, and applies atomically.
LIVE_ADAPTERS = {}

# These adapters live beside their university-specific scraping work. They use
# the shared exact-match extractor, while keeping identity and provenance local
# to each university folder. UK016 was missing a folder, so its adapter lives
# in the newly added buckinghamshire_new package.
FOLDER_ADAPTERS = {
    "UK001": "app.scraping.uk.abertay.refresh_adapter",
    "UK002": "app.scraping.uk.aberystwyth.refresh_adapter",
    "UK003": "app.scraping.uk.aru.refresh_adapter",
    "UK004": "app.scraping.uk.arden.refresh_adapter",
    "UK005": "app.scraping.uk.aub.refresh_adapter",
    "UK006": "app.scraping.uk.aup.refresh_adapter",
    "UK007": "app.scraping.uk.aston.refresh_adapter",
    "UK008": "app.scraping.uk.bangor.refresh_adapter",
    "UK009": "app.scraping.uk.bath_spa.refresh_adapter",
    "UK010": "app.scraping.uk.bimm.refresh_adapter",
    "UK011": "app.scraping.uk.birkbeck.refresh_adapter",
    "UK012": "app.scraping.uk.bcu.refresh_adapter",
    "UK013": "app.scraping.uk.newman.refresh_adapter",
    "UK014": "app.scraping.uk.bournemouth.refresh_adapter",
    "UK015": "app.scraping.uk.brunel.refresh_adapter",
    "UK016": "app.scraping.uk.buckinghamshire_new.refresh_adapter",
    "UK017": "app.scraping.uk.cccu.refresh_adapter",
    "UK018": "app.scraping.uk.cardiff_met.refresh_adapter",
    "UK019": "app.scraping.uk.cardiff_university.refresh_adapter",
    "UK020": "app.scraping.uk.city_st_georges.refresh_adapter",
}

EXPECTED_UK_IDS = tuple(f"UK{number:03d}" for number in range(1, 21))

SCHOLARSHIP_ADAPTERS = {
    "UK001": "app.scraping.uk.abertay.scholarship_refresh_adapter",
}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def refresh_scholarships(university_id):
    """Refresh year-specific scholarship data through a local adapter.

    Scholarship failures are isolated from fee/duration refreshes. If the
    exact award year or a university-specific parser is unavailable, report
    pending and leave stored scholarship deductions untouched.
    """
    adapter_path = SCHOLARSHIP_ADAPTERS.get(university_id)
    if adapter_path is None:
        course_adapter = FOLDER_ADAPTERS.get(university_id)
        if course_adapter:
            adapter_path = course_adapter.rsplit(".", 1)[0] + ".scholarship_refresh_adapter"
    if not adapter_path or find_spec(adapter_path) is None:
        return {
            "university_id": university_id,
            "status": "pending",
            "updated": [],
            "pending": [{"reason": "No university-specific scholarship source adapter is connected."}],
        }

    years = sorted(set(TuitionSource.objects.filter(
        tuition__course__university_id=university_id,
    ).exclude(academic_year="").values_list("academic_year", flat=True)))
    if not years:
        return {
            "university_id": university_id,
            "status": "pending",
            "updated": [],
            "pending": [{"reason": "No verified tuition source year is available to scope scholarship offers."}],
        }

    adapter = import_module(adapter_path)
    if getattr(adapter, "UNIVERSITY_ID", None) != university_id:
        return {
            "university_id": university_id,
            "status": "pending",
            "updated": [],
            "pending": [{"reason": "Scholarship adapter university identifier mismatch."}],
        }

    results = []
    for academic_year in years:
        try:
            with transaction.atomic():
                snapshot = adapter.refresh(academic_year=academic_year)
                result = apply_snapshot(
                    snapshot,
                    expected_university_id=university_id,
                    expected_academic_year=academic_year,
                )
        except Exception as exc:
            ScholarshipRefreshAudit.objects.create(
                university_id=university_id,
                academic_year=academic_year,
                status="pending",
                details={"reason": f"{type(exc).__name__}: {exc}"},
            )
            results.append({
                "academic_year": academic_year,
                "status": "pending",
                "updated": [],
                "pending": [{"reason": f"{type(exc).__name__}: {exc}"}],
            })
        else:
            results.append(result)

    return {
        "university_id": university_id,
        "status": "partial" if any(item["pending"] for item in results) else "success",
        "updated": [
            change
            for item in results
            for change in item["updated"]
        ],
        "pending": [
            {"academic_year": item.get("academic_year"), **issue}
            for item in results
            for issue in item["pending"]
        ],
        "years": results,
    }


class Command(BaseCommand):
    help = "Scrape current official UK sources and automatically update supported database records."

    def add_arguments(self, parser):
        parser.add_argument("--university-ids", default="", help="Comma-separated UK001–UK020 subset.")

    def handle(self, *args, **options):
        requested = self.parse_ids(options["university_ids"])
        run_at = datetime.now(timezone.utc)
        report = {
            "run_at": run_at.isoformat(),
            "scope": requested,
            "mode": "automatic_database_update",
            "status": "running",
            "updates": [],
            "unsupported": [],
            "pending": [],
            "scholarship_refresh": [],
            "scholarship_pending": [],
            "database_changes": False,
            "pending_policy": (
                "universities without a live adapter, and records rejected by an "
                "adapter's exact identity/source checks, remain unchanged"
            ),
            "adapter_coverage": [],
        }
        report_dir = Path(settings.BASE_DIR) / "logs" / "uk-database-refresh"
        stamp = run_at.strftime("%Y%m%dT%H%M%SZ")
        report_path = report_dir / f"run-{stamp}.json"

        try:
            for university_id in requested:
                commands = LIVE_ADAPTERS.get(university_id)
                adapter_module = FOLDER_ADAPTERS.get(university_id)
                report["adapter_coverage"].append({
                    "university_id": university_id,
                    "adapter": adapter_module or "dedicated_live_workflow",
                    "registered": commands is not None or adapter_module is not None,
                })
                if commands is None and adapter_module is None:
                    item = {
                        "university_id": university_id,
                        "reason": "No current official-source auto-update adapter is implemented.",
                        "database_changed": False,
                    }
                    report["unsupported"].append(item)
                    report["pending"].append(item)
                    continue

                completed = []
                try:
                    # Fee/duration work is isolated per university. The
                    # scholarship refresh has its own transaction below so a
                    # scholarship-source failure cannot undo verified fees.
                    with transaction.atomic():
                        if commands is not None:
                            for command, kwargs in commands:
                                call_command(command, **kwargs)
                                completed.append(command)
                            adapter_result = {
                                "adapter": "dedicated_live_workflow",
                                "status": "success",
                                "database_changed": True,
                            }
                        else:
                            adapter = import_module(adapter_module)
                            if getattr(adapter, "UNIVERSITY_ID", None) != university_id:
                                raise CommandError("University adapter identity mismatch.")
                            adapter_result = adapter.refresh()
                            completed.append(adapter_module)
                except Exception as exc:
                    item = {
                        "university_id": university_id,
                        "commands_started": completed,
                        "reason": f"{type(exc).__name__}: {exc}",
                        "database_changed": False,
                    }
                    report["pending"].append(item)
                    report.setdefault("failed_adapters", []).append(item)
                    fee_update_index = None
                else:
                    report["updates"].append({
                        "university_id": university_id,
                        "commands": completed,
                        "database_changed": bool(
                            adapter_result.get("updated_tuition_rows")
                            or adapter_result.get("updated_durations")
                            or adapter_result.get("updated_intakes")
                            or adapter_result.get("updated_deposits")
                            or adapter_result.get("database_changed")
                        ),
                        "result": adapter_result,
                    })
                    fee_update_index = len(report["updates"]) - 1
                    if adapter_result.get("pending"):
                        pending_item = {
                            "university_id": university_id,
                            "reason": "Some fields or records could not be extracted unambiguously.",
                            "database_changed": report["updates"][fee_update_index]["database_changed"],
                            "records": adapter_result["pending"],
                        }
                        report["pending"].append(pending_item)

                scholarship_result = refresh_scholarships(university_id)
                report["scholarship_refresh"].append(scholarship_result)
                if scholarship_result.get("updated") and fee_update_index is not None:
                    report["updates"][fee_update_index]["database_changed"] = True
                if scholarship_result.get("pending"):
                    report["scholarship_pending"].append({
                        "university_id": university_id,
                        "reason": "Scholarship data could not be fully refreshed for one or more fee years.",
                        "issues": scholarship_result["pending"],
                    })

            report["database_changes"] = any(
                item["database_changed"] for item in report["updates"]
            ) or any(item.get("updated") for item in report["scholarship_refresh"])
            report["universities_changed"] = len({
                item["university_id"]
                for item in report["updates"]
                if item["database_changed"]
            } | {
                item["university_id"]
                for item in report["scholarship_refresh"]
                if item.get("updated")
            })
            report["status"] = (
                "success"
                if not report["pending"] and not report["scholarship_pending"]
                else "partial"
            )
        except Exception as exc:
            report["status"] = "failed"
            report["error"] = f"{type(exc).__name__}: {exc}"
            write_json(report_path, report)
            raise CommandError(
                f"Automatic UK refresh stopped after a run-level error: {exc}. "
                "Previously completed university transactions remain committed; "
                f"Report: {report_path}"
            ) from exc

        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        write_json(report_path, report)
        self.stdout.write(
            f"UK automatic refresh {report['status']}: "
            f"{report['universities_changed']} universities changed; "
            f"{len(report['pending'])} course/fee pending; "
            f"{len(report['scholarship_pending'])} scholarship pending "
            f"({len(report['unsupported'])} without live adapters)."
        )
        self.stdout.write(f"Report: {report_path}")
        for item in report["unsupported"]:
            self.stdout.write(f"{item['university_id']}: unchanged ({item['reason']})")
        for item in report.get("failed_adapters", []):
            self.stdout.write(f"{item['university_id']}: pending; rolled back ({item['reason']})")

    @staticmethod
    def parse_ids(value):
        if not value.strip():
            return [f"UK{number:03d}" for number in range(1, 21)]
        ids = [part.strip().upper() for part in value.split(",") if part.strip()]
        if len(ids) != len(set(ids)):
            raise CommandError("Duplicate university IDs in scope.")
        for university_id in ids:
            if university_id not in EXPECTED_UK_IDS:
                raise CommandError(f"Out-of-scope university ID: {university_id}; UK021+ are excluded.")
        return sorted(ids)
