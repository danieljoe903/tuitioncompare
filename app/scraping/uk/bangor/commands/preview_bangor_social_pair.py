"""Read-only combined Bangor January social-sciences proposal."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now
from app.models import Course

OWNER = 'bangor_social_pair_preview_v1'
ROWS = [{'course_id': 'C_UK008_48', 'title': 'MA Criminology and Sociology', 'proposed': {'course_url': 'https://www.bangor.ac.uk/courses/postgraduate-taught/criminology-and-sociology-ma', 'start_month': 'January', 'start_year': 2027, 'academic_year': '2026/27', 'duration': '1 Year', 'study_mode': 'full_time', 'tuition_fee': '19000.00', 'currency': 'GBP', 'fee_basis': 'annual_tuition'}, 'published_duration': '1 year full-time; 2 years part-time', 'intake_change_requires_acceptance': True, 'fee_assessment': 'Published January 2027 postgraduate Arts/Humanities subject-band match, not an individual course fee quotation.', 'source_discrepancy': 'Individual course page heading retains September 2026 and January 2025/26 wording. Official January intake list names the exact course; catalogue search results show January 2027. Preserve both sources and this discrepancy.', 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/criminology-and-sociology-ma', 'https://www.bangor.ac.uk/international/courses/january-start', 'https://www.bangor.ac.uk/international/fees', 'https://www.bangor.ac.uk/courses?term=criminology'], 'scholarship': 'Exact applicable applicant award requires offer-letter confirmation. No deduction assigned by this preview.', 'deposit': 'Deposit amount and deadline remain offer-letter specific, subject to applicant/CAS assessment; credited against tuition where applicable. No numeric deposit assigned.', 'reviewed_on': '2026-10-28', 'evidence_revalidated_by_command': False}, {'course_id': 'C_UK008_62', 'title': 'MA Social Policy', 'proposed': {'course_url': 'https://www.bangor.ac.uk/courses/postgraduate-taught/social-policy-ma', 'start_month': 'January', 'start_year': 2027, 'academic_year': '2026/27', 'duration': '1 Year', 'study_mode': 'full_time', 'tuition_fee': '19000.00', 'currency': 'GBP', 'fee_basis': 'annual_tuition'}, 'published_duration': '1 year full-time; 2 years part-time', 'intake_change_requires_acceptance': True, 'fee_assessment': 'Published January 2027 postgraduate Arts/Humanities subject-band match, not an individual course fee quotation.', 'source_discrepancy': 'Individual course page heading retains September 2026 and January 2025/26 wording. Official January intake list names the exact course; catalogue search results show January 2027. Preserve both sources and this discrepancy.', 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/social-policy-ma', 'https://www.bangor.ac.uk/international/courses/january-start', 'https://www.bangor.ac.uk/international/fees', 'https://www.bangor.ac.uk/courses?term=social+policy'], 'scholarship': 'Exact applicable applicant award requires offer-letter confirmation. No deduction assigned by this preview.', 'deposit': 'Deposit amount and deadline remain offer-letter specific, subject to applicant/CAS assessment; credited against tuition where applicable. No numeric deposit assigned.', 'reviewed_on': '2026-10-28', 'evidence_revalidated_by_command': False}]

class Command(BaseCommand):
    help = 'Preview two January 2027 social-sciences routes; no database writes.'

    def handle(self, *args, **options):
        proposals, blocked = [], []
        for item in ROWS:
            course = Course.objects.filter(pk=item['course_id'], university_id='UK008').first()
            if course is None:
                blocked.append({'course_id': item['course_id'], 'reason': 'Missing Bangor course'})
                continue
            before = {key: getattr(course, key) for key in ('title', 'level', 'course_url', 'start_month', 'start_year', 'duration', 'location', 'is_active')}
            if ' '.join(course.title.casefold().split()) != ' '.join(item['title'].casefold().split()) or course.level not in ('PG', 'PGT') or not course.is_active:
                blocked.append({'course_id': item['course_id'], 'reason': 'Stored identity, level or active status differs; review before importing', 'before': before})
                continue
            tuition = list(course.tuitions.filter(residency='INTL').values('tuition_fee', 'scholarship', 'tuition_deposit', 'currency'))
            before['international_tuitions'] = [{k: str(v) if v is not None else None for k, v in t.items()} for t in tuition]
            proposals.append({**item, 'before': before})
        report = {'owner': OWNER, 'university_id': 'UK008', 'generated_at': now().isoformat(),
            'database_changes': False, 'mappings_approved': False,
            'source_review_date': '2026-10-28', 'evidence_revalidated_by_command': False,
            'proposals': proposals, 'blocked': blocked, 'fee_proposals': len(proposals),
            'deductions_assigned': 0, 'numeric_deposits_assigned': 0,
            'next_step': 'Review proposals and intake changes before import. Reconcile scholarship/deposit scopes in the importer; this preview saves no scopes.',
            'final_audit_instruction': 'Retain the course-heading discrepancy and subject-band fee basis. Count these as proposals until an audited import verifies them.'}
        directory = Path(settings.BASE_DIR) / 'logs' / 'bangor'
        path = directory / ('social-pair-preview-' + now().strftime('%Y%m%dT%H%M%S%fZ')) / 'preview.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        followup = directory / 'audit-followups' / (OWNER + '.json')
        followup.parent.mkdir(parents=True, exist_ok=True)
        followup.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        for item in proposals:
            self.stdout.write(item['course_id'] + ': GBP 19,000 annual; January 2027 / 2026/27; 1 year full-time — subject-band proposal')
            self.stdout.write('  ' + item['source_discrepancy'])
        self.stdout.write('Proposals: %s; blocked: %s' % (len(proposals), len(blocked)))
        self.stdout.write('Report: ' + str(path))
        self.stdout.write('Final-audit follow-up: ' + str(followup))
        self.stdout.write('Preview only. No database records, scholarship/deposit scopes or frontend files changed. Sources not fetched again.')
        if blocked:
            raise CommandError('Review blocked records in the saved report before proceeding.')
