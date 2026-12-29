"""Report exactly why UK courses pass or fail the public comparison catalogue."""

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.test import RequestFactory


DEFAULT_UNIVERSITIES = ("UK001", "UK011", "UK014", "UK015")


class Command(BaseCommand):
    help = "Audit comparison-page visibility for selected UK universities (read-only)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--university-ids",
            default=",".join(DEFAULT_UNIVERSITIES),
            help="Comma-separated UK IDs (default: UK001,UK011,UK014,UK015).",
        )
        parser.add_argument(
            "--output",
            help="Optional JSON report path. Defaults to logs/uk-database-refresh/.",
        )

    def handle(self, *args, **options):
        university_ids = tuple(
            item.strip().upper()
            for item in options["university_ids"].split(",")
            if item.strip()
        )
        if not university_ids:
            raise CommandError("Provide at least one university ID.")
        invalid = [uid for uid in university_ids if len(uid) != 5 or not uid.startswith("UK") or not uid[2:].isdigit()]
        if invalid:
            raise CommandError("Invalid UK university ID(s): " + ", ".join(invalid))

        from app.views import compare_tuition

        factory = RequestFactory()
        output_rows = []
        totals = Counter()
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

        for university_id in university_ids:
            request = factory.get(
                "/api/compare-tuition/",
                {
                    "destination": "UK",
                    "residence": "NG",
                    "fee_status": "international",
                    "browse_all_uk": "1",
                    "university_id": university_id,
                    "sort": "lowest",
                    "page": "1",
                },
            )
            response = compare_tuition(request, _diagnostic_mode=True)
            if response.status_code != 200:
                raise CommandError(
                    f"Comparison diagnostics failed for {university_id}: "
                    f"HTTP {response.status_code}: {response.content[:500].decode(errors='replace')}"
                )

            payload = json.loads(response.content.decode("utf-8"))
            rows = []
            for result in payload.get("results", []):
                row = {
                    "course_id": result.get("course_id"),
                    "course_title": result.get("course_title"),
                    "visibility": result.get("catalogue_visibility"),
                    "reason": result.get("catalogue_visibility_reason"),
                    "academic_year": result.get("academic_year"),
                    "start_year": result.get("start_year"),
                    "start_month": result.get("start_month"),
                    "tuition_fee": result.get("tuition_fee"),
                    "scholarship": result.get("scholarship"),
                    "net_tuition": result.get("net_tuition"),
                    "currency": result.get("currency"),
                    "fee_source_url": result.get("fee_source_url"),
                }
                rows.append(row)
                totals[f"{university_id}:{row['visibility']}"] += 1

            visible = sum(row["visibility"] == "displayable" for row in rows)
            blocked = len(rows) - visible
            reasons = Counter(
                row["reason"] for row in rows if row["visibility"] == "excluded"
            )
            self.stdout.write(
                f"{university_id}: displayable {visible}; excluded {blocked}; "
                f"evaluated {len(rows)}"
            )
            for reason, count in reasons.most_common():
                self.stdout.write(f"  {count} × {reason}")
            for row in rows:
                state = "PASS" if row["visibility"] == "displayable" else "BLOCKED"
                self.stdout.write(
                    f"  {state} | {row['course_id']} | {row['course_title']} | "
                    f"{row['academic_year'] or 'no year'} | {row['reason']}"
                )

            output_rows.append({
                "university_id": university_id,
                "displayable_count": visible,
                "excluded_count": blocked,
                "evaluated_count": len(rows),
                "reason_counts": dict(reasons),
                "courses": rows,
            })

        report = {
            "run_at": datetime.now(timezone.utc).isoformat(),
            "mode": "read_only_comparison_visibility_audit",
            "scope": list(university_ids),
            "database_changes": False,
            "results": output_rows,
        }
        if options.get("output"):
            path = Path(options["output"])
            if not path.is_absolute():
                path = Path(settings.BASE_DIR) / path
        else:
            path = (
                Path(settings.BASE_DIR)
                / "logs"
                / "uk-database-refresh"
                / f"comparison-visibility-{timestamp}.json"
            )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(f"Read-only report saved to: {path}")
