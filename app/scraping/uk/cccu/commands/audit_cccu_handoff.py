"""Reconcile CCCU's saved review and preview the combined progress registers."""

from collections import Counter
from datetime import timezone as utc_timezone
from hashlib import sha256
import json
from pathlib import Path
import re

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from app.management.commands.audit_birkbeck_handoff import export_school
from app.models import University
from app.scraping.uk.bnu.handoff import require_clear
from app.scraping.uk.bnu.matched88 import normalise
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only

UID = "UK017"
PLAN = Path("data/universities/uk/cccu/handoff.json")
PLAN_SHA = "e8b8f98d00d29be6f1722396090db691c0787169188763e8a84d025e051ebd5f"
START = "<!-- university-audit:UK017:final:start -->"
END = "<!-- university-audit:UK017:final:end -->"
REGISTER_NOTE = "CCCU reviewed with outstanding cases"


def load_plan(root):
    raw = (root / PLAN).read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != PLAN_SHA:
        raise ValueError("The CCCU handoff evidence differs from the reviewed package.")
    return json.loads(raw)


def reconcile(plan, snapshot):
    baseline = normalise(plan["baseline"])
    current = normalise(snapshot)
    changed = sorted(key for key in baseline.keys() | current.keys() if baseline.get(key) != current.get(key))
    if changed:
        raise ValueError("UK017 differs from the reviewed database export in " + ", ".join(changed) + ".")
    active = {row["course_id"] for row in snapshot["courses"] if row["is_active"]}
    cases = {row["course_id"] for row in plan["records"]}
    fee_cases = [row for row in plan["records"] if row.get("fee_candidate_options")]
    fee_options = {option["exact_url"] for row in fee_cases for option in row["fee_candidate_options"]}
    if (len(active) != 209 or len(snapshot["courses"]) != len(active)
            or cases != active or len(plan["records"]) != len(active)
            or len(fee_cases) != 28 or len(fee_options) != 31 or snapshot["sources"]):
        raise ValueError("The CCCU review does not reconcile with the audited inventory and receipts.")
    overseas_ids = {row["course_id"] for row in snapshot["tuitions"] if row["residency"] == "INTL"}
    return {
        "total_course_records": len(snapshot["courses"]),
        "active_courses": len(active),
        "stored_international_tuition_rows": sum(row["residency"] == "INTL" for row in snapshot["tuitions"]),
        "verified_international_fees": 0,
        "outstanding_active_fee_reviews": len(cases),
        "retired_duplicate_courses": 0,
        "documentary_fee_candidate_courses": len(fee_cases),
        "documentary_fee_candidate_options": len(fee_options),
        "actionable_import_proposals": 0,
        "missing_stored_international_tuition_course_ids": sorted(active - overseas_ids),
    }


def section(report):
    lines = [
        START, "## UK — Canterbury Christ Church University (UK017) — final audit", "",
        "**Reviewed with outstanding cases**", "",
        "209 active courses audited. 209 international fee reviews outstanding and zero verified fee receipts.",
        "",
        "28 stored courses cover 31 September 2027 options with a £17,750 annual UCAS fee. "
        "The university’s course-page fee finalisation remains pending.", "",
        "January options remain subject to intake, application or placement checks. "
        "The £1,500 scholarship and £16,250 net example are conditional. Deposit details come from the offer letter.",
        "",
        "| Outstanding reason | Records |", "|---|---:|",
    ]
    for key, count in report["outstanding_groups"].items():
        lines.append(f"| {key.replace('_', ' ')} | {count} |")
    lines.extend(["", "### Outstanding records", ""])
    for row in report["outstanding_cases"]:
        lines.append(f"- **{row['course_id']} — {' '.join(row['stored_title'].split())}**. {row['reason']}")
    if report["next_university"]:
        school = report["next_university"]
        lines.extend(["", f"Next UK university in the database is {school['id']} {school['name']}."])
    lines.extend(["", f"Full audit and evidence are in `{report['audit_path']}`.", END])
    return "\n".join(lines)


