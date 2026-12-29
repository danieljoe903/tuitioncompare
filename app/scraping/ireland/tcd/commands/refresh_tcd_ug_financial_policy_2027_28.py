"""Attach reviewed TCD 2027/28 undergraduate financial policy evidence."""

import json
from datetime import datetime, timezone
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.fee_models import TuitionSource, TuitionUpdateAudit


OWNER = "tcd_ug_active_2027_28_guarded_preview"
YEAR = "2027/28"
UNIVERSITY_ID = "IRL001"
OFFER_URL = "https://www.tcd.ie/study/international/offer-holders/"
FEES_URL = "https://www.tcd.ie/academicregistry/fees-and-payments/what-fees-do-I-need-to-pay/"
GEUG_URL = "https://www.tcd.ie/study/international/scholarships/undergraduate/geug.php"
CLADDAGH_URL = "https://www.tcd.ie/study/international/scholarships/undergraduate/chinaug.php"
E3_URL = "https://www.tcd.ie/e3/education/scholarships/"
BUSINESS_URL = "https://www.tcd.ie/business/programmes/undergraduate/global-and-sustainable-business/scholarships-and-prizes/"
DIRECTORY_URL = "https://www.tcd.ie/study/international/scholarships/undergraduate/"


POLICY = {
    "reviewed_at": "2026-12-29",
    "deposit": {
        "status": "course_and_offer_specific_unconfirmed",
        "amount_eur": None,
        "acceptance_deposit_rule": (
            "A non-EU undergraduate acceptance deposit is required after an offer, "
            "but its amount depends on course and visa requirements and is stated in the offer/portal."
        ),
        "visa_payment_rule": (
            "Students who require a visa should pay at least EUR 6000 toward tuition before applying, "
            "or the full course fee when total course fees are EUR 6000 or less."
        ),
        "visa_payment_is_universal_deposit": False,
        "payment_credits_tuition": True,
        "application_fee_eur": "55.00",
        "application_fee_is_deposit": False,
        "sources": [OFFER_URL, FEES_URL],
    },
    "scholarships": {
        "guaranteed_deduction_eur": "0.00",
        "deduction_status": "no_award_confirmation_no_deduction",
        "stacking_status": "not_confirmed_by_reviewed_sources",
        "general_rule": (
            "Competitive or separately applied awards are opportunities, not guaranteed discounts. "
            "Do not deduct until TCD confirms the applicant's award and tuition allocation."
        ),
        "global_excellence_ug": {
            "academic_year": YEAR,
            "award_range_eur": {"min": "2000", "max": "5000"},
            "award_type": "year_one_tuition_reduction",
            "requires_non_eu_fee_status": True,
            "requires_full_time_first_year_offer": True,
            "requires_separate_application": True,
            "competitive": True,
            "africa_deadline": "2027-05-01T23:59:00Z",
            "excluded_areas": ["medicine", "dentistry", "acting", "engineering", "natural sciences", "computer science and statistics"],
            "exact_nigeria_award_amount_published": False,
            "source_url": GEUG_URL,
        },
        "claddagh_ug": {
            "academic_year": YEAR,
            "award_range_eur": {"min": "2000", "max": "5000"},
            "award_type": "year_one_tuition_reduction",
            "eligibility": "Chinese nationals ordinarily resident in China with non-EU fee status and a full-time first-year offer",
            "requires_separate_application": True,
            "competitive": True,
            "deadline": "2027-05-31T23:59:00Z",
            "source_url": CLADDAGH_URL,
        },
        "e3_balanced_solutions_ug": {
            "academic_year": YEAR,
            "award_range_eur": {"min": "2000", "max": "5000"},
            "award_period": "one year",
            "requires_non_eu_fee_status": True,
            "requires_first_year_offer": True,
            "requires_separate_application": True,
            "competitive": True,
            "eligible_programmes": [
                "BAI Engineering", "Engineering with Management", "Biological and Biomedical Science",
                "Geography and Geoscience", "Computer Science", "Computer Science and Business",
                "Computer Science, Linguistics and Language", "Management Science and Information Systems Studies",
                "Joint Honours Computer Science and Geography", "Joint Honours Computer Science and Economics",
                "Joint Honours Computer Science and Linguistics", "Environmental Science and Engineering",
            ],
            "source_url": E3_URL,
        },
        "global_sustainable_business_ug": {
            "academic_year": YEAR,
            "amount_eur": "5000",
            "award_period": "first year only",
            "eligible_programme": "Global and Sustainable Business (Bachelor in Business Studies)",
            "requires_non_eu_fee_status": True,
            "requires_offer": True,
            "requires_separate_application": True,
            "competitive": True,
            "source_url": BUSINESS_URL,
        },
        "directory_url": DIRECTORY_URL,
        "sources": [GEUG_URL, CLADDAGH_URL, E3_URL, BUSINESS_URL],
    },
}


