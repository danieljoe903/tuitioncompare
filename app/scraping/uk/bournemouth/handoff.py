"""Merge the Bournemouth audit into the existing university progress registers."""
import copy
import json
import re

from app.scraping.uk.newman.handoff import require_clear as require_prior_clear
from app.scraping.uk.bcu.handoff import write_registers

UID = 'UK014'
PREVIOUS = tuple(f'UK{i:03d}' for i in range(1, 14))
START = '<!-- university-audit:UK014:final:start -->'
END = '<!-- university-audit:UK014:final:end -->'


def require_clear(base):
    require_prior_clear(base)
    for path in base.glob('bournemouth-handoff-*/register-update.json'):
        journal = json.loads(path.read_text(encoding='utf-8'))
        if journal.get('state') not in {'applied', 'rolled_back'}:
            raise ValueError(f'Previous Bournemouth register update requires recovery review: {path}')


def validate_previous(previous, text):
    entries = previous.get('universities') if isinstance(previous, dict) else None
    if not isinstance(entries, dict) or any(
        not isinstance(entries.get(uid), dict) or not entries[uid] or uid not in text
        for uid in PREVIOUS
    ):
        raise ValueError('Both combined registers must contain the thirteen previous UK audits through Newman.')
    if (UID in entries) != (START in text or END in text):
        raise ValueError('The Bournemouth entry differs between the combined registers. Review both files.')
    return entries


def section(report):
    summary = report['summary']
    lines = [
        START, '## UK — Bournemouth University (UK014) — final audit', '',
        '**Reviewed with outstanding cases**', '',
        f"{summary['active_courses']} active records, {summary['retained_fee_scopes']} retained international entry-year fees, "
        f"{summary['outstanding_active_reviews']} outstanding fee reviews.", '',
        f"The installed comparison check passed {report['validation']['comparison_api_calls']} calls. "
        f"{summary['current_annual_quotes']} fee quotes passed on the audit date. "
        'Receipt dates and expiry are retained. This audit does not refresh source evidence.', '',
        '| Outstanding group | Records |', '|---|---:|',
    ]
    for group, count in report['outstanding_groups'].items():
        lines.append(f"| {group.replace('_', ' ')} | {count} |")
    lines.extend(['', '### Outstanding records', ''])
    for record in report['outstanding_cases']:
        title = record['current_course']['title'].replace('\n', ' ')
        lines.append(f"- **{record['course_id']} — {title}**. {record['review_reason']}")
    next_school = report.get('next_university')
    if next_school:
        lines.extend(['', f"Next UK university in the database is {next_school['id']} {next_school['name']}."])
    lines.extend(['', f"Full audit and evidence are in {report['audit_path']}.", END])
    return '\n'.join(lines)


def merge(previous, text, report):
    entries = validate_previous(previous, text)
    old_count = sum(bool(re.fullmatch(r'UK\d{3}', uid)) for uid in entries)
    new_count = old_count + (UID not in entries)
    eol = '\r\n' if '\r\n' in text else '\n'
    lines = text.splitlines(keepends=True)
    uk_rows = [i for i, line in enumerate(lines) if re.match(r'^\|\s*UK\s*\|', line)]
    if len(uk_rows) != 1:
        raise ValueError('Expected exactly one UK summary row.')
    index = uk_rows[0]
    line = lines[index]
    cells = line.rstrip('\r\n').split('|')
    total_match = re.match(r'\s*(\d+)\b', cells[2]) if len(cells) >= 7 else None
    if not total_match:
        raise ValueError('Malformed UK summary row.')
    total = int(total_match[1])
    if total < new_count or cells[3].strip() != str(old_count) or cells[4].strip() != str(total-old_count):
        raise ValueError('UK reviewed or pending totals disagree between Markdown and JSON.')
    cells[3] = f' {new_count} '
    cells[4] = f' {total-new_count} '
    if 'Bournemouth reviewed with outstanding cases' not in cells[5]:
        cells[5] = cells[5].rstrip() + '; Bournemouth reviewed with outstanding cases '
    lines[index] = '|'.join(cells) + line[len(line.rstrip('\r\n')):]
    if new_count != old_count:
        pattern = rf'^The {total-old_count} UK universities are a pending queue'
        replacements = [i for i, line in enumerate(lines) if re.match(pattern, line)]
        if len(replacements) > 1:
            raise ValueError('Ambiguous UK pending queue sentence.')
        if replacements:
            i = replacements[0]
            lines[i] = re.sub(pattern, f'The {total-new_count} UK universities are a pending queue', lines[i], count=1)
    text = ''.join(lines)
    block = section(report).replace('\n', eol)
    if UID in entries:
        if text.count(START) != 1 or text.count(END) != 1 or text.index(START) >= text.index(END):
            raise ValueError('Invalid Bournemouth final audit section markers.')
        text = text[:text.index(START)] + block + text[text.index(END)+len(END):]
    else:
        if re.search(r'^#{1,6} .*\bUK014\b', text, re.M | re.I):
            raise ValueError('An unmarked Bournemouth section needs review before inserting the final audit.')
        text += (eol if text.endswith(('\r', '\n')) else eol*2) + block + eol
    combined = copy.deepcopy(previous)
    combined['universities'][UID] = dict(
        audit_path=report['audit_path'], audit_timestamp=report['audit_timestamp'], report=report,
    )
    combined.update(updated_at=report['generated_at'], database_changes=False)
    return combined, text
