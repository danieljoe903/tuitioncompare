"""Attach reviewed TCD 2027/28 deposit and scholarship policy evidence."""

import json
from datetime import datetime, timezone
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.fee_models import TuitionSource, TuitionUpdateAudit


OWNER = "tcd_pg_active_2027_28_guarded_import"
YEAR = "2027/28"
UNIVERSITY_ID = "IRL001"
OFFER_URL = "https://www.tcd.ie/study/international/offer-holders/"
PAYMENT_URL = "https://www.tcd.ie/academicregistry/fees-and-payments/how-do-I-pay/"
GEX_URL = "https://www.tcd.ie/study/international/scholarships/postgraduate/gexpg.php"
PG_SCHOLARSHIPS_URL = "https://www.tcd.ie/study/international/scholarships/postgraduate/"
E3_URL = "https://www.tcd.ie/e3/education/scholarships/"


POLICY = {
    "reviewed_at": "2026-12-28",
    "deposit": {
        "status": "course_and_offer_specific_unconfirmed",
        "amount_eur": None,
        "acceptance_deposit_rule": "The required amount depends on course and visa requirements and is stated in the applicant's offer/portal.",
        "visa_payment_rule": "For students who require a visa, pay at least EUR 6000 toward tuition before applying, or the full course fee when total course fees are EUR 6000 or less.",
        "visa_payment_is_universal_deposit": False,
        "payment_credits_tuition": True,
        "sources": [OFFER_URL, PAYMENT_URL],
    },
    "scholarships": {
        "guaranteed_deduction_eur": "0.00",
        "deduction_status": "no_award_confirmation_no_deduction",
        "general_rule": "Competitive or separately applied awards are displayed as opportunities; do not deduct until the applicant's award and tuition allocation are confirmed.",
        "global_excellence_pg": {
            "academic_year": YEAR,
            "award_range_eur": {"min": "2000", "max": "5000"},
            "award_type": "one_time_tuition_reduction",
            "requires_non_eu_fee_status": True,
            "requires_full_time_pg_offer": True,
            "requires_separate_application": True,
            "competitive": True,
            "excluded_areas": ["business", "engineering", "natural sciences", "computer science and statistics"],
            "africa_deadline": "2027-05-01T23:59:00Z",
            "source_url": GEX_URL,
        },
        "e3_pg": {
            "academic_year": YEAR,
            "award_range_eur": {"min": "2000", "max": "5000"},
            "award_period": "one year",
            "eligible_scope": ["full-time taught postgraduate programmes in Engineering", "Computer Science and Statistics", "Natural Sciences", "MSc Energy Science"],
            "requires_offer": True,
            "requires_separate_application": True,
            "competitive": True,
            "source_url": E3_URL,
        },
        "directory_url": PG_SCHOLARSHIPS_URL,
    },
}


class Command(BaseCommand):
    help = "Preview or attach reviewed deposit/scholarship policy evidence to owned TCD 2027/28 PG tuition sources."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Save policy metadata and audit rows; default is preview only.")

    def handle(self, *args, **options):
        sources = TuitionSource.objects.filter(
            academic_year=YEAR,
            tuition__residency="INTL",
            tuition__course__university__university_id=UNIVERSITY_ID,
            tuition__course__level__in=["PG", "PGT", "MRES"],
        ).select_related("tuition", "tuition__course", "tuition__course__university")
        owned = []
        skipped = []
        for source in sources.order_by("tuition__course_id"):
            raw = source.raw_fees if isinstance(source.raw_fees, dict) else {}
            if raw.get("importer") != OWNER:
                skipped.append({"course_id": source.tuition.course_id, "reason": "source is not owned by the guarded TCD PG importer"})
                continue
            owned.append(source)

        changed = []
        for source in owned:
            raw = source.raw_fees if isinstance(source.raw_fees, dict) else {}
            before_policy = {
                "policy_reviewed_at": raw.get("policy_reviewed_at"),
                "deposit_policy": raw.get("deposit_policy"),
                "scholarship_policy": raw.get("scholarship_policy"),
            }
            after_policy = {
                "policy_reviewed_at": POLICY["reviewed_at"],
                "deposit_policy": POLICY["deposit"],
                "scholarship_policy": POLICY["scholarships"],
            }
            if before_policy != after_policy:
                changed.append((source, before_policy, after_policy))

        report = {
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "university_id": UNIVERSITY_ID,
            "academic_year": YEAR,
            "mode": "apply" if options["apply"] else "preview",
            "database_changes": False,
            "owned_tuition_sources": len(owned),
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
        report_path = output_dir / ("financial-policy-2027-28-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")

        if options["apply"] and changed:
            try:
                with transaction.atomic():
                    for source, before_policy, after_policy in changed:
                        source = TuitionSource.objects.select_for_update().select_related("tuition", "tuition__course").get(pk=source.pk)
                        raw = source.raw_fees if isinstance(source.raw_fees, dict) else {}
                        if raw.get("importer") != OWNER or source.academic_year != YEAR or source.tuition.residency != "INTL" or source.tuition.course.university.university_id != UNIVERSITY_ID:
                            raise CommandError(f"Ownership/scope changed for {source.tuition.course_id}; transaction rolled back.")
                        current_policy = {
                            "policy_reviewed_at": raw.get("policy_reviewed_at"),
                            "deposit_policy": raw.get("deposit_policy"),
                            "scholarship_policy": raw.get("scholarship_policy"),
                        }
                        if current_policy != before_policy:
                            raise CommandError(f"Policy metadata changed after preview for {source.tuition.course_id}; transaction rolled back.")
                        before = {"tuition": str(source.tuition.tuition_fee), "deposit": None if source.tuition.tuition_deposit is None else str(source.tuition.tuition_deposit), "scholarship": str(source.tuition.scholarship), "policy": current_policy}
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
            except CommandError:
                raise

        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(f"Owned TCD 2027/28 PG sources: {len(owned)}; policy metadata changes: {len(changed)}; unowned skipped: {len(skipped)}.")
        self.stdout.write("Tuition, deposit and scholarship amounts changed: 0.")
        self.stdout.write(f"Report: {report_path}")
        self.stdout.write("Applied policy metadata." if report["database_changes"] else "Preview only; no database writes." if not options["apply"] else "No policy metadata changes were needed.")
