"""Preview or apply the approved September Brunel clinical MSc changes."""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from app.management.commands.import_bcu_january4 import protected
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables, save
from app.scraping.uk.brunel import import_clinical_msc_connector as connector
from app.scraping.uk.brunel import owned41, owned_clinical_msc as clinical, remaining55
from app.scraping.uk.brunel.commands import preview_brunel_clinical_msc as preparation


def write_item(item):
    cid = item["course_id"]
    tid = clinical.TUITION_IDS[cid]
    before, after = item["before"], item["after"]
    changes = {key: value for key, value in after["course"].items() if value != before["course"][key]}
    updated = Course.objects.filter(pk=cid, university_id="UK015").update(**changes, updated_at=timezone.now())
    clinical.require(updated == 1, f"{cid} course update lost its target.")
    updated = Tuition.objects.filter(pk=tid, course_id=cid, residency="INTL").update(
        tuition_fee=after["tuition"]["tuition_fee"], currency="GBP",
        scholarship=0, scholarship_source_id=None, tuition_deposit=None,
    )
    clinical.require(updated == 1, f"{cid} international tuition update lost its target.")
    TuitionSource.objects.create(tuition_id=tid, **after["source"])
    TuitionUpdateAudit.objects.create(
        tuition_id=tid, course_identifier=cid, residency="INTL", before=before, after=after,
    )


def check_proposal(plan, proposal, date_scope):
    clinical.require(
        date_scope["evidence_expires_on"] == plan["expires_on"] and plan["review_sha256"] == remaining55.REVIEW_SHA
        and owned41.without_time(proposal["before_course"]) == owned41.without_time(plan["before"]["course"])
        and owned41.norm_tuition(proposal["before_international_tuition"]) == owned41.norm_tuition(plan["before"]["tuition"])
        and owned41.without_time(proposal["proposed_course"]) == owned41.without_time(plan["proposed"]["course"])
        and owned41.norm_tuition(proposal["proposed_international_tuition"]) == owned41.norm_tuition(plan["proposed"]["tuition"])
        and proposal["route"] == plan["route"],
        f"{plan['course_id']} preview no longer matches the approved proposal.",
    )


