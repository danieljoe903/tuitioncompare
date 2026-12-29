"""Expose reviewed September tuition with an explicit application status."""

from pathlib import Path

from django.conf import settings
from django.utils import timezone

from app.models import TuitionSource
from . import september8_portal
from .commands.preview_cardiff_met_january4 import fee_snapshot
from .commands.preview_cardiff_met_september8 import load_plan
from .january4_comparison import BLOCK as JANUARY_BLOCK, patch as check_january_hook
from .january4_import import IDS as JANUARY_IDS
from .september8_import import APPLICATION_STATUS, FEE_FIELDS, TARGET_IDS, receipt_matches, target_course, tuition_after

BLOCK = (
    "        # Cardiff Met September8 published tuition v1\n"
    f'        if university_id == "UK018" and course.pk in {tuple(sorted(TARGET_IDS))!r}:\n'
    "            from app.scraping.uk.cardiff_met.september8_comparison import comparison_result as september8_result\n"
    "            results.append(september8_result(course, request, unavailable))\n"
    "            continue\n\n"
)


def patch(raw):
    ending = b"\r\n" if b"\r\n" in raw else b"\n"
    anchor = JANUARY_BLOCK.encode().replace(b"\n", ending)
    block = BLOCK.encode().replace(b"\n", ending)
    if raw.count(anchor) != 1 or TARGET_IDS & JANUARY_IDS:
        raise ValueError("The existing January comparison hook needs review.")
    if raw.count(block) == 1 and block + anchor in raw:
        check_january_hook(raw.replace(block, b"", 1))
        return raw
    if b"Cardiff Met September8 published tuition" in raw:
        raise ValueError("An existing September comparison hook differs.")
    if check_january_hook(raw) != raw:
        raise ValueError("The existing January comparison hook needs review.")
    updated = raw.replace(anchor, block + anchor, 1)
    compile(updated.decode("utf-8-sig"), "app/views.py", "exec")
    return updated


def comparison_result(course, request, unavailable):
    try:
        plan = load_plan(Path(settings.BASE_DIR))
        record = next(row for row in plan["records"] if target_course(row)["course_id"] == course.pk)
        if any(getattr(course, key) != value for key, value in target_course(record).items()):
            return unavailable("The reviewed September 2027 course is awaiting a verified import.")
        scope = {
            "academic_year": "2027/28", "comparison_basis": "programme_total",
            "comparison_period": "programme_total", "study_period": "programme_total",
            "intake_year": "2027", "start_year": "2027", "intake_month": "September",
            "start_month": "September", "study_mode": "full_time", "delivery": "on_campus",
            "work_placement": "false", "campus": course.location, "residency": "INTL",
            "duration_months": "12", "duration": course.duration, "currency": "GBP", "study_year": "1",
        }
        if request.GET.get("intake_start") or any(
            any(value.strip().casefold() != scope[key].casefold() for value in request.GET.getlist(key))
            for key in scope.keys() & request.GET.keys()
        ):
            return unavailable("Select the reviewed September 2027 full-time Cardiff Met course option.")
        tuition, = [row for row in course.tuitions.all() if row.residency == "INTL"]
        stored = {field: getattr(tuition, field) for field in FEE_FIELDS}
        if fee_snapshot([stored]) != fee_snapshot([tuition_after(course.pk, plan["fee_amount_gbp"], tuition.pk)]):
            return unavailable("The reviewed Cardiff Met tuition needs rechecking.")
        source = tuition.source_metadata
        if not receipt_matches(source, plan, record) or source.checked_at > timezone.now():
            return unavailable("The reviewed Cardiff Met tuition evidence needs rechecking.")
        portal = source.raw_fees.get(september8_portal.KEY)
        gross = float(tuition.tuition_fee)
        scholarship_note = "No scholarship deduction applied. Check your Cardiff Met offer for a confirmed award."
        deposit_note = "Check your Cardiff Met offer for your deposit amount and deadline."
        result = unavailable("")
        result.update(
            fee_available=True, fee_verified=True, fee_verification_status="verified",
            tuition_fee=gross, scholarship=0.0, net_tuition=gross, tuition_deposit=None,
            published_total=gross, currency="GBP", academic_year="2027/28",
            fee_basis="full_time_course_fee", comparison_period="programme_total",
            fee_label="One-year full-time international MSc tuition",
            study_mode="full_time", delivery="on_campus", delivery_country="UK",
            campus=course.location, qualification=source.source_course_name, duration_months=12,
            intake_year=2027, intake_month="September", fee_source_url=source.source_url,
            fee_note="Published international tuition. September 2027 application opening is unconfirmed.",
            intake_status=APPLICATION_STATUS, application_open_confirmed=False,
            scholarship_info=scholarship_note,
            scholarship_url="https://www.cardiffmet.ac.uk/international-students/fees-and-finance/international-scholarships/",
            eligibility_questions={"scholarship": [], "deposit": []},
            scholarship_calculation={"gross": gross, "discount": 0.0, "net": gross,
                                     "eligibility_location": "scholarship_page", "notes": [scholarship_note]},
            deposit_calculation={"available": False, "amount": None, "deadline": None, "note": deposit_note},
        )
        if portal:
            result.update(
                intake_status=portal["status"],
                fee_note="Published international tuition. " + september8_portal.DISPLAY_NOTE,
                application_portal_observation=portal,
            )
        return result
    except (AttributeError, KeyError, OSError, StopIteration, TypeError, ValueError, TuitionSource.DoesNotExist):
        return unavailable("The reviewed Cardiff Met tuition needs rechecking.")
