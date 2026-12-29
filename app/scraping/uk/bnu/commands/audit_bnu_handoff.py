"""Audit BNU's saved receipts and merge its review into the combined registers."""
import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.models import University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import save
from app.scraping.uk.bnu import handoff, handoff_cases, matched88 as evidence, pgt3_import
from app.scraping.uk.bnu.pgt12_import import load_plan, load_supply_item
from app.scraping.uk.bnu.pgt19_preview import load_review
from app.scraping.uk.bnu.pgt4_preview import AVIATION, load_review as load_pgt4_review
from app.scraping.uk.bnu.supply_chain_update import DUPLICATE, KEEPER, inspect_state, read_input


def compare(items, retired_course, today):
    factory = RequestFactory()
    path = "/api/compare-tuition/"
    endpoint = resolve(path)

    def request(course, basis):
        query = {"destination": "UK", "programme": course["level"], "subject": course["title"],
                 "comparison_basis": basis}
        req = factory.get(path, query)
        req.session = {}
        response = endpoint.func(req, *endpoint.args, **endpoint.kwargs)
        evidence.require(response.status_code == 200,
                         f"{course['course_id']}: comparison returned HTTP {response.status_code}.")
        return [row for row in json.loads(response.content)["results"]
                if row["course_id"] in (course["course_id"], DUPLICATE)]

    annual = []
    for item in items:
        cid = item["course_id"]
        after = item["after"]
        rows = request(after["course"], "annual")
        evidence.require(all(row["course_id"] != DUPLICATE for row in rows),
                         "The retired Supply Chain duplicate reached comparison.")
        evidence.require(len(rows) <= 1, f"{cid}: more than one annual row.")
        row = rows[0] if rows else {}
        source = after["source"]
        raw = source["raw_fees"]
        fee_evidence = raw["published_annual_tuition"]
        current = fee_evidence["reviewed_on"] <= today <= fee_evidence["review_until"]
        available = row.get("fee_available") is True
        if available:
            amount = Decimal(after["tuition"]["tuition_fee"])
            evidence.require(
                current and Decimal(str(row["tuition_fee"])) == Decimal(str(row["net_tuition"])) == amount
                and row["currency"] == "GBP" and row["scholarship"] == 0
                and row["tuition_deposit"] is None
                and row["academic_year"] == source["academic_year"]
                and row["comparison_period"] == "annual"
                and (row["intake_month"], row["intake_year"]) ==
                    (after["course"]["start_month"], after["course"]["start_year"])
                and row["eligibility_questions"] == {"scholarship": [], "deposit": []},
                f"{cid}: the annual quote differs from the retained receipt.",
            )
            if "comparison_scope" in raw:
                scope = raw["comparison_scope"]
                evidence.require(all(row[key] == scope[key] for key in scope),
                                 f"{cid}: comparison scope differs from the retained receipt.")
        else:
            evidence.require(all(row.get(key) is None for key in ("tuition_fee", "net_tuition")),
                             f"{cid}: comparison returned an amount outside a verified quote.")
        annual.append({"course_id": cid, "available": available, "evidence_current": current,
                       "matched_rows": len(rows), "response": row or None})

    aviation = next(item["after"]["course"] for item in items if item["course_id"] == AVIATION)
    total_rows = request(aviation, "programme_total")
    evidence.require(not any(row.get("fee_available") or any(
        row.get(key) is not None for key in ("tuition_fee", "net_tuition", "published_total")
    ) for row in total_rows), "Aviation returned an unverified programme total.")
    evidence.require(not request(retired_course, "annual"), "The retired Supply Chain duplicate reached comparison.")
    return {"annual": annual, "aviation_programme_total_check_passed": True,
            "retired_duplicate_absent": True, "comparison_api_calls": len(annual) + 2,
            "context": "Current Lagos date and no confirmed applicant award or deposit."}


