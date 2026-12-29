"""Comparison adapter for the owned international clinical MSc entry-year fee."""
from decimal import Decimal
from pathlib import Path

from django.conf import settings

from app.models import TuitionSource, TuitionUpdateAudit
from . import owned_clinical_msc as clinical


def comparison_result(course, request, unavailable, *, public_catalogue=False):
    try:
        plan = clinical.load_plans(Path(settings.BASE_DIR))[str(course.pk)]
        course_row = {
            key: getattr(course, key) for key in plan["proposed"]["course"]
            if key not in ("created_at", "updated_at")
        }
        course_row["created_at"] = course.created_at.isoformat()
        tuition, = [row for row in course.tuitions.all() if row.residency == "INTL"]
        tuition_row = {key: getattr(tuition, key) for key in plan["proposed"]["tuition"]}
        source = tuition.source_metadata
        source_row = {key: getattr(source, key) for key in (*clinical.SOURCE_FIELDS, "tuition_id")}
        audit = TuitionUpdateAudit.objects.values().get(tuition_id=tuition.pk)
        clinical.validate_receipt(plan, course_row, tuition_row, source_row, audit, clinical.today_local(), fresh=True)

        route = plan["route"]
        scope = {
            "academic_year": route["academic_year"], "start_year": "2027", "intake_year": "2027",
            "start_month": "September", "intake_month": "September", "comparison_basis": "annual",
            "study_year": "1", "study_period": "year_one", "study_mode": "full_time",
            "delivery": "on_campus", "work_placement": "false", "residency": "INTL",
            "currency": "GBP", "campus": course.location, "duration": course.duration,
            "duration_months": "24", "course_id": plan["course_id"],
        }
        for key, expected in scope.items():
            if key in request.GET and any(value.strip().casefold() != expected.casefold() for value in request.GET.getlist(key)):
                return unavailable("Select the reviewed September 2027 international clinical MSc first-year option.")
        application_statuses = {value.strip().casefold() for value in request.GET.getlist("application_status")}
        if request.GET.getlist("intake_start") or "guaranteed" in application_statuses:
            return unavailable("Confirm the exact start date and application availability with Brunel.")

        fee = float(Decimal(plan["proposed"]["tuition"]["tuition_fee"]))
        funding_note = "Confirm scholarship eligibility and any award in writing for your Brunel clinical MSc offer."
        deposit_note = "Confirm your deposit amount and deadline in your Brunel clinical MSc offer."
        result = unavailable("")
        result.update(
            fee_available=True, fee_verified=True, fee_verification_status="verified",
            tuition_fee=fee, scholarship=0.0, net_tuition=fee, tuition_deposit=None, currency="GBP",
            academic_year=route["academic_year"], fee_basis="tuition_year_1",
            fee_label="International annual entry-year tuition", fee_study_year=1,
            study_period="year_one", comparison_period="annual", study_mode="full_time",
            delivery="on_campus", delivery_country="UK", campus=course.location, duration_months=24,
            intake_year=2027, intake_month="September", work_placement=False,
            clinical_placements_required=True,
            intake_status="application_option_advertised_individual_availability_unconfirmed",
            evidence_expires_on=plan["expires_on"], fee_source_url=source.source_url,
            fee_note="Fee covers the 2027/28 entry year. Clinical placements are part of the two-year course. Confirm application availability with Brunel.",
            scholarship_info=funding_note, eligibility_questions={"scholarship": [], "deposit": []},
            scholarship_calculation={
                "gross": fee, "discount": 0.0, "net": fee, "status": "awaiting_confirmation",
                "eligibility_location": "scholarship_page", "notes": [funding_note],
            },
            deposit_calculation={"available": False, "amount": None, "deadline": None, "note": deposit_note},
        )
        return result
    except (OSError, KeyError, ValueError, TypeError, AttributeError, TuitionSource.DoesNotExist,
            TuitionUpdateAudit.DoesNotExist, TuitionUpdateAudit.MultipleObjectsReturned):
        return unavailable("The Brunel clinical MSc fee receipt needs rechecking.")
