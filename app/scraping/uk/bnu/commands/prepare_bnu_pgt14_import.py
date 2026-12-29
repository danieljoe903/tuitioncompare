"""Reconcile the BNU database and prepare the first same-month import batch."""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu.pgt14_preparation import load_portal_bindings, prepare
from app.scraping.uk.bnu.pgt19_preview import load_review


class Command(BaseCommand):
    help = "Prepare the reviewed BNU 2027 intake-year and annual tuition changes."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        try:
            review = load_review(root)
            bindings = load_portal_bindings(root)
            baseline = evidence.load(root)["baseline"]
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                snapshot = export_school("UK016")
                evidence.require(evidence.normalise(snapshot) == evidence.normalise(baseline),
                                 "The current BNU database differs from the reviewed export.")
                report = prepare(review, snapshot, bindings, evidence.today_local())
        except (ValueError, OSError, KeyError) as exc:
            raise CommandError(str(exc)) from exc

        folder = root / "logs/bnu" / (
            "pgt14-import-preparation-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ")
        )
        folder.mkdir(parents=True)
        path = folder / "reconciliation.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.stdout.write(
            f"BNU read-only preparation: {report['records_assessed']} assessed, "
            f"{report['prepared_for_review']} prepared for review, "
            f"{report['records_held_for_overlap']} held for the shared April option."
        )
        if report["source_recheck_required"]:
            self.stdout.write("Recheck the dated tuition and application evidence.")
        self.stdout.write(f"Report {path}")
