"""Preview the reviewed BNU April and September tuition alternatives."""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu.pgt19_preview import build_preview, load_review


class Command(BaseCommand):
    help = "Preview BNU's 19 postgraduate records and 29 verified fee alternatives."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        try:
            review = load_review(root)
            baseline = evidence.load(root)["baseline"]
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                snapshot = export_school("UK016")
                evidence.require(evidence.normalise(snapshot) == evidence.normalise(baseline),
                                 "The current BNU database differs from the reviewed export.")
                report = build_preview(review, snapshot, evidence.today_local())
        except (ValueError, OSError, KeyError) as exc:
            raise CommandError(str(exc)) from exc

        folder = root / "logs/bnu" / (
            "pgt19-import-preview-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ")
        )
        folder.mkdir(parents=True)
        path = folder / "reconciliation.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.stdout.write(
            f"Read-only preview of {report['records_previewed']} records and "
            f"{report['fee_options_previewed']} April/September alternatives."
        )
        if report["source_recheck_required"]:
            self.stdout.write("Review dates have expired. Recheck the source evidence before preparing an import.")
        self.stdout.write(f"Report {path}")
