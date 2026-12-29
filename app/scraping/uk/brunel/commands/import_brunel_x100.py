"""Preview or apply the exact September Primary PGCE X100 correction."""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from app.management.commands.import_bcu_january4 import protected
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables, save
from app.scraping.uk.brunel import import_x100_connector as connector, owned_x100 as x100
from app.scraping.uk.brunel import owned41, remaining55
from app.scraping.uk.brunel.commands import preview_brunel_x100 as preparation


def write_item(item):
    before, after = item["before"], item["after"]
    course_updates = {key: value for key, value in after["course"].items() if value != before["course"][key]}
    updated = Course.objects.filter(pk=x100.COURSE_ID, university_id="UK015").update(
        **course_updates, updated_at=timezone.now(),
    )
    x100.require(updated == 1, "Primary PGCE X100 course update lost its target.")
    tuition = after["tuition"]
    updated = Tuition.objects.filter(pk=x100.TUITION_ID, course_id=x100.COURSE_ID, residency="INTL").update(
        tuition_fee=tuition["tuition_fee"], currency=tuition["currency"],
        scholarship=0, scholarship_source_id=None, tuition_deposit=None,
    )
    x100.require(updated == 1, "Primary PGCE X100 international tuition update lost its target.")
    TuitionSource.objects.create(tuition_id=x100.TUITION_ID, **after["source"])
    TuitionUpdateAudit.objects.create(
        tuition_id=x100.TUITION_ID, course_identifier=x100.COURSE_ID, residency="INTL", before=before, after=after,
    )


def execute(root, folder, *, apply=False, accept_intake_change=False, accept_x100_mapping=False,
            fetch=preparation.sources.fetch_source):
    today = x100.today_local()
    plan = x100.load_plan(root)
    x100.require(connector.connected(root), "Install the Primary PGCE X100 import hooks first.")
    initial, state = x100.read_state(root, today)
    retained = len(initial["sources"])
    report = {
        **preparation.previous_guard(root, today),
        "state": state, "owner": x100.OWNER, "plan_sha256": x100.PLAN_SHA,
        "changed_records": 0, "proposed_records": 0, "retained_fee_scopes": retained,
        "pending_fee_reviews": 106 - retained, "database_changes": False, "combined_register_changed": False,
        "confirmed_applicant_awards_created": 0, "numeric_deposit_quotes_created": 0,
    }
    if state == "already_imported":
        return report

    x100.require(not apply or (accept_intake_change and accept_x100_mapping),
                   "Apply requires --accept-intake-change and --accept-x100-mapping.")
    prepared = preparation.preview(root, today, fetch)
    checks = prepared["source_checks"]
    report.update(source_checks=checks)
    save(folder / "reconciliation.json", report)
    x100.require(prepared["status"] == "preview_passed_approval_required",
                   "Primary PGCE X100 course and GOV.UK listing must both match live. See the source results.")
    proposal = prepared["documentary_proposal"]
    x100.require(
        prepared["course_capture_valid_through"] == plan["expires_on"] and plan["review_sha256"] == remaining55.REVIEW_SHA
        and owned41.without_time(proposal["before_course"]) == owned41.without_time(plan["before"]["course"])
        and owned41.norm_tuition(proposal["before_international_tuition"]) == owned41.norm_tuition(plan["before"]["tuition"])
        and owned41.without_time(proposal["proposed_course"]) == owned41.without_time(plan["proposed"]["course"])
        and owned41.norm_tuition(proposal["proposed_international_tuition"]) == owned41.norm_tuition(plan["proposed"]["tuition"])
        and proposal["route"] == plan["route"],
        "Preparation no longer matches the pinned Primary PGCE X100 proposal.",
    )
    evidence = {
        "checked_on": today.isoformat(),
        "expires_on": plan["expires_on"],
        "sources": {key: {"url": check["url"], "status": check["status"]} for key, check in checks.items()},
    }
    x100.require(x100.evidence_valid(plan, evidence, today, fresh=True), "Current Primary PGCE X100 evidence required.")
    x100.require(x100.read_state(root, today) == (initial, "ready"), "Brunel database changed during source checks.")
    item = {"course_id": x100.COURSE_ID, "before": plan["before"], "after": x100.after_state(plan, evidence)}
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
        today = x100.today_local()
        x100.require(x100.read_state(root, today) == (initial, "ready"), "Brunel database changed before apply.")
        x100.require(connector.connected(root) and x100.load_plan(root) == plan, "Primary PGCE X100 plan or hooks changed before apply.")
        x100.require(x100.evidence_valid(plan, evidence, today, fresh=True), "Primary PGCE X100 evidence expired before apply.")
        preparation.previous_guard(root, today)
        with connection.execute_wrapper(readonly):
            protected_before = protected({x100.COURSE_ID})
        save(folder / "recovery-before.json", {
            "owner": x100.OWNER, "plan_sha256": x100.PLAN_SHA, "state": "prepared_before_atomic_write",
            "initial_snapshot": initial, "items": [item], "protected_hashes": protected_before,
        })

        write_item(item)
        x100.require(x100.read_state(root, today)[1] == "already_imported", "Post-write Primary PGCE X100 reconciliation failed.")
        preparation.previous_guard(root, today)
        with connection.execute_wrapper(readonly):
            x100.require(protected({x100.COURSE_ID}) == protected_before, "Protected rows changed during Primary PGCE X100 import.")

    report.update(state="applied", changed_records=1, database_changes=True,
                  retained_fee_scopes=54, pending_fee_reviews=52)
    return report


class Command(BaseCommand):
    help = "Preview or apply the September 2027 international Primary PGCE X100 fee."

    def add_arguments(self, parser):
        for flag in ("apply", "accept-intake-change", "accept-x100-mapping"):
            parser.add_argument("--" + flag, action="store_true")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / "logs/brunel" / ("x100-import-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        folder.mkdir(parents=True)
        report = None
        try:
            connection.ensure_connection()
            report = execute(root, folder, apply=options["apply"], accept_intake_change=options["accept_intake_change"],
                             accept_x100_mapping=options["accept_x100_mapping"])
            save(folder / "reconciliation.json", report)
        except Exception as exc:
            if report and report["database_changes"]:
                raise CommandError(f"Import committed. Final report failed. Recovery snapshot {folder / 'recovery-before.json'}") from exc
            save(folder / "failure.json", {"state": "blocked_or_rolled_back", "error": str(exc), "database_changes": False})
            raise CommandError(f"{exc} Report folder {folder}") from exc

        self.stdout.write(
            f"Primary PGCE X100 {report['state']}. Proposed {report['proposed_records']}, changed {report['changed_records']}, "
            f"retained fees {report['retained_fee_scopes']}, pending {report['pending_fee_reviews']}."
        )
        self.stdout.write(f"Report {folder / 'reconciliation.json'}")
