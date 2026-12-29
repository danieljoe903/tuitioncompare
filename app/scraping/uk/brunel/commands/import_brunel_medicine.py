"""Preview or apply the exact Medicine proposal in one transaction."""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from app.management.commands.import_bcu_january4 import protected
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables, save
from app.scraping.uk.brunel import import_medicine_connector, medicine_preparation as preparation, owned_medicine as medicine
from app.scraping.uk.brunel.commands.import_brunel_guarded10 import previous_guard


def write_item(item):
    before = item["before"]
    after = item["after"]
    course_updates = {
        key: value for key, value in after["course"].items()
        if value != before["course"][key]
    }
    updated = Course.objects.filter(pk=medicine.COURSE_ID, university_id="UK015").update(
        **course_updates, updated_at=timezone.now(),
    )
    medicine.require(updated == 1, "Medicine course update lost its target.")
    updated = Tuition.objects.filter(pk=medicine.TUITION_ID, course_id=medicine.COURSE_ID, residency="INTL").update(
        tuition_fee=after["tuition"]["tuition_fee"], tuition_deposit=None,
    )
    medicine.require(updated == 1, "Medicine international tuition update lost its target.")
    TuitionSource.objects.create(tuition_id=medicine.TUITION_ID, **after["source"])
    TuitionUpdateAudit.objects.create(
        tuition_id=medicine.TUITION_ID, course_identifier=medicine.COURSE_ID, residency="INTL",
        before=before, after=after,
    )


def execute(root, folder, *, apply=False, accept_intake_change=False, accept_course_details=False,
            use_reviewed=False, fetch=preparation.fetch_source):
    today = medicine.today_local()
    plan = medicine.load_plan(root)
    medicine.require(import_medicine_connector.connected(root), "Install the Medicine import hooks first.")
    initial, state = medicine.read_state(root, today)
    retained = len(initial["sources"])
    report = {
        "state": state, "owner": medicine.OWNER, "plan_sha256": medicine.PLAN_SHA,
        "changed_records": 0, "proposed_records": 0, "retained_fee_scopes": retained,
        "pending_fee_reviews": 106 - retained, "database_changes": False, "combined_register_changed": False,
        "confirmed_applicant_awards_created": 0, "numeric_deposit_quotes_created": 0,
        **previous_guard(root, today),
    }
    if state == "already_imported":
        return report

    medicine.require(not apply or accept_intake_change and accept_course_details,
                     "Apply requires --accept-intake-change and --accept-course-details.")
    medicine.require(preparation.load_plan(root) == plan, "Preparation no longer matches the pinned Medicine proposal.")
    checks = preparation.revalidate(root, plan, today, use_reviewed, fetch)
    prepared = preparation.report(plan, checks, today)
    report.update(source_checks=checks, source_status_counts=prepared["source_status_counts"])
    save(folder / "reconciliation.json", report)
    medicine.require(not prepared["evidence_recheck_required"], "Medicine source recheck required. See the source results.")
    evidence = medicine.source_stamp(plan, checks)
    medicine.require(medicine.evidence_valid(plan, evidence, today, fresh=True), "Current Medicine evidence required.")
    medicine.require(medicine.read_state(root, today) == (initial, "ready"), "Brunel database changed during source checks.")
    item = {"course_id": medicine.COURSE_ID, "before": plan["before"], "after": medicine.after_state(plan, evidence)}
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
        today = medicine.today_local()
        medicine.require(medicine.read_state(root, today) == (initial, "ready"), "Brunel database changed before apply.")
        medicine.require(import_medicine_connector.connected(root) and medicine.load_plan(root) == plan,
                         "Medicine plan or hooks changed before apply.")
        medicine.require(medicine.evidence_valid(plan, evidence, today, fresh=True), "Medicine evidence expired before apply.")
        previous_guard(root, today)
        with connection.execute_wrapper(readonly):
            protected_before = protected({medicine.COURSE_ID})
        save(folder / "recovery-before.json", {
            "owner": medicine.OWNER, "plan_sha256": medicine.PLAN_SHA, "state": "prepared_before_atomic_write",
            "initial_snapshot": initial, "items": [item], "protected_hashes": protected_before,
        })

        write_item(item)
        medicine.require(medicine.read_state(root, today)[1] == "already_imported", "Post-write Medicine reconciliation failed.")
        previous_guard(root, today)
        with connection.execute_wrapper(readonly):
            medicine.require(protected({medicine.COURSE_ID}) == protected_before, "Protected rows changed during Medicine import.")

    report.update(state="applied", changed_records=1, database_changes=True,
                  retained_fee_scopes=52, pending_fee_reviews=54)
    return report


class Command(BaseCommand):
    help = "Preview or apply the guarded September 2027 international Medicine MBBS first-year fee."

    def add_arguments(self, parser):
        for flag in ("apply", "accept-intake-change", "accept-course-details", "use-reviewed-source-review"):
            parser.add_argument("--" + flag, action="store_true")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / "logs/brunel" / ("medicine-import-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        folder.mkdir(parents=True)
        report = None
        try:
            connection.ensure_connection()
            report = execute(root, folder, apply=options["apply"],
                             accept_intake_change=options["accept_intake_change"],
                             accept_course_details=options["accept_course_details"],
                             use_reviewed=options["use_reviewed_source_review"])
            save(folder / "reconciliation.json", report)
        except Exception as exc:
            if report and report["database_changes"]:
                raise CommandError(f"Import committed. Final report failed. Recovery snapshot {folder / 'recovery-before.json'}") from exc
            save(folder / "failure.json", {"state": "blocked_or_rolled_back", "error": str(exc), "database_changes": False})
            raise CommandError(f"{exc} Report folder {folder}") from exc

        self.stdout.write(
            f"Medicine {report['state']}. Proposed {report['proposed_records']}, changed {report['changed_records']}, "
            f"retained fees {report['retained_fee_scopes']}, pending {report['pending_fee_reviews']}."
        )
        self.stdout.write(f"Report {folder / 'reconciliation.json'}")
