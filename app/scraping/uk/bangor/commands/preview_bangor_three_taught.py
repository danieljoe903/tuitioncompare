"""Report-only review of three Bangor taught postgraduate records."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now
from app.models import Course

OWNER = 'bangor_three_taught_review_v1'
ROWS = [{'course_id': 'C_UK008_21', 'title': 'MA Creative Writing', 'status': 'language_route_and_upcoming_intake_pending', 'published_duration': '1–2 years; full-time and part-time listed', 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/creative-writing-english-medium-ma', 'https://www.bangor.ac.uk/courses/postgraduate-taught/creative-writing-welsh-medium-ma'], 'fee_candidate': '19000.00', 'fee_candidate_basis': 'Annual Arts/Humanities subject-band candidate, not an exact-route fee confirmation', 'unresolved_reason': 'Separate English-medium and Welsh-medium MA routes exist. Confirm the stored record’s teaching language and exact upcoming recruiting intake. Published course pages show 2026 entry; do not infer September 2027 recruitment.', 'fee_candidate_intake': 'September 2026', 'fee_candidate_academic_year': '2026/27', 'currency': 'GBP', 'fee_source_url': 'https://www.bangor.ac.uk/international/fees', 'selected_intake': None, 'selected_mode': None, 'selected_fee': None, 'scholarship_deduction': None, 'deposit_amount': None, 'scholarship_followup': 'Confirm exact applicant award and applicability in the offer letter after route/intake/tuition confirmation. No deduction assigned.', 'deposit_followup': 'Deposit amount and deadline remain offer-letter specific, subject to applicant/CAS assessment; credited against tuition where applicable. Do not infer an amount or roll a policy into a later year.', 'reviewed_on': '2026-10-28', 'evidence_revalidated_by_command': False}, {'course_id': 'C_UK008_42', 'title': 'MSc Clinical and Health Psychology', 'status': 'upcoming_intake_and_fee_pending', 'published_duration': '1 year full-time; 2 years part-time', 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/clinical-and-health-psychology-msc'], 'fee_candidate': '22500.00', 'fee_candidate_basis': 'Annual Psychology subject-band candidate', 'unresolved_reason': 'Exact MSc award found, but the course page advertises September 2026. Confirm an upcoming recruiting intake and chosen study mode before assigning its international fee.', 'fee_candidate_intake': 'September 2026', 'fee_candidate_academic_year': '2026/27', 'currency': 'GBP', 'fee_source_url': 'https://www.bangor.ac.uk/international/fees', 'selected_intake': None, 'selected_mode': None, 'selected_fee': None, 'scholarship_deduction': None, 'deposit_amount': None, 'scholarship_followup': 'Confirm exact applicant award and applicability in the offer letter after route/intake/tuition confirmation. No deduction assigned.', 'deposit_followup': 'Deposit amount and deadline remain offer-letter specific, subject to applicant/CAS assessment; credited against tuition where applicable. Do not infer an amount or roll a policy into a later year.', 'reviewed_on': '2026-10-28', 'evidence_revalidated_by_command': False}, {'course_id': 'C_UK008_58', 'title': 'MSc Genomics and Precision Medicine', 'status': 'exact_current_route_mode_and_intake_pending', 'published_duration': None, 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/genomics-and-precision-medicine-msc'], 'fee_candidate': '26000.00', 'fee_candidate_basis': 'Named September 2026 annual fee-table entry; not proof of current recruitment', 'unresolved_reason': 'Former course URL returned a Medical Sciences subject page in the review. Confirm the exact current recruiting route, mode, duration and intake. A fee-table entry or redirect is not proof of recruitment or closure; do not substitute Medical Molecular Biology with Genetics.', 'fee_candidate_intake': 'September 2026', 'fee_candidate_academic_year': '2026/27', 'currency': 'GBP', 'fee_source_url': 'https://www.bangor.ac.uk/international/fees', 'selected_intake': None, 'selected_mode': None, 'selected_fee': None, 'scholarship_deduction': None, 'deposit_amount': None, 'scholarship_followup': 'Confirm exact applicant award and applicability in the offer letter after route/intake/tuition confirmation. No deduction assigned.', 'deposit_followup': 'Deposit amount and deadline remain offer-letter specific, subject to applicant/CAS assessment; credited against tuition where applicable. Do not infer an amount or roll a policy into a later year.', 'reviewed_on': '2026-10-28', 'evidence_revalidated_by_command': False}]

class Command(BaseCommand):
    help = 'Save three taught-course findings and final-audit follow-ups; no database writes.'

    def handle(self, *args, **options):
        records = []
        for item in ROWS:
            course = Course.objects.filter(pk=item['course_id'], university_id='UK008').first()
            if course is None:
                raise CommandError('Missing Bangor course: ' + item['course_id'])
            records.append({**item, 'stored_course': {
                'title': course.title, 'course_url': course.course_url,
                'level': course.level, 'start_month': course.start_month,
                'start_year': course.start_year, 'duration': course.duration,
                'location': course.location, 'is_active': course.is_active,
            }})
        report = {'owner': OWNER, 'university_id': 'UK008',
            'generated_at': now().isoformat(), 'database_changes': False,
            'mappings_approved': False, 'evidence_collected_at_runtime': False,
            'review_basis': 'Official-source findings reviewed on 28 October 2026; this command does not fetch or revalidate sources.',
            'records': records, 'reviewed_records': len(records),
            'verified_fee_proposals': 0, 'scholarship_amounts_assigned': 0,
            'deposit_amounts_assigned': 0,
            'final_audit_instruction': 'Include these unresolved course reasons in Bangor final handoff; they remain outstanding fee reviews. Do not count this report as fee verification.'}
        directory = Path(settings.BASE_DIR) / 'logs' / 'bangor'
        output = directory / ('three-taught-preview-' + now().strftime('%Y%m%dT%H%M%S%fZ')) / 'preview.json'
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
        followups = directory / 'audit-followups'
        followups.mkdir(parents=True, exist_ok=True)
        # Dedicated owner file preserves every other follow-up and the combined register.
        followup = followups / (OWNER + '.json')
        followup.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
        for item in records:
            self.stdout.write(item['course_id'] + ': ' + item['status'])
            self.stdout.write('  ' + item['unresolved_reason'])
        self.stdout.write('Reviewed: 3; verified fee proposals: 0; deductions/deposits assigned: 0.')
        self.stdout.write('Report: ' + str(output))
        self.stdout.write('Final-audit follow-up: ' + str(followup))
        self.stdout.write('Report only. No database or frontend changes. Existing combined register unchanged.')
