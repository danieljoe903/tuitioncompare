"""Preview or apply the exact September Design MA correction."""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from app.management.commands.import_bcu_january4 import protected
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables, save
from app.scraping.uk.brunel import import_design_ma_connector as connector, owned_design_ma as design
from app.scraping.uk.brunel import owned41, remaining55
from app.scraping.uk.brunel.commands import prepare_brunel_design_ma as preparation


def write_item(item):
    before, after = item["before"], item["after"]
    course_updates = {key: value for key, value in after["course"].items() if value != before["course"][key]}
    updated = Course.objects.filter(pk=design.COURSE_ID, university_id="UK015").update(
        **course_updates, updated_at=timezone.now(),
    )
    design.require(updated == 1, "Design MA course update lost its target.")
    tuition = after["tuition"]
    updated = Tuition.objects.filter(pk=design.TUITION_ID, course_id=design.COURSE_ID, residency="INTL").update(
        tuition_fee=tuition["tuition_fee"], currency=tuition["currency"],
        scholarship=0, scholarship_source_id=None, tuition_deposit=None,
    )
    design.require(updated == 1, "Design MA international tuition update lost its target.")
    TuitionSource.objects.create(tuition_id=design.TUITION_ID, **after["source"])
    TuitionUpdateAudit.objects.create(
        tuition_id=design.TUITION_ID, course_identifier=design.COURSE_ID, residency="INTL", before=before, after=after,
    )


def execute(root, folder, *, apply=False, accept_intake_change=False, accept_title_change=False,
            fetch=preparation.sources.fetch_source):
    today = design.today_local()
    plan = design.load_plan(root)
    design.require(connector.connected(root), "Install the Design MA import hooks first.")
    initial, state = design.read_state(root, today)
    retained = len(initial["sources"])
    report = {
        **preparation.previous_guard(root, today),
        "state": state, "owner": design.OWNER, "plan_sha256": design.PLAN_SHA,
        "changed_records": 0, "proposed_records": 0, "retained_fee_scopes": retained,
        "pending_fee_reviews": 106 - retained, "database_changes": False, "combined_register_changed": False,
        "confirmed_applicant_awards_created": 0, "numeric_deposit_quotes_created": 0,
    }
    if state == "already_imported":
        return report

    design.require(not apply or (accept_intake_change and accept_title_change),
                   "Apply requires --accept-intake-change and --accept-title-change.")
    prepared = preparation.prepare(root, today, fetch)
    checks = prepared["source_checks"]
    report.update(source_checks=checks)
    save(folder / "reconciliation.json", report)
    design.require(prepared["status"] == "guarded_preparation_complete_import_pending",
                   "Design MA course and portal must both match live. See the source results.")
    proposal = prepared["documentary_proposal"]
    design.require(
        prepared["capture_valid_through"] == plan["expires_on"] and plan["review_sha256"] == remaining55.REVIEW_SHA
        and owned41.without_time(proposal["before_course"]) == owned41.without_time(plan["before"]["course"])
        and owned41.norm_tuition(proposal["before_international_tuition"]) == owned41.norm_tuition(plan["before"]["tuition"])
        and owned41.without_time(proposal["proposed_course"]) == owned41.without_time(plan["proposed"]["course"])
        and proposal["option"] == plan["route"],
        "Preparation no longer matches the pinned Design MA proposal.",
    )
    evidence = {
        "checked_on": today.isoformat(),
        "expires_on": plan["expires_on"],
        "sources": {key: {"url": check["url"], "status": check["status"]} for key, check in checks.items()},
    }
    design.require(design.evidence_valid(plan, evidence, today, fresh=True), "Current Design MA evidence required.")
    design.require(design.read_state(root, today) == (initial, "ready"), "Brunel database changed during source checks.")
    item = {"course_id": design.COURSE_ID, "before": plan["before"], "after": design.after_state(plan, evidence)}
    report.update(state="preview", proposed_records=1, items=[item])
    save(folder / "reconciliation.json", report)
    if not apply:
        return report

    require_atomic_tables()
    with transaction.atomic(durable=True):
        University.objects.select_for_update().get(pk="UK015")
        list(Course.objects.select_for_update().filter(university_id="UK015").order_by("pk"))
        list(Tuition.objects.select_for_update().filter(course__university_id="UK015").order_by("pk"))
        list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id="UK015").order_by("pk"))
        list(TuitionUpdateAudit.objects.select_for_update().filter(tuition__course__university_id="UK015").order_by("pk"))
        today = design.today_local()
        design.require(design.read_state(root, today) == (initial, "ready"), "Brunel database changed before apply.")
        design.require(connector.connected(root) and design.load_plan(root) == plan, "Design MA plan or hooks changed before apply.")
        design.require(design.evidence_valid(plan, evidence, today, fresh=True), "Design MA evidence expired before apply.")
        preparation.previous_guard(root, today)
        with connection.execute_wrapper(readonly):
            protected_before = protected({design.COURSE_ID})
        save(folder / "recovery-before.json", {
            "owner": design.OWNER, "plan_sha256": design.PLAN_SHA, "state": "prepared_before_atomic_write",
            "initial_snapshot": initial, "items": [item], "protected_hashes": protected_before,
        })

        write_item(item)
        design.require(design.read_state(root, today)[1] == "already_imported", "Post-write Design MA reconciliation failed.")
        preparation.previous_guard(root, today)
        with connection.execute_wrapper(readonly):
            design.require(protected({design.COURSE_ID}) == protected_before, "Protected rows changed during Design MA import.")

    report.update(state="applied", changed_records=1, database_changes=True,
                  retained_fee_scopes=53, pending_fee_reviews=53)
    return report


class Command(BaseCommand):
    help = "Preview or apply the September 2027 international Design MA first-year fee."

    def add_arguments(self, parser):
        for flag in ("apply", "accept-intake-change", "accept-title-change"):
            parser.add_argument("--" + flag, action="store_true")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / "logs/brunel" / ("design-ma-import-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        folder.mkdir(parents=True)
        report = None
        try:
            connection.ensure_connection()
            report = execute(root, folder, apply=options["apply"], accept_intake_change=options["accept_intake_change"],
                             accept_title_change=options["accept_title_change"])
            save(folder / "reconciliation.json", report)
        except Exception as exc:
            if report and report["database_changes"]:
                raise CommandError(f"Import committed. Final report failed. Recovery snapshot {folder / 'recovery-before.json'}") from exc
            save(folder / "failure.json", {"state": "blocked_or_rolled_back", "error": str(exc), "database_changes": False})
            raise CommandError(f"{exc} Report folder {folder}") from exc

        self.stdout.write(
            f"Design MA {report['state']}. Proposed {report['proposed_records']}, changed {report['changed_records']}, "
            f"retained fees {report['retained_fee_scopes']}, pending {report['pending_fee_reviews']}."
        )
        self.stdout.write(f"Report {folder / 'reconciliation.json'}")