def audit(root, snapshot, previous, folder, stamp):
    baseline, _, prior = load_plan(root)
    keeper = load_supply_item(root, baseline)
    later = pgt3_import.reviewed_items(root, baseline, prior)
    items = [*prior, keeper, *later]
    evidence.require(inspect_state(snapshot, baseline, prior, keeper) == "already_applied",
                     "The guarded Supply Chain update must be applied.")
    verified = {item["course_id"] for item in items}
    active = {row["course_id"] for row in snapshot["courses"] if row["is_active"]}
    inactive = {row["course_id"] for row in snapshot["courses"] if not row["is_active"]}
    sources = {row["tuition_id"]: row for row in snapshot["sources"]}
    evidence.require(len(snapshot["courses"]) == 205 and len(active) == 204
                     and len(verified) == len(items) == len(sources) == 16
                     and verified <= active and inactive == {DUPLICATE},
                     "Expected sixteen retained fee receipts, 188 active outstanding records and one retired duplicate.")
    for item in items:
        after = item["after"]
        actual = sources.get(after["tuition"]["id"], {})
        evidence.require(all(actual.get(key) == value for key, value in after["source"].items()),
                         f"{item['course_id']}: retained fee receipt differs.")
    view = read_input(root, "app/views.py")
    evidence.require(pgt3_import.view_patch(view) == view, "Install the September comparison hook first.")
    review = load_review(root)
    pgt4 = load_pgt4_review(root)
    cases, groups, provenance = handoff_cases.outstanding(root, snapshot, verified, review)
    evidence.require(len(cases) == 188 and {row["course_id"] for row in cases} == active - verified,
                     "The 188 outstanding cases do not match the audited inventory.")
    today = evidence.today_local().isoformat()
    retired_course = next(row for row in snapshot["courses"] if row["course_id"] == DUPLICATE)
    validation = compare(items, retired_course, today)
    next_school = University.objects.filter(country="UK").exclude(
        pk__in=set(previous["universities"]) | {handoff.UID}
    ).order_by("university_id").first()
    next_export = export_school(next_school.pk) if next_school else None
    report = {
        "university_id": handoff.UID, "university_name": snapshot["university"]["name"],
        "status": "reviewed_with_outstanding_cases", "run_date": today,
        "generated_at": stamp.isoformat(), "audit_timestamp": stamp.timestamp(),
        "audit_path": str(folder / "bnu-final-audit.json"),
        "database_changes": False, "sources_revalidated": False,
        "summary": {
            "total_course_records": 205, "active_courses": 204, "verified_international_fees": 16,
            "eligible_for_current_comparison": sum(row["available"] for row in validation["annual"]),
            "outstanding_active_fee_reviews": 188, "retired_duplicate_courses": 1,
        },
        "retained_fee_scopes": [
            {"course_id": item["course_id"], **item["after"]} for item in items
        ],
        "retired_duplicates": [{"duplicate_course_id": DUPLICATE, "canonical_course_id": KEEPER}],
        "outstanding_cases": cases, "outstanding_groups": groups, "assessment_provenance": provenance,
        "scholarship_page_questions": review["saved_scholarship_page_questions"],
        "display_messages": review["saved_future_display_messages"],
        "application_guide": pgt4["guide"], "funding_sources": pgt4["funding_sources"],
        "validation": validation,
        "next_university": {"id": next_school.pk, "name": next_school.name} if next_school else None,
    }
    return report, next_export


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


class Command(BaseCommand):
    help = "Audit BNU and optionally update the existing combined progress registers."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Update both combined registers.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR).resolve()
        base = root / "logs/scraping-progress"
        folder = None
        try:
            md = base / "university_scraping_progress_register.md"
            jp = base / "university_scraping_progress_register.json"
            handoff.require_clear(base)
            old_md = read_input(root, md.relative_to(root))
            old_json = read_input(root, jp.relative_to(root))
            previous = json.loads(old_json.decode("utf-8-sig"))
            evidence.require(isinstance(previous, dict) and isinstance(previous.get("universities"), dict),
                             "Malformed combined JSON register.")
            stamp = timezone.now()
            folder = base / ("bnu-handoff-" + stamp.strftime("%Y%m%dT%H%M%S%fZ"))
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                snapshot = export_school(handoff.UID)
                report, next_export = audit(root, snapshot, previous, folder, stamp)
                evidence.require(export_school(handoff.UID) == snapshot,
                                 "BNU data changed during audit. Rerun against a consistent snapshot.")
            report["register_update_requested"] = options["apply"]
            combined, merged = handoff.merge(previous, old_md.decode("utf-8"), report)
            proposed_md = merged.encode("utf-8")
            proposed_json = json_bytes(combined)
            for name, value in (
                ("bnu-final-audit.json", report),
                ("bnu-database-snapshot.json", snapshot),
                ("outstanding-188-reviews.json", report["outstanding_cases"]),
            ):
                save(folder / name, value)
            (folder / "bnu-final-audit.md").write_text(handoff.section(report) + "\n", encoding="utf-8")
            (folder / "proposed-progress-register.md").write_bytes(proposed_md)
            (folder / "proposed-progress-register.json").write_bytes(proposed_json)
            if next_export is not None:
                save(folder / "next-uk-university-export.json", next_export)
            handoff.require_clear(base)
            if options["apply"]:
                with connection.execute_wrapper(readonly):
                    evidence.require(export_school(handoff.UID) == snapshot,
                                     "BNU data changed before the register update.")
                handoff.write_registers(md, jp, old_md, old_json, proposed_md, proposed_json, folder)
                self.stdout.write("Both combined progress registers updated with BNU UK016.")
            else:
                evidence.require(md.read_bytes() == old_md and jp.read_bytes() == old_json,
                                 "The combined registers changed during preview.")
                self.stdout.write("BNU audit preview saved. Run with --apply to update the combined registers.")
            self.stdout.write("BNU reviewed with outstanding cases: 16 verified, 188 pending, 1 retired duplicate.")
            self.stdout.write(f"Compare Tuition checks: {report['validation']['comparison_api_calls']}.")
            self.stdout.write(f"Audit folder: {folder}")
            if report["next_university"]:
                school = report["next_university"]
                self.stdout.write(f"Next UK university: {school['id']} {school['name']}")
        except Exception as exc:
            suffix = f" Audit folder: {folder}" if folder and folder.exists() else ""
            raise CommandError(str(exc) + suffix) from exc
