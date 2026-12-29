"""Merge the BNU audit using the existing combined-register writer."""
import copy
import json
import re

from app.scraping.uk.birkbeck.handoff import require_no_pending_update, write_registers

UID = "UK016"
PREVIOUS = tuple(f"UK{number:03d}" for number in range(1, 16))
START = "<!-- university-audit:UK016:final:start -->"
END = "<!-- university-audit:UK016:final:end -->"


def require_clear(base):
    require_no_pending_update(base)
    for path in base.glob("*-handoff-*/register-update.json"):
        journal = json.loads(path.read_text(encoding="utf-8"))
        if journal.get("state") not in {"applied", "rolled_back"}:
            raise ValueError(f"An earlier register update needs recovery review: {path}")


def section(report):
    s = report["summary"]
    lines = [
        START, "## UK — Buckinghamshire New University (UK016) — final audit", "",
        "**Reviewed with outstanding cases**", "",
        f"{s['total_course_records']} records audited. {s['verified_international_fees']} verified entry-year "
        f"fees, {s['outstanding_active_fee_reviews']} active fee reviews outstanding and "
        f"{s['retired_duplicate_courses']} retired duplicate.", "",
        f"Compare Tuition returned {s['eligible_for_current_comparison']} verified annual quotes "
        "during the audit. Availability and receipt dates are recorded separately.", "",
        "Data Science requires an exact September 2027 fee. The verified April fee is retained as "
        "documentary evidence. Digital Marketing Leadership requires campus confirmation.", "",
        "Aviation Security has a £6,090 annual entry-year fee for part-time distance learning. "
        "Its whole-programme total is unconfirmed. Scholarship deductions require confirmed "
        "applicability. Deposits remain offer-specific.", "",
        "The audit uses saved evidence and does not refresh university sources.", "",
        "| Outstanding reason | Active records |", "|---|---:|",
    ]
    for group, count in report["outstanding_groups"].items():
        lines.append(f"| {group.replace('_', ' ')} | {count} |")
    lines.extend(["", "### Outstanding records", ""])
    for record in report["outstanding_cases"]:
        title = " ".join(record["stored_title"].split())
        lines.append(f"- **{record['course_id']} — {title}**. {record['reason']} "
                     f"{record['next_action']}")
    lines.extend(["", "The retired Supply Chain duplicate is C_UK016_195. "
                   "Its retained April record is C_UK016_66.", ""])
    if report["next_university"]:
        school = report["next_university"]
        lines.extend([f"Next UK university in the database is {school['id']} {school['name']}.", ""])
    lines.extend([f"Full audit and evidence are in `{report['audit_path']}`.", END])
    return "\n".join(lines)


def merge(previous, text, report):
    entries = previous.get("universities") if isinstance(previous, dict) else None
    if not isinstance(entries, dict) or any(
        not isinstance(entries.get(uid), dict) or not entries[uid] or uid not in text for uid in PREVIOUS
    ):
        raise ValueError("Both combined registers must contain the fifteen earlier UK audits through Brunel.")
    present = UID in entries
    markers = (text.count(START), text.count(END))
    if markers != ((1, 1) if present else (0, 0)) or (present and text.index(START) >= text.index(END)):
        raise ValueError("The BNU entry differs between the combined registers.")
    if not present and re.search(r"^#{1,6} .*\bUK016\b", text, re.M | re.I):
        raise ValueError("An existing unmarked BNU section requires review.")
    old_count = sum(bool(re.fullmatch(r"UK\d{3}", uid)) for uid in entries)
    new_count = old_count + (not present)
    eol = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    summaries = [index for index, line in enumerate(lines) if re.match(r"^\|\s*UK\s*\|", line)]
    if len(summaries) != 1:
        raise ValueError("Expected exactly one UK summary row.")
    index = summaries[0]
    line = lines[index]
    cells = line.rstrip("\r\n").split("|")
    match = re.match(r"\s*(\d+)\b", cells[2]) if len(cells) >= 7 else None
    if not match:
        raise ValueError("Malformed UK summary row.")
    total = int(match[1])
    if total < new_count or cells[3].strip() != str(old_count) or cells[4].strip() != str(total-old_count):
        raise ValueError("UK reviewed or pending counts disagree between Markdown and JSON.")
    cells[3:5] = [f" {new_count} ", f" {total-new_count} "]
    if "BNU reviewed with outstanding cases" not in cells[5]:
        cells[5] = cells[5].rstrip() + "; BNU reviewed with outstanding cases "
    lines[index] = "|".join(cells) + line[len(line.rstrip("\r\n")):]
    if not present:
        pattern = rf"^The {total-old_count} UK universities are a pending queue"
        queue = [i for i, value in enumerate(lines) if re.match(pattern, value)]
        if len(queue) > 1:
            raise ValueError("Ambiguous UK pending queue sentence.")
        if queue:
            i = queue[0]
            lines[i] = re.sub(pattern, f"The {total-new_count} UK universities are a pending queue", lines[i], count=1)
    text = "".join(lines)
    block = section(report).replace("\n", eol)
    if present:
        text = text[:text.index(START)] + block + text[text.index(END)+len(END):]
    else:
        text += (eol if text.endswith(("\r", "\n")) else eol*2) + block + eol
    combined = copy.deepcopy(previous)
    combined["universities"][UID] = {
        "audit_path": report["audit_path"], "audit_timestamp": report["audit_timestamp"], "report": report,
    }
    combined.update(updated_at=report["generated_at"], database_changes=False)
    return combined, text
