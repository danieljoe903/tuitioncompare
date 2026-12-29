"""Preview two January 2027 Bangor courses without writing database records."""
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now
from app.models import Course, Tuition

FEE_URL = 'https://www.bangor.ac.uk/international/fees'
INTAKE_URL = 'https://www.bangor.ac.uk/international/courses/january-start'
ROUTES = {
    'C_UK008_46': {
        'title': 'LLM International Business Law and Sustainability',
        'url': 'https://www.bangor.ac.uk/courses/postgraduate-taught/international-business-law-and-sustainability',
        'heading': 'International Business Law and Sustainability',
        'qualification': 'LLM', 'group': 'Law',
        'listed_title': 'International Business Law and Sustainability LLM',
        'next_group': 'Social Sciences',
        'band': 'Arts, Humanities, Law & Business', 'amount': '19000.00',
    },
    'C_UK008_49': {
        'title': 'MA History',
        'url': 'https://www.bangor.ac.uk/courses/postgraduate-taught/history-ma',
        'heading': 'History MA', 'qualification': 'MA',
        'group': 'History and Archaeology', 'listed_title': 'History MA',
        'next_group': 'Law',
        'band': 'Arts, Humanities, Law & Business', 'amount': '19000.00',
    },
}

def read_report(path):
    try:
        return json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError) as exc:
        raise CommandError('Could not read evidence: ' + str(path)) from exc

def capture(page, directory):
    name = page.get('file', '')
    if not name or Path(name).name != name or page.get('http_status') != 200:
        raise CommandError('Invalid captured filename or response.')
    try:
        raw = (directory / name).read_bytes()
    except OSError as exc:
        raise CommandError('Captured HTML missing: ' + name) from exc
    if hashlib.sha256(raw).hexdigest() != page.get('sha256'):
        raise CommandError('Captured HTML hash mismatch: ' + name)
    return BeautifulSoup(raw, 'html.parser')

def page_by_url(data, url):
    rows = [p for p in data.get('pages', []) if p.get('source_url') == url]
    if len(rows) != 1:
        raise CommandError('Expected one captured page for ' + url)
    return rows[0]

def text_of(soup):
    return ' '.join(soup.stripped_strings)

def january_fee(soup, band):
    values = []
    for table in soup.find_all('table'):
        rows = [[' '.join(cell.stripped_strings) for cell in tr.find_all(['th', 'td'])] for tr in table.find_all('tr')]
        if not rows or 'Postgraduate Taught' not in ' '.join(rows[0]):
            continue
        cols = [i for i, h in enumerate(rows[0]) if re.search(r'January\s+2027', h, re.I)]
        for row in rows[1:]:
            if cols and row and row[0].startswith(band) and len(row) > cols[0]:
                values.append(row[cols[0]].replace(',', '').replace(' ', ''))
    if len(values) != 1:
        raise CommandError('Could not isolate one January 2027 band: ' + band)
    return values[0]