def preview_register(previous, text, report):
    entries = previous.get("universities") if isinstance(previous, dict) else None
    previous_uk = [f"UK{n:03d}" for n in range(1, 17)]
    if not isinstance(entries, dict) or any(
        not isinstance(entries.get(uid), dict) or not entries[uid] or uid not in text for uid in previous_uk
    ):
        raise ValueError("Both progress registers must contain the earlier UK audits through BNU UK016.")
    if UID in entries or START in text or END in text or re.search(r"^#{1,6} .*\bUK017\b", text, re.M | re.I):
        raise ValueError("UK017 already appears in a progress register. Review the existing entry.")
    old_count = sum(bool(re.fullmatch(r"UK\d{3}", uid)) for uid in entries)
    new_count = old_count + 1
    eol = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    summaries = [index for index, line in enumerate(lines) if re.match(r"^\|\s*UK\s*\|", line)]
    if len(summaries) != 1:
        raise ValueError("Expected exactly one UK summary row.")
    index = summaries[0]
    line = lines[index]
    content = line.rstrip("\r\n")
    cells = content.split("|")
    match = re.match(r"\s*(\d+)\b", cells[2]) if len(cells) >= 7 else None
    if not match:
        raise ValueError("Malformed UK summary row.")
    total = int(match[1])
    if total < new_count or cells[3].strip() != str(old_count) or cells[4].strip() != str(total-old_count):
        raise ValueError("UK reviewed or pending counts disagree between Markdown and JSON.")
    cells[3:5] = [f" {new_count} ", f" {total-new_count} "]
    cells[5] = cells[5].rstrip() + f". {REGISTER_NOTE} "
    lines[index] = "|".join(cells) + line[len(content):]
    pattern = rf"^The {total-old_count} UK universities are a pending queue"
    queue = [i for i, value in enumerate(lines) if re.match(pattern, value)]
    if len(queue) > 1:
        raise ValueError("Ambiguous UK pending queue sentence.")
    if queue:
        i = queue[0]
        lines[i] = re.sub(pattern, f"The {total-new_count} UK universities are a pending queue", lines[i], count=1)
    text = "".join(lines)
    block = section(report).replace("\n", eol)
    proposed_text = text + (eol if text.endswith(("\r", "\n")) else eol*2) + block + eol
    combined = {
        **previous,
        "universities": {
            **entries,
            UID: {"audit_path": report["audit_path"], "audit_timestamp": report["audit_timestamp"], "report": report},
        },
        "updated_at": report["generated_at"],
        "database_changes": False,
    }
    return combined, proposed_text


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Command(BaseCommand):
    help = "Audit CCCU UK017 and write read-only previews of the combined progress registers."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        base = root / "logs/scraping-progress"
        md_path = base / "university_scraping_progress_register.md"
        json_path = base / "university_scraping_progress_register.json"
        try:
            plan = load_plan(root)
            require_clear(base)
            old_md, old_json = md_path.read_bytes(), json_path.read_bytes()
            previous = json.loads(old_json.decode("utf-8-sig"))
            entries = previous.get("universities") if isinstance(previous, dict) else None
            if not isinstance(entries, dict):
                raise ValueError("Malformed combined JSON register.")
            stamp = timezone.now().astimezone(utc_timezone.utc)
            folder = base / ("cccu-handoff-" + stamp.strftime("%Y%m%dT%H%M%S%fZ"))
            connection.ensure_connection()
            with connection.execute_wrapper(read_only):
                snapshot = export_school(UID)
                summary = reconcile(plan, snapshot)
                next_school = University.objects.filter(country="UK").exclude(
                    pk__in=set(entries) | {UID}
                ).order_by("university_id").values("university_id", "name").first()
                if export_school(UID) != snapshot:
                    raise ValueError("CCCU data changed during the audit. Rerun against a consistent snapshot.")
            report = {
                "university_id": UID,
                "university_name": snapshot["university"]["name"],
                "status": "reviewed_with_outstanding_cases",
                "generated_at": stamp.isoformat(),
                "audit_timestamp": stamp.timestamp(),
                "audit_path": str(folder / "cccu-final-audit.json"),
                "reviewed_on": plan["reviewed_on"],
                "summary": summary,
                "outstanding_groups": dict(sorted(Counter(row["status"] for row in plan["records"]).items())),
                "outstanding_cases": plan["records"],
                "possible_duplicate_groups": plan["possible_duplicate_groups"],
                "january_placement_duplicate_candidate": plan["january_placement_duplicate_candidate"],
                "fee_candidate_scope": plan["fee_candidate_scope"],
                "funding_sources": plan["funding_sources"],
                "scholarship_page_questions": plan["scholarship_page_questions"],
                "display_messages": plan["display_messages"],
                "next_university": {"id": next_school["university_id"], "name": next_school["name"]} if next_school else None,
                "database_changes": False,
                "comparison_changes": False,
                "comparison_api_checked": False,
                "combined_register_changed": False,
                "sources_revalidated": False,
            }
            combined, proposed_md = preview_register(previous, old_md.decode("utf-8"), report)
            require_clear(base)
            if md_path.read_bytes() != old_md or json_path.read_bytes() != old_json:
                raise ValueError("The combined registers changed during the preview. Rerun the audit.")
            folder.mkdir(parents=True)
            write_json(folder / "cccu-final-audit.json", report)
            (folder / "cccu-final-audit.md").write_text(section(report) + "\n", encoding="utf-8")
            write_json(folder / "proposed-progress-register.json", combined)
            (folder / "proposed-progress-register.md").write_bytes(proposed_md.encode("utf-8"))
        except (OSError, ValueError, University.DoesNotExist) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(summary, indent=2))
        self.stdout.write(f"Audit folder: {folder}")
        if report["next_university"]:
            school = report["next_university"]
            self.stdout.write(f"Next UK university in the database: {school['id']} {school['name']}")
        self.stdout.write("Audit preview saved. Database and combined registers were read only.")
