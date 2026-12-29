"""Read-only reconciliation of TCD review queues against owned verified records."""

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from django.core.management.base import BaseCommand

from app.fee_models import TuitionSource
from app.models import Course


YEAR = "2027/28"
UNIVERSITY_ID = "IRL001"
OWNERS = {
    "UG": "tcd_ug_active_2027_28_guarded_preview",
    "PG": "tcd_pg_active_2027_28_guarded_import",
}
REVIEW_FILES = (
    Path("TCD_2027_28_course_page_review_pending.csv"),
    Path("TCD_remaining_94_route_review_20261228.csv"),
)


def normalized_url(value):
    return str(value or "").strip().rstrip("/").lower()


def normalized_level(value):
    value = str(value or "").strip().upper()
    return "PG" if value in {"PG", "PGT", "MRES"} else value


class Command(BaseCommand):
    help = "Reconcile TCD review CSV routes against verified owned tuition sources; read-only."

    def handle(self, *args, **options):
        csv_available = all(path.exists() for path in REVIEW_FILES)

        source_map = defaultdict(list)
        source_rows = Counter()
        verified_course_ids = defaultdict(set)
        all_tcd_sources = TuitionSource.objects.filter(
            academic_year=YEAR,
            tuition__residency="INTL",
            tuition__course__university__university_id=UNIVERSITY_ID,
        ).select_related("tuition", "tuition__course")

        for source in all_tcd_sources:
            course = source.tuition.course
            level = normalized_level(course.level)
            raw = source.raw_fees if isinstance(source.raw_fees, dict) else {}
            owner = OWNERS.get(level)
            if owner and raw.get("importer") == owner and raw.get("verified") is True:
                source_rows[level] += 1
                verified_course_ids[level].add(course.course_id)
                source_map[(level, normalized_url(course.course_url))].append({
                    "course_id": course.course_id,
                    "course_title": course.title,
                    "tuition_id": source.tuition_id,
                    "source_url": source.source_url,
                    "importer": raw.get("importer"),
                })

        review_results = []
        queue_totals = Counter()
        matched_totals = Counter()
        held_totals = Counter()
        seen = set()

        review_inputs = []
        if csv_available:
            for path in REVIEW_FILES:
                with path.open("r", encoding="utf-8-sig", newline="") as handle:
                    review_inputs.append((str(path), list(csv.DictReader(handle))))
            review_source = "review_csv_files"
        else:
            # The CSVs are useful for preserving the human review reason, but the
            # core reconciliation can still run without them by comparing the
            # active TCD course inventory to guarded verified source rows.
            db_rows = [
                {
                    "level": course.level,
                    "title": course.title,
                    "url": course.course_url,
                    "reason": "Active TCD course has no matching owned verified 2027/28 tuition source." if (normalized_level(course.level), normalized_url(course.course_url)) not in source_map else "",
                }
                for course in Course.objects.filter(
                    university__university_id=UNIVERSITY_ID,
                    is_active=True,
                    level__in=["UG", "PG", "PGT", "MRES"],
                ).order_by("level", "title", "course_id")
            ]
            review_inputs.append(("database_active_course_inventory", db_rows))
            review_source = "database_active_course_inventory_fallback"

        for source_name, rows in review_inputs:
            items = []
            file_counts = Counter()
            for row in rows:
                level = normalized_level(row.get("level"))
                url = normalized_url(row.get("course_url") or row.get("url"))
                if level not in OWNERS or not url:
                    continue
                key = (level, url)
                if key in seen:
                    continue
                seen.add(key)
                file_counts[level] += 1
                queue_totals[level] += 1
                title = row.get("course_title") or row.get("title") or ""
                matches = source_map.get(key, [])
                matched = bool(matches)
                if matched:
                    matched_totals[level] += 1
                decision = str(row.get("route_review_decision") or "").strip()
                reason = str(row.get("reason") or row.get("hold_reason") or "").strip()
                is_hold = decision.upper().startswith("HOLD") or "hold" in reason.lower()
                if is_hold:
                    held_totals[level] += 1
                items.append({
                    "level": level,
                    "title_in_review_file": title,
                    "course_url": row.get("course_url") or row.get("url"),
                    "matched_verified_source": matched,
                    "verified_matches": matches,
                    "review_decision": decision,
                    "hold_reason": row.get("hold_reason") or reason,
                    "page_review_reason": row.get("reason", ""),
                    "intake_2027": row.get("intake_2027", ""),
                    "deadline": row.get("deadline", ""),
                })
            review_results.append({"source": source_name, "route_counts": dict(file_counts), "items": items})

        report = {
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "university_id": UNIVERSITY_ID,
            "academic_year": YEAR,
            "database_changes": False,
            "review_source": review_source,
            "review_csvs_available": csv_available,
            "held_reason_limit": None if csv_available else "Review CSVs were unavailable; database-only fallback cannot recover documentary hold reasons.",
            "verified_source_rows_by_level": dict(source_rows),
            "verified_unique_course_ids_by_level": {level: len(ids) for level, ids in verified_course_ids.items()},
            "review_queue_unique_routes_by_level": dict(queue_totals),
            "queue_routes_already_matched_to_verified_records_by_level": dict(matched_totals),
            "queue_routes_not_matched_by_level": {level: queue_totals[level] - matched_totals[level] for level in OWNERS},
            "held_routes_in_review_queue_by_level": dict(held_totals),
            "review_files": review_results,
        }
        output_dir = Path("logs/tcd-review")
        output_dir.mkdir(parents=True, exist_ok=True)
        report_path = output_dir / ("verified-inventory-reconciliation-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        for level in ("UG", "PG"):
            self.stdout.write(
                f"{level}: {source_rows[level]} owned verified tuition-source rows across "
                f"{len(verified_course_ids[level])} unique courses; review queue {queue_totals[level]}, "
                f"already verified {matched_totals[level]}, unmatched {queue_totals[level] - matched_totals[level]}, "
                f"held {held_totals[level]}."
            )
        if not csv_available:
            self.stdout.write("Review CSVs were not found; reconciled active TCD course inventory directly against the database instead.")
        self.stdout.write("Read-only reconciliation; no database changes made.")
        self.stdout.write(f"Report: {report_path}")
