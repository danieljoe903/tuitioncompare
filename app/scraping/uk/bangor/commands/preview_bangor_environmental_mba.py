import hashlib
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now
from app.models import Course, Tuition

COURSE_URL = 'https://www.bangor.ac.uk/courses/postgraduate-taught/environmental-management-mba'
FEE_URL = 'https://www.bangor.ac.uk/international/fees'
COURSE_ID = 'C_UK008_45'


def captured(page, directory):
    name = page.get('file', '')
    if not name or Path(name).name != name or page.get('http_status') != 200:
        raise CommandError('Invalid source file or HTTP status.')
    try:
        raw = (directory / name).read_bytes()
    except OSError as exc:
        raise CommandError('Captured source missing: ' + name) from exc
    if hashlib.sha256(raw).hexdigest() != page.get('sha256'):
        raise CommandError('Source hash mismatch: ' + name)
    return BeautifulSoup(raw, 'html.parser')


class Command(BaseCommand):
    help = 'Preview Bangor MBA Environmental Management January 2027; no database changes.'

    def add_arguments(self, parser):
        parser.add_argument('--evidence', help='Path to the collected missing-evidence JSON.')

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        if options.get('evidence'):
            path = Path(options['evidence'])
            if not path.is_absolute():
                path = root / path
        else:
            matches = sorted((root / 'logs' / 'bangor').glob('missing-evidence-*/evidence.json'))
            if not matches:
                raise CommandError('Bangor missing-evidence report was not found.')
            path = matches[-1]
        try:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
            original = Path(data['original_evidence_path'])
            if not original.is_absolute():
                original = root / original
            source_data = json.loads(original.read_text(encoding='utf-8-sig'))
        except (OSError, ValueError, KeyError) as exc:
            raise CommandError('Could not read the evidence reports.') from exc
        if data.get('university_id') != 'UK008' or data.get('database_changes') is not False or source_data.get('university_id') != 'UK008':
            raise CommandError('Expected read-only Bangor evidence.')
        route = next((p for p in data.get('pages', []) if p.get('source_url') == COURSE_URL), None)
        fee = next((p for p in source_data.get('pages', []) if p.get('source_url') == FEE_URL), None)
        intake = next((p for p in source_data.get('pages', []) if p.get('source_url') == 'https://www.bangor.ac.uk/international/courses/january-start'), None)
        if not route or not fee or not intake:
            raise CommandError('Exact course, January intake or international fee source is missing.')
        soup = captured(route, path.parent)
        text = ' '.join(soup.stripped_strings)
        heading = soup.find('h1')
        heading_text = ' '.join(heading.stripped_strings) if heading else ''
        if not re.search(r'Environmental Management\s+MBA', heading_text, re.I) or 'January 2027' not in heading_text:
            raise CommandError('Exact MBA and January 2027 intake not established in captured page.')
        if not re.search(r'Qualification\s+MBA\b', text, re.I) or not re.search(r'Duration\s+1\s*[-–]\s*3\s+years?\b', text, re.I) or not re.search(r'Study Mode\s+Full\s+Time', text, re.I):
            raise CommandError('MBA duration range and full-time study not established.')
        intake_text = ' '.join(captured(intake, original.parent).stripped_strings)
        if not re.search(r'January intake courses.{0,400}one year.{0,200}12 months', intake_text, re.I) or 'Environmental Management MBA' not in intake_text:
            raise CommandError('General January duration statement or route not present.')
        fee_soup = captured(fee, original.parent)
        found = []
        for table in fee_soup.find_all('table'):
            rows = [[ ' '.join(cell.stripped_strings) for cell in row.find_all(['th', 'td']) ] for row in table.find_all('tr')]
            if not rows or 'Postgraduate Taught' not in ' '.join(rows[0]):
                continue
            cols = [i for i, v in enumerate(rows[0]) if re.search(r'January\s+2027', v, re.I)]
            for row in rows:
                if cols and row and row[0].strip() == 'MBA' and len(row) > cols[0]:
                    found.append(row[cols[0]].replace(',', '').replace(' ', ''))
        if found != ['£20500']:
            raise CommandError('Unable to verify the unique January 2027 MBA fee band.')
        try:
            course = Course.objects.get(course_id=COURSE_ID, university_id='UK008', is_active=True)
        except Course.DoesNotExist as exc:
            raise CommandError('Expected active Bangor course was not found.') from exc
        if course.title != 'MBA Environmental Management' or course.level not in ('PG', 'PGT') or course.start_month not in ('September', 'January') or course.start_year not in (2026, 2027):
            raise CommandError('Database identity or intake differs from the reviewed course; inspect before proceeding.')
        rows = list(Tuition.objects.filter(course=course, residency='INTL'))
        if len(rows) != 1 or rows[0].currency != 'GBP':
            raise CommandError('Expected exactly one international GBP tuition row.')
        tuition = rows[0]
        before = {'title': course.title, 'start_month': course.start_month, 'start_year': course.start_year, 'duration': course.duration, 'course_url': course.course_url, 'tuition_fee': str(tuition.tuition_fee)}
        proposed = {'title': course.title, 'start_month': 'January', 'start_year': 2027, 'academic_year': '2026/27', 'duration': '1 to 3 Years', 'study_mode': 'full_time', 'course_url': COURSE_URL, 'tuition_fee': '20500.00', 'currency': 'GBP', 'fee_basis': 'annual_tuition'}
        report = {'university_id': 'UK008', 'database_changes': False, 'mappings_approved': False, 'generated_at': now().isoformat(), 'course_id': COURSE_ID, 'before': before, 'proposed': proposed, 'intake_change_requires_review': True, 'course_source': {'url': COURSE_URL, 'sha256': route['sha256'], 'file': route['file']}, 'fee_source': {'url': FEE_URL, 'sha256': fee['sha256'], 'file': fee['file']}, 'intake_source': {'url': intake['source_url'], 'sha256': intake['sha256'], 'file': intake['file']}, 'scholarship': 'Exact offer-letter award and applicability require reconciliation; no deduction inferred.', 'deposit': 'Offer-specific deposit amount and applicability require reconciliation.', 'fee_assessment':'Published annual MBA subject-band match; do not assume part-time charges.', 'duration_note': 'The individual course page states 1–3 years across full-time and part-time. The general January intake page says January courses last one year; exact route duration requires confirmation.'}
        folder = root / 'logs' / 'bangor' / ('environmental-mba-preview-' + now().strftime('%Y%m%dT%H%M%S%fZ'))
        folder.mkdir(parents=True)
        output = folder / 'preview.json'
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
        self.stdout.write(f"{COURSE_ID}: GBP {tuition.tuition_fee} -> 20500.00; January 2027 / 2026/27; 1 to 3 years (full/part-time); see duration note")
        self.stdout.write(f"Intake: {course.start_month} {course.start_year} -> January 2027; review before accepting.")
        self.stdout.write('Fee is the annual MBA subject band. Duration and scholarship/deposit scope require reconciliation.')
        self.stdout.write('Report: ' + str(output))
        self.stdout.write('Preview only. No database records changed. Other Bangor reviews remain pending.')
