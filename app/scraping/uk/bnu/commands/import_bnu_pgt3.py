"""Preview, stage Compare Tuition, or apply three reviewed September BNU records."""
import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction
from django.test import RequestFactory
from django.urls import Resolver404, resolve
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.models import Course, Tuition, University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables, save
from app.scraping.uk.bnu import matched88 as evidence, pgt3_import as batch
from app.scraping.uk.bnu.commands.import_bnu_pgt12 import write_items
from app.scraping.uk.bnu.pgt12_import import load_plan, load_supply_item
from app.scraping.uk.bnu.pgt4_preview import AVIATION, load_review
from app.scraping.uk.bnu.supply_chain_update import inspect_state, read_input, write_atomic

VIEW = "app/views.py"


def read_state(baseline, prior_items, keeper):
    with connection.execute_wrapper(readonly):
        snapshot = export_school("UK016")
        evidence.require(inspect_state(snapshot, baseline, prior_items, keeper) == "already_applied",
                         "Complete the guarded April Supply Chain update first.")
    return "already_applied" if any(
        (row.get("raw_fees") or {}).get("importer") == batch.OWNER
        for row in snapshot["sources"]
    ) else "ready"


def verify_endpoint(items):
    """Exercise the installed comparison endpoint using the pending transaction's rows."""
    factory = RequestFactory()
    path = "/api/compare-tuition/"
    endpoint = resolve(path)
    checks = []
    with connection.execute_wrapper(readonly):
        for item in items:
            cid = item["course_id"]
            after = item["after"]
            source = after["source"]
            scope = source["raw_fees"]["comparison_scope"]
            query = {"destination": "UK", "programme": after["course"]["level"],
                     "subject": after["course"]["title"]}
            for basis in ("annual", "programme_total") if cid == AVIATION else ("annual",):
                request = factory.get(path, dict(query, comparison_basis=basis))
                request.session = {}
                response = endpoint.func(request, *endpoint.args, **endpoint.kwargs)
                evidence.require(response.status_code == 200,
                                 f"{cid}: comparison returned HTTP {response.status_code}.")
                matches = [row for row in json.loads(response.content)["results"]
                           if row["course_id"] == cid]
                if basis == "programme_total":
                    evidence.require(not any(row.get("fee_available") or row.get("tuition_fee") is not None
                                             or row.get("net_tuition") is not None
                                             or row.get("published_total") is not None for row in matches),
                                     f"{cid}: comparison returned an unverified programme total.")
                else:
                    evidence.require(len(matches) == 1 and matches[0].get("fee_available") is True,
                                     f"{cid}: the reviewed annual fee did not reach Compare Tuition.")
                    row = matches[0]
                    amount = Decimal(after["tuition"]["tuition_fee"])
                    evidence.require(
                        Decimal(str(row["tuition_fee"])) == Decimal(str(row["net_tuition"])) == amount
                        and row["fee_label"] == scope["fee_label"]
                        and row["comparison_period"] == "annual"
                        and row["academic_year"] == "2027/28"
                        and (row["intake_month"], row["intake_year"]) == ("September", 2027)
                        and all(row[key] == scope[key] for key in ("study_mode", "delivery", "duration_months"))
                        and row["tuition_deposit"] is None and row["published_total"] is None
                        and row["scholarship"] == 0
                        and row["eligibility_questions"] == {"scholarship": [], "deposit": []},
                        f"{cid}: comparison data differs from the reviewed annual fee and scope.",
                    )
                checks.append({"course_id": cid, "comparison_basis": basis, "status": "passed"})
    return checks


class Command(BaseCommand):
    help = "Guarded import of three reviewed BNU September 2027 postgraduate courses."

    def add_arguments(self, parser):
        action = parser.add_mutually_exclusive_group()
        action.add_argument("--stage", action="store_true", help="Back up and add the comparison hook.")
        action.add_argument("--apply", action="store_true", help="Write the three reviewed records.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        folder = root / "logs/bnu" / ("pgt3-import-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        path = folder / "reconciliation.json"
        report = {"university_id": "UK016", "database_changes": False, "changed_records": 0,
                  "csv_changes": False, "combined_register_changed": False}
        try:
            baseline, _, prior_items = load_plan(root)
            keeper = load_supply_item(root, baseline)
            items = batch.reviewed_items(root, baseline, prior_items)
            connection.ensure_connection()
            state = read_state(baseline, prior_items, keeper)
            raw = read_input(root, VIEW)
            updated = batch.view_patch(raw)
            staged = raw == updated
            report.update(state="preview" if state == "ready" else state, proposed_records=len(items),
                          items=items, comparison_hook_installed=staged, existing_receipts_verified=13)
            if options["stage"] and not staged:
                folder.mkdir(parents=True, exist_ok=True)
                backup = folder / "views.py.before"
                write_atomic(backup, raw)
                write_atomic(root / VIEW, updated, expected=raw)
                report.update(state="staged", comparison_hook_installed=True, comparison_backup=str(backup))
            if options["apply"] and state == "ready":
                evidence.require(staged, "Run with --stage before applying.")
                load_review(root, evidence.today_local())
                require_atomic_tables()
                with transaction.atomic(durable=True):
                    University.objects.select_for_update().get(pk="UK016")
                    list(Course.objects.select_for_update().filter(university_id="UK016").order_by("pk"))
                    list(Tuition.objects.select_for_update().filter(course__university_id="UK016").order_by("pk"))
                    evidence.require(read_state(baseline, prior_items, keeper) == "ready",
                                     "BNU data changed before apply. Rerun the command.")
                    evidence.require(read_input(root, VIEW) == raw, "The comparison hook changed before apply.")
                    load_review(root, evidence.today_local())
                    save(folder / "recovery-before.json", report)
                    write_items(items)
                    evidence.require(read_state(baseline, prior_items, keeper) == "already_applied",
                                     "The post-write fee verification failed.")
                    checks = verify_endpoint(items)
                    evidence.require(read_input(root, VIEW) == raw, "The comparison hook changed during apply.")
                report.update(state="applied", changed_records=len(items), database_changes=True,
                              comparison_checks=checks)
            elif state == "already_applied" and staged:
                review = load_review(root)
                today = evidence.today_local().isoformat()
                if review["reviewed_on"] <= today <= review["review_until"]:
                    report["comparison_checks"] = verify_endpoint(items)
                else:
                    report["comparison_checks_status"] = "evidence_refresh_required_for_current_display"
        except (OSError, ValueError, KeyError, TypeError, ArithmeticError, SyntaxError, DatabaseError, Resolver404) as exc:
            save(path, dict(report, state="blocked_or_rolled_back", error=str(exc)))
            raise CommandError(f"{exc} Report: {path}") from exc
        try:
            save(path, report)
        except OSError as exc:
            if report["database_changes"]:
                raise CommandError(f"Batch committed. Recovery: {folder / 'recovery-before.json'}") from exc
            raise
        self.stdout.write(f"BNU PGT3 {report['state']}: 3 reviewed, {report['changed_records']} changed.")
        self.stdout.write(f"Compare Tuition checks passed: {len(report.get('comparison_checks', []))}.")
        self.stdout.write(f"Report {path}")
