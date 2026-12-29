"""Check the matched BNU course routes without updating the database."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school, stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.brunel import owned_clinical_msc as brunel


def preview(root, *, fetch=evidence.fetch_source, use_reviewed=False):
    today = evidence.today_local()
    plan = evidence.load(root)
    with connection.execute_wrapper(readonly):
        before = stable_state()
        snapshot = export_school("UK016")
        if evidence.normalise(snapshot) != evidence.normalise(plan["baseline"]):
            raise ValueError("The BNU database scope differs from the reviewed 205-course export.")
        prior, clinical_ids = brunel.read_state(root, today)
        evidence.require(len(prior["sources"]) == 56 and len(clinical_ids) == 2,
                         "Expected the 56 retained Brunel receipts.")
    sources = list(plan["sources"].items())
    def check(item):
        key, source = item
        return key, evidence.check_source(source, today, fetch=fetch, use_reviewed=use_reviewed)
    with ThreadPoolExecutor(max_workers=4) as pool:
        checks = dict(pool.map(check, sources))
    report = evidence.assess(plan, checks, today)
    with connection.execute_wrapper(readonly):
        if stable_state() != before or export_school("UK016") != snapshot or evidence.today_local() != today:
            raise ValueError("Database or assessment date changed during preview. Run again on a consistent snapshot.")
        brunel.read_state(root, today)
    report.update(database_scope_matches_export=True, prior_brunel_fee_receipts_passed=56)
    return report


class Command(BaseCommand):
    help = "Read-only intake and application-window preview for BNU's 88 matched records."

    def add_arguments(self, parser):
        parser.add_argument("--use-reviewed-source-review", action="store_true",
                            help="Use dated captured evidence for network failures, HTTP 403 or HTTP 429.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / "logs/bnu" / ("matched88-preview-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        folder.mkdir(parents=True)
        try:
            connection.ensure_connection()
            report = preview(root, use_reviewed=options["use_reviewed_source_review"])
            (folder / "reconciliation.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except Exception as exc:
            (folder / "failure.json").write_text(json.dumps({"error": str(exc), "database_changes": False}), encoding="utf-8")
            raise CommandError(f"{exc} Report folder {folder}") from exc
        summary = {key: value for key, value in report.items() if key not in {"records", "source_checks"}}
        self.stdout.write(json.dumps(summary, ensure_ascii=False, indent=2))
        self.stdout.write(f"Report {folder / 'reconciliation.json'}")
