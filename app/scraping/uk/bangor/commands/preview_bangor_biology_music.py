"""Report-only review of Biology and Music fee-year findings."""
import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now
from app.models import Course

OWNER = 'bangor_biology_music_review_v1'
ROWS = [{'currency': 'GBP', 'fee_source_url': 'https://www.bangor.ac.uk/international/fees', 'fee_candidate_intake': 'September 2026', 'fee_candidate_academic_year': '2026/27', 'fee_candidate_basis': 'annual_tuition', 'fee_candidate_verified_for_proposed_intake': False, 'selected_fee': None, 'scholarship_deduction': None, 'deposit_amount': None, 'reviewed_on': '2026-10-28', 'evidence_revalidated_by_command': False, 'scholarship_followup': 'Exact applicable applicant award must be confirmed; no deduction assigned while the applicable tuition remains unverified.', 'deposit_followup': 'Amount and deadline remain offer-letter specific, subject to applicant/CAS assessment. No numeric deposit or later-year policy assumed.', 'course_id': 'C_UK008_57', 'title': 'MSc Medical Molecular Biology with Genetics', 'status': 'september_2027_route_supported_fee_pending', 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/medical-molecular-biology-with-genetics', 'https://www.bangor.ac.uk/courses?term=molecular+biology'], 'published_duration': '1 year full-time', 'detail_proposal': {'course_url': 'https://www.bangor.ac.uk/courses/postgraduate-taught/medical-molecular-biology-with-genetics', 'start_month': 'September', 'start_year': 2027, 'duration': '1 Year', 'study_mode': 'full_time', 'academic_year': '2027/28'}, 'fee_candidate': '26000.00', 'bench_fee_note': 'The September 2026 published GBP 26,000 includes a GBP 5,000 bench fee. Do not add it again or assume the same amount for September 2027.', 'unresolved_reason': 'Official course page and catalogue support September 2027, one year full-time. The named GBP 26,000 annual fee is in the September 2026 column only. Obtain the applicable 2027/28 international fee before displaying tuition or calculating deductions.'}, {'currency': 'GBP', 'fee_source_url': 'https://www.bangor.ac.uk/international/fees', 'fee_candidate_intake': 'September 2026', 'fee_candidate_academic_year': '2026/27', 'fee_candidate_basis': 'annual_tuition', 'fee_candidate_verified_for_proposed_intake': False, 'selected_fee': None, 'scholarship_deduction': None, 'deposit_amount': None, 'reviewed_on': '2026-10-28', 'evidence_revalidated_by_command': False, 'scholarship_followup': 'Exact applicable applicant award must be confirmed; no deduction assigned while the applicable tuition remains unverified.', 'deposit_followup': 'Amount and deadline remain offer-letter specific, subject to applicant/CAS assessment. No numeric deposit or later-year policy assumed.', 'course_id': 'C_UK008_59', 'title': 'MA Music Education', 'status': 'upcoming_intake_mode_and_fee_pending', 'source_urls': ['https://www.bangor.ac.uk/courses/postgraduate-taught/music-education-ma'], 'published_duration': '1 year listed; full-time and part-time options listed; exact part-time duration not established', 'detail_proposal': {'course_url': 'https://www.bangor.ac.uk/courses/postgraduate-taught/music-education-ma'}, 'fee_candidate': '22500.00', 'unresolved_reason': 'Exact MA found; page advertises September 2026. The GBP 22,500 annual fee belongs to September 2026 / 2026/27. Confirm the next recruiting intake, chosen mode and mode-specific duration, then its applicable international fee. Do not infer September 2027 from a September start month.'}]

class Command(BaseCommand):
    help = 'Save Biology/Music findings and final-audit follow-ups; no database writes.'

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
            'intake_detail_proposals': 1,
            'fee_statement_assessment': 'The 2027/28 Fee Limit Statement addresses regulated home fees; it does not establish these international postgraduate prices.',
            'fee_statement_source_url': 'https://www.bangor.ac.uk/tuition-fees',
            'verified_fee_proposals': 0, 'scholarship_amounts_assigned': 0,
            'deposit_amounts_assigned': 0,
            'final_audit_instruction': 'Include these unresolved course reasons in Bangor final handoff; they remain outstanding fee reviews. Do not count this report as fee verification.'}
        directory = Path(settings.BASE_DIR) / 'logs' / 'bangor'
        output = directory / ('biology-music-preview-' + now().strftime('%Y%m%dT%H%M%S%fZ')) / 'preview.json'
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
        self.stdout.write('Reviewed: 2; verified fee proposals: 0; deductions/deposits assigned: 0.')
        self.stdout.write('Report: ' + str(output))
        self.stdout.write('Final-audit follow-up: ' + str(followup))
        self.stdout.write('Report only. No database or frontend changes. Existing combined register unchanged.')
