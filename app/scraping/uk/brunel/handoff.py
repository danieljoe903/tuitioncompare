"""Brunel's section in the combined university progress registers."""
import copy
import json
import re

from app.scraping.uk.bournemouth.handoff import require_clear as require_previous_clear
from app.scraping.uk.bournemouth.handoff import validate_previous as validate_bournemouth

UID = "UK015"
START = "<!-- university-audit:UK015:final:start -->"
END = "<!-- university-audit:UK015:final:end -->"
STATUS = "Brunel reviewed with outstanding cases"


def require_clear(base):
    require_previous_clear(base)
    for path in base.glob("brunel-handoff-*/register-update.json"):
        journal = json.loads(path.read_text(encoding="utf-8"))
        if journal.get("state") not in {"applied", "rolled_back"}:
            raise ValueError(f"A previous Brunel register update requires recovery review: {path}")


def section(report):
    summary = report["summary"]
    checks = report["validation"]
    lines = [
        START, "## UK — Brunel University of London (UK015) — final audit", "",
        "**Reviewed with outstanding cases**", "",
        f"{summary['active_courses']} active records, {summary['retained_fee_scopes']} verified fee scopes "
        f"and {summary['outstanding_active_reviews']} held records.", "",
        f"Passed {checks['receipt_date_api_calls']} regression calls and {checks['audit_date_api_calls']} "
        f"audit-date comparison calls. {summary['current_annual_quotes']} verified scopes returned an "
        "annual quote on the audit date. Source receipt dates and expiries are preserved.", "",
        "| Outstanding group | Records |", "|---|---:|",
    ]
    lines.extend(f"| {label} | {count} |" for label, count in report["outstanding_groups"].items())
    lines.extend(["", "### Outstanding records", ""])
    for case in report["outstanding_cases"]:
        lines.append(f"- **{case['course_id']} — {case['stored_title']}**. {case['review_reason']}")
    lines.extend([
        "",
        "The JSON audit preserves the intake-specific MBA holds, the Sustainability route collision, "
        "and the earlier reasons for each held record.",
        "",
        f"Full audit: `{report['audit_path']}`.",
    ])
    if report["next_university"]:
        school = report["next_university"]
        lines.extend(["", f"Next UK university in the database is {school['id']} {school['name']}."])
    lines.append(END)
    return "\n".join(lines)


def merge(previous, text, report):
    entries = validate_bournemouth(previous, text)
    if not isinstance(entries.get("UK014"), dict) or not entries["UK014"] or "UK014" not in text:
        raise ValueError("The existing Bournemouth audit UK014 must be present in both registers.")

    has_brunel = UID in entries
    if has_brunel:
        if text.count(START) != 1 or text.count(END) != 1 or text.index(START) >= text.index(END):
            raise ValueError("Invalid Brunel markers in the Markdown register.")
    elif START in text or END in text or re.search(r"^#{1,6} .*\bUK015\b", text, re.M | re.I):
        raise ValueError("An existing Brunel section needs review before inserting the final audit.")

    old_count = sum(bool(re.fullmatch(r"UK\d{3}", uid)) for uid in entries)
    new_count = old_count + (not has_brunel)
    eol = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    summary_rows = [i for i, line in enumerate(lines) if re.match(r"^\|\s*UK\s*\|", line)]
    if len(summary_rows) != 1:
        raise ValueError("Expected exactly one UK summary row.")
    index = summary_rows[0]
    line = lines[index]
    trimmed = line.rstrip("\r\n")
    cells = trimmed.split("|")
    total_match = re.match(r"\s*(\d+)\b", cells[2]) if len(cells) >= 7 else None
    if not total_match:
        raise ValueError("Malformed UK summary row.")
    total = int(total_match[1])
    if total < new_count or cells[3].strip() != str(old_count) or cells[4].strip() != str(total - old_count):
        raise ValueError("The Markdown and JSON UK queue totals disagree.")
    cells[3] = f" {new_count} "
    cells[4] = f" {total - new_count} "
    if STATUS not in cells[5]:
        cells[5] = cells[5].rstrip() + f"; {STATUS} "
    lines[index] = "|".join(cells) + line[len(trimmed):]
    text = "".join(lines)
    if new_count != old_count:
        queue = rf"^The {total - old_count} UK universities are a pending queue"
        if len(re.findall(queue, text, re.M)) > 1:
            raise ValueError("Ambiguous UK pending queue sentence.")
        text = re.sub(queue, f"The {total - new_count} UK universities are a pending queue", text, flags=re.M)

    block = section(report).replace("\n", eol)
    if has_brunel:
        text = text[:text.index(START)] + block + text[text.index(END) + len(END):]
    else:
        text += (eol if text.endswith(("\r", "\n")) else eol * 2) + block + eol

    combined = copy.deepcopy(previous)
    combined["universities"][UID] = {
        "audit_path": report["audit_path"],
        "audit_timestamp": report["audit_timestamp"],
        "report": report,
    }
    combined.update(updated_at=report["generated_at"], database_changes=False)
    return combined, text
