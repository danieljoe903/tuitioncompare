"""Generate a read-only report for the two BNU April Supply Chain records."""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu.pgt14_preparation import load_portal_bindings
from app.scraping.uk.bnu.pgt19_preview import load_review
from app.scraping.uk.bnu.supply_chain_review import (
    build_report, csv_references, database_references, pair_records,
)


class Command(BaseCommand):
    help = "Review the two records sharing BNU's April 2027 Supply Chain application option."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        try:
            baseline = evidence.load(root)["baseline"]
            bindings = load_portal_bindings(root)
            review = load_review(root)
            today = evidence.today_local()
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                snapshot = export_school("UK016")
                records, targets = pair_records(snapshot)
                database = database_references(targets)
                files = csv_references(root, targets)
                evidence.require(pair_records(export_school("UK016"))[0] == records,
                                 "The pair changed during the reference scan.")
            report = build_report(snapshot, baseline, bindings, review, today, database, files)
            folder = root / "logs/bnu" / (
                "april-supply-chain-review-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ")
            )
            folder.mkdir(parents=True)
            path = folder / "reconciliation.json"
            path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except (OSError, ValueError, KeyError, DatabaseError) as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write("BNU April Supply Chain review: two records share portal option 80558.")
        self.stdout.write(f"Operational database reference findings: {len(report['operational_database_references'])}. "
                          f"CSV reference findings: {len(files['references'])}.")
        candidate = report["provisional_canonical_candidate"]
        if candidate:
            self.stdout.write(f"Provisional record to keep: {candidate}.")
        else:
            self.stdout.write("Review the report before choosing a record to keep.")
        self.stdout.write(f"Report {path}")