def execute(root, folder, *, apply=False, accept_intake_changes=False, accept_course_changes=False,
            fetch=preparation.sources.fetch_source):
    today = clinical.today_local()
    plans = clinical.load_plans(root)
    clinical.require(connector.connected(root), "Install the clinical MSc import hooks first.")
    initial, imported = clinical.read_state(root, today)
    retained = len(initial["sources"])
    report = {
        **preparation.previous_guard(root, today),
        "state": "preview", "owner": clinical.OWNER, "plan_sha256": clinical.PLAN_SHA,
        "changed_records": 0, "proposed_records": 0, "blocked_records": 0,
        "retained_fee_scopes": retained, "pending_fee_reviews": 106 - retained,
        "database_changes": False, "combined_register_changed": False,
        "confirmed_applicant_awards_created": 0, "numeric_deposit_quotes_created": 0,
        "course_results": {cid: {"status": "already_imported"} for cid in sorted(imported)},
    }
    if imported == plans.keys():
        report["state"] = "already_imported"
        return report

    clinical.require(not apply or (accept_intake_changes and accept_course_changes),
                     "Apply requires --accept-intake-changes and --accept-course-changes.")
    review = remaining55.load(root)
    date_scope = remaining55.dated(review, today)
    items = []
    for cid, plan in plans.items():
        if cid in imported:
            continue
        proposal = preparation.proposal_for(cid, review, initial)
        check_proposal(plan, proposal, date_scope)
        checks = preparation.checks_for(root, review, proposal, date_scope["evidence_recheck_required"], fetch)
        passed = all(check["status"] == "matched" for check in checks.values())
        report["course_results"][cid] = {"status": "proposed" if passed else "blocked", "source_checks": checks}
        if passed:
            evidence = {
                "checked_on": today.isoformat(),
                "expires_on": plan["expires_on"],
                "sources": {key: {"url": check["url"], "status": check["status"]} for key, check in checks.items()},
            }
            clinical.require(clinical.evidence_valid(plan, evidence, today, fresh=True), f"{cid} needs current evidence.")
            items.append({"course_id": cid, "before": plan["before"], "after": clinical.after_state(plan, evidence)})
    clinical.require(clinical.read_state(root, today) == (initial, imported), "Brunel database changed during source checks.")
    report.update(proposed_records=len(items), blocked_records=len(plans) - len(imported) - len(items), items=items)
    if not items:
        report["state"] = "blocked"
    save(folder / "reconciliation.json", report)
    if not apply or not items:
        return report

    accepted = {item["course_id"] for item in items}
    require_atomic_tables()
    with transaction.atomic(durable=True):
        University.objects.select_for_update().get(pk="UK015")
        list(Course.objects.select_for_update().filter(university_id="UK015").order_by("pk"))
        list(Tuition.objects.select_for_update().filter(course__university_id="UK015").order_by("pk"))
        list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id="UK015").order_by("pk"))
        list(TuitionUpdateAudit.objects.select_for_update().filter(tuition__course__university_id="UK015").order_by("pk"))
        today = clinical.today_local()
        clinical.require(clinical.read_state(root, today) == (initial, imported), "Brunel database changed before apply.")
        clinical.require(connector.connected(root) and clinical.load_plans(root) == plans, "Clinical MSc plans or hooks changed before apply.")
        for item in items:
            evidence = item["after"]["source"]["raw_fees"]["evidence"]
            clinical.require(clinical.evidence_valid(plans[item["course_id"]], evidence, today, fresh=True),
                             f"{item['course_id']} evidence expired before apply.")
        preparation.previous_guard(root, today)
        with connection.execute_wrapper(readonly):
            protected_before = protected(accepted)
        save(folder / "recovery-before.json", {
            "owner": clinical.OWNER, "plan_sha256": clinical.PLAN_SHA, "state": "prepared_before_atomic_write",
            "initial_snapshot": initial, "items": items, "protected_hashes": protected_before,
        })

        for item in items:
            write_item(item)
        clinical.require(clinical.read_state(root, today)[1] == imported | accepted,
                         "Post-write clinical MSc reconciliation failed.")
        preparation.previous_guard(root, today)
        with connection.execute_wrapper(readonly):
            clinical.require(protected(accepted) == protected_before, "Protected rows changed during clinical MSc import.")

    for cid in accepted:
        report["course_results"][cid]["status"] = "applied"
    retained += len(items)
    report.update(state="applied", changed_records=len(items), database_changes=True,
                  retained_fee_scopes=retained, pending_fee_reviews=106 - retained)
    return report


class Command(BaseCommand):
    help = "Preview or apply the approved Brunel Occupational Therapy and Physiotherapy MSc changes."

    def add_arguments(self, parser):
        for flag in ("apply", "accept-intake-changes", "accept-course-changes"):
            parser.add_argument("--" + flag, action="store_true")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        folder = root / "logs/brunel" / ("clinical-msc-import-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ"))
        folder.mkdir(parents=True)
        report = None
        try:
            connection.ensure_connection()
            report = execute(root, folder, apply=options["apply"], accept_intake_changes=options["accept_intake_changes"],
                             accept_course_changes=options["accept_course_changes"])
            save(folder / "reconciliation.json", report)
        except Exception as exc:
            if report and report["database_changes"]:
                raise CommandError(f"Import committed. Final report failed. Recovery snapshot {folder / 'recovery-before.json'}") from exc
            save(folder / "failure.json", {"state": "blocked_or_rolled_back", "error": str(exc), "database_changes": False})
            raise CommandError(f"{exc} Report folder {folder}") from exc

        self.stdout.write(
            f"Clinical MSc {report['state']}. Proposed {report['proposed_records']}, blocked {report['blocked_records']}, "
            f"changed {report['changed_records']}, retained fees {report['retained_fee_scopes']}, pending {report['pending_fee_reviews']}."
        )
        for cid, result in report["course_results"].items():
            self.stdout.write(f"{cid} {result['status']}.")
        self.stdout.write(f"Report {folder / 'reconciliation.json'}")
