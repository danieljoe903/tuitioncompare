"""Reconcile the 56 Brunel fee receipts and 50 holds before register handoff."""
import contextlib
import hashlib
import io
import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school, stable_state
from app.models import University
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bournemouth.handoff import write_registers
from app.scraping.uk.brunel import handoff, remaining55
from app.scraping.uk.brunel import import_clinical_msc_connector as connector
from app.scraping.uk.brunel import owned_clinical_msc as clinical

ASSESSMENT = Path("data/universities/uk/brunel/handoff/brunel_remaining_50_review.md")
ASSESSMENT_SHA = "d587fa45dad8d9fad783bd760b86893928087df3d81195815d4bbc84a24a1494"
TEST = Path("scripts/universities/uk/brunel/test_clinical_msc_import.py")
TEST_SHA = "1e18f5e2ad96a1f93cd8586b90e24c8493ab33f8398fb3b9741097882a9e5a28"
ASSESSMENT_DATE = date(2026, 11, 10)
RESOLVED = {"C_UK015_36", "C_UK015_46", "C_UK015_47", "C_UK015_72", "C_UK015_76"}


def pinned_text(root, path, checksum):
    path = root / path
    if path.is_symlink():
        raise ValueError(f"Expected an installed regular file: {path}")
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError(f"Reviewed file differs from the installed version: {path}")
    return raw.decode("utf-8")


def read_outstanding(root, held_ids, today):
    text = pinned_text(root, ASSESSMENT, ASSESSMENT_SHA)
    if today < ASSESSMENT_DATE:
        raise ValueError("The audit date is earlier than the outstanding assessment.")
    start = text.index("## Hold breakdown")
    end = text.index("## Record decisions")
    groups = dict(
        (group, int(count)) for group, count in re.findall(r"^\| ([^|]+?) \| (\d+) \|$", text[start:end], re.M)
    )
    decisions = re.findall(r"^\| `(C_[^`]+)` \| (.*?) \| (.*?) \|$", text[end:], re.M)
    prior = remaining55.load(root)
    prior_by_id = {row["course_id"]: row for row in prior["records"]}
    if (len(decisions) != 50 or {cid for cid, _, _ in decisions} != held_ids
            or set(prior_by_id) != held_ids | RESOLVED or sum(groups.values()) != 50):
        raise ValueError("The 50 reviewed hold IDs do not match the database and the prior review.")
    records = []
    for cid, title, reason in decisions:
        row = prior_by_id[cid]
        if title != row["stored"]["title"] or not reason:
            raise ValueError(f"Held record title or reason differs for {cid}.")
        records.append(dict(
            course_id=cid, stored_title=title, review_reason=reason,
            original_reason=row["original_reason"], prior_review_reason=row["reason"],
            prior_review_classification=row["classification"],
            reviewed_source_urls=[prior["sources"][key]["url"] for key in row["source_keys"]],
        ))
    return text, groups, records


def audited_fees(snapshot):
    courses = {row["course_id"]: row for row in snapshot["courses"]}
    tuitions = {row["id"]: row for row in snapshot["tuitions"]}
    fees = {}
    for source in snapshot["sources"]:
        tuition = tuitions[source["tuition_id"]]
        cid = tuition["course_id"]
        course = courses[cid]
        if (cid in fees or tuition["residency"] != "INTL" or tuition["currency"] != "GBP"
                or source["academic_year"] != "2027/28" or source["fee_basis"] != "tuition_year_1"
                or course["start_year"] != 2027 or course["start_month"] != "September"):
            raise ValueError(f"Unexpected or duplicate fee scope for {cid}.")
        fees[cid] = dict(
            course_id=cid, title=course["title"], start_year=course["start_year"],
            start_month=course["start_month"], duration=course["duration"],
            work_placement=course["work_placement"], amount=tuition["tuition_fee"],
            currency=tuition["currency"], academic_year=source["academic_year"],
            fee_basis=source["fee_basis"], source_url=source["source_url"],
            importer=source["raw_fees"]["importer"], evidence=source["raw_fees"]["evidence"],
        )
    if (len(snapshot["courses"]) != 106 or len(courses) != 106 or len(fees) != 56
            or len(snapshot["tuitions"]) != 212 or len(snapshot["tuition_update_audits"]) != 56
            or not all(row["is_active"] for row in courses.values()) or not RESOLVED <= fees.keys()):
        raise ValueError("Expected 106 active courses, 212 tuition rows and 56 linked fee receipts and audits.")
    return courses, fees


def run_checks(root, today, courses, fees):
    code = pinned_text(root, TEST, TEST_SHA)
    output = io.StringIO()
    namespace = {"__name__": "brunel_handoff_validation", "__file__": str(root / TEST)}
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        exec(compile(code, str(root / TEST), "exec", optimize=0), namespace)
    if namespace["calls"] != 72 or len(namespace["imported"]) != 2 or len(namespace["owned_ids"]) != 56:
        raise ValueError("Expected 72 installed comparison regression calls with both clinical MSc receipts.")
    current = []
    for cid, course in sorted(courses.items()):
        result = namespace["query"](course)
        fee = fees.get(cid)
        fresh = fee and (
            date.fromisoformat(fee["evidence"]["checked_on"]) <= today
            <= date.fromisoformat(fee["evidence"]["expires_on"])
        )
        if not fresh:
            namespace["held"](result)
            continue
        if (not result.get("fee_available") or not result.get("fee_verified")
                or result.get("academic_year") != fee["academic_year"]
                or result.get("fee_basis") != fee["fee_basis"]
                or Decimal(str(result["tuition_fee"])) != Decimal(fee["amount"])
                or result["net_tuition"] != result["tuition_fee"] or result["scholarship"] != 0
                or result["tuition_deposit"] is not None
                or result["eligibility_questions"] != {"scholarship": [], "deposit": []}):
            raise ValueError(f"Audit-date comparison scope failed for {cid}.")
        current.append(cid)
    checks = dict(receipt_date_api_calls=72, audit_date_api_calls=namespace["calls"] - 72)
    output.write(f"PASS: {checks['audit_date_api_calls']} audit-date comparison calls, {len(current)} annual quotes.\n")
    return current, checks, output.getvalue()


