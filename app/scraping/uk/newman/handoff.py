"""Merge the Newman audit into the existing university progress registers."""
import copy
import json
import re

from app.scraping.uk.bcu.handoff import require_no_pending_update as require_prior_clear
from app.scraping.uk.bcu.handoff import write_registers

UID = 'UK013'
PREVIOUS = tuple(f'UK{i:03d}' for i in range(1, 13))
START = '<!-- university-audit:UK013:final:start -->'
END = '<!-- university-audit:UK013:final:end -->'


def require_clear(base):
    require_prior_clear(base)
    for path in base.glob('newman-handoff-*/register-update.json'):
        journal = json.loads(path.read_text(encoding='utf-8'))
        if journal.get('state') not in {'applied', 'rolled_back'}:
            raise ValueError(f'Previous Newman register update requires recovery review: {path}')


def validate_previous(previous, text):
    entries = previous.get('universities') if isinstance(previous, dict) else None
    if not isinstance(entries, dict) or any(
        not isinstance(entries.get(uid), dict) or not entries[uid] or uid not in text
        for uid in PREVIOUS
    ):
        raise ValueError('Both combined registers must contain the twelve previous UK audits through BCU.')
    if (UID in entries) != (START in text or END in text):
        raise ValueError('The Newman entry differs between the combined registers. Review both files.')
    return entries


def section(report):
    lines = [
        START, '## UK — Birmingham Newman University (UK013) — final audit', '',
        '**Reviewed with outstanding cases**', '',
        '126 active records were audited. Six January 2027 international fee scopes are retained and 120 active records are held.', '',
        'The six retained receipts cover the £13,500 one-year full-time 2026/27 PGT course fee. '
        'The £5,500 Excellence deduction requires confirmed applicability. Deposit amount and timing are offer-specific. '
        'Public comparison requires a current exact offer and applicant scope.', '',
        'The audit distinguishes the 30 November 2026 January deposit and conditions cutoff from individual application windows. '
        'Source receipt dates and expiry are recorded in the audit.', '',
        '| Outstanding group | Records |', '|---|---:|',
    ]
    for group, count in report['outstanding_groups'].items():
        lines.append(f"| {group.replace('_', ' ')} | {count} |")
    lines.extend(['', '### Outstanding records', ''])
    for record in report['outstanding_cases']:
        title = record['stored_title'].replace('\n', ' ')
        lines.append(f"- **{record['course_id']} — {title}**. {record['hold_reason']}")
    next_school = report.get('next_university')
    if next_school:
        lines.extend(['', f"Next UK university in the database is {next_school['id']} {next_school['name']}."])
    lines.extend(['', f"Full audit and evidence are in `{report['audit_path']}`.", END])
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
    if 'Newman reviewed with outstanding cases' not in cells[5]:
        cells[5] = cells[5].rstrip() + '; Newman reviewed with outstanding cases '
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
            raise ValueError('Invalid Newman final audit section markers.')
        text = text[:text.index(START)] + block + text[text.index(END)+len(END):]
    else:
        if re.search(r'^#{1,6} .*\bUK013\b', text, re.M | re.I):
            raise ValueError('An unmarked Newman section needs review before inserting the final audit.')
        text += (eol if text.endswith(('\r', '\n')) else eol*2) + block + eol
    combined = copy.deepcopy(previous)
    combined['universities'][UID] = dict(
        audit_path=report['audit_path'], audit_timestamp=report['audit_timestamp'], report=report,
    )
    combined.update(updated_at=report['generated_at'], database_changes=False)
    return combined, text