class Command(BaseCommand):
    help = 'Preview two Bangor January 2027 postgraduate course and annual fee proposals. No database updates.'

    def add_arguments(self, parser):
        parser.add_argument('--evidence', help='Path to Bangor missing-evidence report; newest by default.')

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        if options.get('evidence'):
            path = Path(options['evidence'])
            if not path.is_absolute():
                path = root / path
        else:
            matches = sorted((root / 'logs' / 'bangor').glob('missing-evidence-*/evidence.json'))
            if not matches:
                raise CommandError('Missing Bangor evidence report.')
            path = matches[-1]
        data = read_report(path)
        if data.get('university_id') != 'UK008' or data.get('database_changes') is not False:
            raise CommandError('Expected read-only Bangor evidence.')
        if not data.get('original_evidence_path'):
            raise CommandError('Original Bangor evidence path is missing.')
        original_path = Path(data['original_evidence_path'])
        if not original_path.is_absolute():
            original_path = root / original_path
        original = read_report(original_path)
        if original.get('university_id') != 'UK008':
            raise CommandError('Original report belongs to another university.')
        fee = page_by_url(original, FEE_URL)
        intake = page_by_url(original, INTAKE_URL)
        fee_soup = capture(fee, original_path.parent)
        intake_text = text_of(capture(intake, original_path.parent))
        if not re.search(r'January\s+2027', intake_text, re.I):
            raise CommandError('January 2027 intake not established in intake source.')
        proposals, blocked = [], []
        for cid, spec in ROUTES.items():
            try:
                page = page_by_url(data, spec['url'])
                soup = capture(page, path.parent)
                page_text = text_of(soup)
                heading = soup.find('h1')
                heading_text = text_of(heading) if heading else ''
                if spec['heading'].casefold() not in heading_text.casefold() or 'January 2027' not in heading_text:
                    raise ValueError('Exact award and January 2027 intake not confirmed.')
                if not re.search(r'Qualification\s+' + re.escape(spec['qualification']) + r'\b', page_text, re.I) or not re.search(r'Study Mode\s+Full\s+Time', page_text, re.I):
                    raise ValueError('Full-time MA route not confirmed.')
                if not re.search(r'January intake courses.{0,400}one year.{0,200}12 months', intake_text, re.I):
                    raise ValueError('General January one-year duration statement not established.')
                group_re = re.escape(spec['group']) + r'.{0,1300}?' + re.escape(spec['listed_title']) + r'.{0,1300}?' + re.escape(spec['next_group'])
                if not re.search(group_re, intake_text, re.I):
                    raise ValueError('Course subject grouping not established on January intake page.')
                if january_fee(fee_soup, spec['band']) != '£' + spec['amount'].split('.')[0]:
                    raise ValueError('Published fee band differs from reviewed amount.')
                c = Course.objects.get(course_id=cid, university_id='UK008', is_active=True)
                rows = list(Tuition.objects.filter(course=c, residency='INTL'))
                if len(rows) != 1 or rows[0].currency != 'GBP':
                    raise ValueError('Expected one international GBP tuition row.')
                if c.title != spec['title'] or c.level not in ('PG', 'PGT') or c.start_month not in ('September', 'January') or c.start_year not in (2026, 2027):
                    raise ValueError('Current database identity or intake requires review.')
                t = rows[0]
                before = {'title': c.title, 'start_month': c.start_month, 'start_year': c.start_year, 'duration': c.duration, 'location': c.location, 'course_url': c.course_url, 'tuition_fee': str(t.tuition_fee), 'stored_scholarship': str(t.scholarship), 'stored_deposit': str(t.tuition_deposit) if t.tuition_deposit is not None else None}
                proposed = {'start_month': 'January', 'start_year': 2027, 'academic_year': '2026/27', 'duration': '1 Year', 'study_mode': 'full_time', 'course_url': spec['url'], 'tuition_fee': spec['amount'], 'currency': 'GBP', 'fee_basis': 'annual_tuition'}
                proposals.append({'course_id': cid, 'before': before, 'proposed': proposed, 'fee_assessment': 'Subject-band inference from the university January intake grouping and international fee table; not an individually quoted course fee.', 'duration_assessment': 'One year derived from the general January intake statement; not individually specified as full-time on the course page.', 'course_source': {'url': spec['url'], 'sha256': page['sha256'], 'file': page['file']}, 'fee_source': {'url': FEE_URL, 'sha256': fee['sha256'], 'file': fee['file'], 'band': spec['band']}, 'intake_source': {'url': INTAKE_URL, 'sha256': intake['sha256'], 'file': intake['file']}, 'scholarship': 'Applicability requires reconciliation; only an actual confirmed award amount may be deducted.', 'deposit': 'Applicability requires reconciliation; any amount is offer-specific.'})
            except (CommandError, ValueError, Course.DoesNotExist) as exc:
                blocked.append({'course_id': cid, 'reason': str(exc)})
        report = {'university_id': 'UK008', 'generated_at': now().isoformat(), 'database_changes': False, 'mappings_approved': False, 'evidence_path': str(path.resolve()), 'original_evidence_path': str(original_path.resolve()), 'proposals': proposals, 'blocked': blocked, 'notes': ['Fee amounts are subject-band inferences, not individually quoted course fees.', 'One-year duration is based on the general January intake statement; the individual course pages do not explicitly state the full-time duration.', 'Changing the stored September intake to January requires explicit review.', 'No scholarship or deposit scope is updated.']}
        folder = root / 'logs' / 'bangor' / ('law-history-preview-' + now().strftime('%Y%m%dT%H%M%S%fZ'))
        folder.mkdir(parents=True)
        output = folder / 'preview.json'
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
        for row in proposals:
            b, p = row['before'], row['proposed']
            self.stdout.write(f"{row['course_id']}: GBP {b['tuition_fee']} -> {p['tuition_fee']}; January 2027 / 2026/27; 1 year — general January statement; subject-band proposal")
            self.stdout.write(f"  Intake: {b['start_month']} {b['start_year']} -> January 2027; review before accepting.")
        for row in blocked:
            self.stdout.write(row['course_id'] + ': BLOCKED — ' + row['reason'])
        self.stdout.write(f'Proposals: {len(proposals)}; blocked: {len(blocked)}')
        self.stdout.write('Report: ' + str(output))
        self.stdout.write('Preview only. No database records changed. Scholarship and deposit scopes require reconciliation.')
        if blocked:
            raise CommandError('Blocked proposals require review; report saved.')