def audit(root, previous, folder, stamp):
    if not connector.connected(root):
        raise ValueError("The installed Brunel clinical MSc comparison hook is required.")
    before = stable_state()
    today = clinical.today_local()
    snapshot, clinical_ids = clinical.read_state(root, today)
    if clinical_ids != clinical.TUITION_IDS.keys():
        raise ValueError("Both clinical MSc fee receipts are required for the final audit.")
    courses, fees = audited_fees(snapshot)
    assessment, groups, records = read_outstanding(root, courses.keys() - fees.keys(), today)
    current, checks, log = run_checks(root, today, courses, fees)
    reviewed = set(previous["universities"]) | {handoff.UID}
    next_school = University.objects.filter(country="UK").exclude(pk__in=reviewed).order_by("university_id").first()
    next_export = export_school(next_school.pk) if next_school else None
    report = dict(
        university_id=handoff.UID, university_name=snapshot["university"]["name"],
        status="reviewed_with_outstanding_cases", generated_at=stamp.isoformat(),
        audit_timestamp=stamp.timestamp(), audit_path=str(folder / "brunel-final-audit.json"),
        run_date=today.isoformat(), assessment_date=ASSESSMENT_DATE.isoformat(),
        database_changes=False, sources_revalidated=False,
        summary=dict(active_courses=106, retained_fee_scopes=56, outstanding_active_reviews=50,
                     current_annual_quotes=len(current), retired_courses=0),
        retained_fee_scopes=[fees[cid] for cid in sorted(fees)], current_annual_quote_ids=current,
        outstanding_groups=groups, outstanding_cases=records, validation=checks,
        next_university=dict(id=next_school.pk, name=next_school.name) if next_school else None,
    )
    if stable_state() != before or export_school(handoff.UID) != snapshot or clinical.today_local() != today:
        raise ValueError("The database or audit date changed during the audit. Rerun the command.")
    return report, snapshot, assessment, next_export, log, before


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


class Command(BaseCommand):
    help = "Audit Brunel and optionally update both combined progress registers."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Update the combined Markdown and JSON registers.")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        base = root / "logs/scraping-progress"
        md = base / "university_scraping_progress_register.md"
        jp = base / "university_scraping_progress_register.json"
        folder = None
        try:
            if any(path.is_symlink() or not path.is_file() for path in (md, jp)):
                raise ValueError("Both existing combined registers must be regular files.")
            handoff.require_clear(base)
            old_md, old_json = md.read_bytes(), jp.read_bytes()
            old_text = old_md.decode("utf-8")
            previous = json.loads(old_json.decode("utf-8-sig"))
            stamp = timezone.now()
            folder = base / ("brunel-handoff-" + stamp.strftime("%Y%m%dT%H%M%S%fZ"))
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                report, snapshot, assessment, next_export, log, before = audit(root, previous, folder, stamp)
            report["register_update_requested"] = options["apply"]
            combined, merged = handoff.merge(previous, old_text, report)
            proposed_md, proposed_json = merged.encode("utf-8"), json_bytes(combined)
            folder.mkdir()
            (folder / "brunel-final-audit.json").write_bytes(json_bytes(report))
            (folder / "brunel-final-audit.md").write_text(handoff.section(report) + "\n", encoding="utf-8")
            (folder / "brunel-database-snapshot.json").write_bytes(json_bytes(snapshot))
            (folder / ASSESSMENT.name).write_text(assessment, encoding="utf-8")
            (folder / "api-validation.txt").write_text(log, encoding="utf-8")
            (folder / "proposed-progress-register.md").write_bytes(proposed_md)
            (folder / "proposed-progress-register.json").write_bytes(proposed_json)
            if next_export is not None:
                (folder / "next-uk-university-export.json").write_bytes(json_bytes(next_export))
            with connection.execute_wrapper(readonly):
                if stable_state() != before or clinical.today_local().isoformat() != report["run_date"]:
                    raise ValueError("The database or audit date changed before the register update.")
            handoff.require_clear(base)
            if options["apply"]:
                write_registers(md, jp, old_md, old_json, proposed_md, proposed_json, folder)
                self.stdout.write("Both combined progress registers updated.")
            else:
                if md.read_bytes() != old_md or jp.read_bytes() != old_json:
                    raise ValueError("The combined registers changed during the preview.")
                self.stdout.write("Preview saved in the audit folder.")
            self.stdout.write(
                f"106 active records, 56 verified fee scopes, 50 held. "
                f"{sum(report['validation'].values())} comparison API calls passed."
            )
            self.stdout.write(f"Audit folder: {folder}")
            if report["next_university"]:
                school = report["next_university"]
                self.stdout.write(f"Next UK university: {school['id']} {school['name']}")
        except Exception as exc:
            suffix = f" Audit folder: {folder}" if folder and folder.exists() else ""
            raise CommandError(str(exc) + suffix) from exc