class Command(BaseCommand):
    help = "Preview or attach reviewed financial policy metadata to owned TCD 2027/28 UG tuition sources."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Save policy metadata and audit rows; default is preview only.")

    def handle(self, *args, **options):
        sources = TuitionSource.objects.filter(
            academic_year=YEAR,
            tuition__residency="INTL",
            tuition__course__university__university_id=UNIVERSITY_ID,
            tuition__course__level="UG",
        ).select_related("tuition", "tuition__course", "tuition__course__university")
        owned, skipped = [], []
        for source in sources.order_by("tuition__course_id"):
            raw = source.raw_fees if isinstance(source.raw_fees, dict) else {}
            if raw.get("importer") != OWNER or raw.get("verified") is not True:
                skipped.append({"course_id": source.tuition.course_id, "reason": "source is not a verified row owned by the guarded TCD UG importer"})
                continue
            owned.append(source)

        changed = []
        for source in owned:
            raw = source.raw_fees if isinstance(source.raw_fees, dict) else {}
            before = {key: raw.get(key) for key in ("policy_reviewed_at", "deposit_policy", "scholarship_policy")}
            after = {
                "policy_reviewed_at": POLICY["reviewed_at"],
                "deposit_policy": POLICY["deposit"],
                "scholarship_policy": POLICY["scholarships"],
            }
            if before != after:
                changed.append((source, before, after))

        report = {
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "university_id": UNIVERSITY_ID,
            "academic_year": YEAR,
            "mode": "apply" if options["apply"] else "preview",
            "database_changes": False,
            "owned_verified_ug_sources": len(owned),
            "policy_metadata_changes": len(changed),
            "skipped_unowned_sources": skipped,
            "tuition_amounts_changed": 0,
            "deposit_amounts_changed": 0,
            "scholarship_amounts_changed": 0,
            "items": [
                {
                    "course_id": source.tuition.course_id,
                    "course_title": source.tuition.course.title,
                    "tuition_eur": str(source.tuition.tuition_fee),
                    "deposit_eur": None if source.tuition.tuition_deposit is None else str(source.tuition.tuition_deposit),
                    "scholarship_eur": str(source.tuition.scholarship),
                    "policy_metadata_changed": True,
                }
                for source, _, _ in changed
            ],
        }

        output_dir = Path("logs/tcd-review")
        output_dir.mkdir(parents=True, exist_ok=True)
        report_path = output_dir / ("ug-financial-policy-2027-28-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")

        if options["apply"] and changed:
            with transaction.atomic():
                for original, before_policy, after_policy in changed:
                    source = TuitionSource.objects.select_for_update().select_related("tuition", "tuition__course", "tuition__course__university").get(pk=original.pk)
                    raw = source.raw_fees if isinstance(source.raw_fees, dict) else {}
                    if (raw.get("importer") != OWNER or raw.get("verified") is not True or source.academic_year != YEAR
                            or source.tuition.residency != "INTL" or source.tuition.course.university.university_id != UNIVERSITY_ID
                            or source.tuition.course.level != "UG"):
                        raise CommandError(f"Ownership/scope changed for {source.tuition.course_id}; transaction rolled back.")
                    current_policy = {key: raw.get(key) for key in ("policy_reviewed_at", "deposit_policy", "scholarship_policy")}
                    if current_policy != before_policy:
                        raise CommandError(f"Policy metadata changed after preview for {source.tuition.course_id}; transaction rolled back.")
                    before = {
                        "tuition": str(source.tuition.tuition_fee),
                        "deposit": None if source.tuition.tuition_deposit is None else str(source.tuition.tuition_deposit),
                        "scholarship": str(source.tuition.scholarship),
                        "policy": current_policy,
                    }
                    raw.update(after_policy)
                    source.raw_fees = raw
                    source.save(update_fields=["raw_fees", "checked_at"])
                    TuitionUpdateAudit.objects.create(
                        tuition=source.tuition,
                        course_identifier=source.tuition.course_id,
                        residency="INTL",
                        before=before,
                        after={**before, "policy": after_policy},
                    )
            report["database_changes"] = True

        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(f"Owned verified TCD 2027/28 UG sources: {len(owned)}; policy metadata changes: {len(changed)}; unowned/unverified skipped: {len(skipped)}.")
        self.stdout.write("Tuition, deposit and scholarship amounts changed: 0.")
        self.stdout.write(f"Report: {report_path}")
        self.stdout.write("Applied policy metadata." if report["database_changes"] else "Preview only; no database writes." if not options["apply"] else "No policy metadata changes were needed.")
