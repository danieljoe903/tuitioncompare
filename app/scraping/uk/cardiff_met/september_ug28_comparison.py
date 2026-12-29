"""Expose the verified entry-year annual fee without assuming an award or deposit."""

from pathlib import Path

from django.conf import settings
from django.utils import timezone

from app.models import TuitionSource
from .commands.preview_cardiff_met_january4 import fee_snapshot
from .commands.preview_cardiff_met_september_ug28 import load_plan, require
from .january4_import import IDS as JANUARY_IDS
from .september8_comparison import BLOCK as SEPTEMBER_MSC_BLOCK, patch as check_msc_hook
from .september8_import import APPLICATION_STATUS, FEE_FIELDS, TARGET_IDS, tuition_after
from .september_ug28_applications import APPLICATION_KEY, load_review, saved_application
from .september_ug28_import import (
    DEPOSIT_NOTE, DEPOSIT_URL, FEE_BASIS, SCHOLARSHIP_NOTE, SCHOLARSHIP_URL, receipt_matches, target_course,
)

MARKER = "        # Cardiff Met September UG28 annual tuition v1\n"


def patch(raw, plan):
    ids = tuple(sorted(row["course"]["course_id"] for row in plan["records"]))
    require(len(set(ids)) == len(ids) == 28 and not set(ids) & (TARGET_IDS | JANUARY_IDS),
            "The Cardiff Met comparison scopes overlap or differ.")
    ending = b"\r\n" if b"\r\n" in raw else b"\n"
    anchor = SEPTEMBER_MSC_BLOCK.encode().replace(b"\n", ending)
    block = (
        MARKER
        + f'        if university_id == "UK018" and course.pk in {ids!r}:\n'
        + "            from app.scraping.uk.cardiff_met.september_ug28_comparison import comparison_result as ug28_result\n"
        + "            results.append(ug28_result(course, request, unavailable))\n"
        + "            continue\n\n"
    ).encode().replace(b"\n", ending)
    require(raw.count(anchor) == 1, "The existing September MSc hook needs review.")
    if raw.count(block) == 1 and block + anchor in raw:
        prior = raw.replace(block, b"", 1)
        require(check_msc_hook(prior) == prior, "The existing September MSc hook needs review.")
        return raw
    require(MARKER.strip().encode() not in raw, "The existing undergraduate hook differs.")
    require(check_msc_hook(raw) == raw, "The existing September MSc hook needs review.")
    updated = raw.replace(anchor, block + anchor, 1)
    compile(updated.decode("utf-8-sig"), "app/views.py", "exec")
    return updated


def comparison_result(course, request, unavailable):
    try:
        plan = load_plan(Path(settings.BASE_DIR))
        record = next(row for row in plan["records"] if row["course"]["course_id"] == course.pk)
        if any(getattr(course, key) != value for key, value in target_course(record).items()):
            return unavailable("The reviewed September 2027 course is awaiting a verified import.")
        scope = {
            "academic_year": "2027/28", "comparison_basis": "annual",
            "comparison_period": "annual", "study_period": "entry_year",
            "intake_year": "2027", "start_year": "2027", "intake_month": "September",
            "start_month": "September", "study_mode": "full_time", "delivery": "on_campus",
            "work_placement": "false", "campus": course.location, "residency": "INTL",
            "duration_months": "36", "duration": course.duration, "currency": "GBP", "study_year": "1",
        }
        if request.GET.get("intake_start") or any(
            any(value.strip().casefold() != scope[key].casefold() for value in request.GET.getlist(key))
            for key in scope.keys() & request.GET.keys()
        ):
            return unavailable("Select the reviewed September 2027 full-time Cardiff Met entry-year option.")
        tuition, = [row for row in course.tuitions.all() if row.residency == "INTL"]
        original, = [row for row in record["tuitions"] if row["residency"] == "INTL"]
        expected = tuition_after(course.pk, plan["entry_year_annual_tuition_gbp"], original["id"])
        stored = {field: getattr(tuition, field) for field in FEE_FIELDS}
        if fee_snapshot([stored]) != fee_snapshot([expected]):
            return unavailable("The reviewed Cardiff Met tuition needs rechecking.")
        source = tuition.source_metadata
        if not receipt_matches(source, plan, record) or source.checked_at > timezone.now():
            return unavailable("The reviewed Cardiff Met tuition evidence needs rechecking.")
        gross = float(tuition.tuition_fee)
        result = unavailable("")
        result.update(
            fee_available=True, fee_verified=True, fee_verification_status="verified",
            tuition_fee=gross, scholarship=0.0, net_tuition=gross, tuition_deposit=None,
            published_total=None, currency="GBP", academic_year="2027/28",
            fee_basis=FEE_BASIS, comparison_period="annual", fee_scope="entry_year_annual",
            fee_label="Entry-year international tuition",
            study_mode="full_time", delivery="on_campus", delivery_country="UK",
            campus=course.location, qualification=source.source_course_name, duration_months=36,
            intake_year=2027, intake_month="September", fee_source_url=source.source_url,
            fee_note="Published entry-year tuition. September 2027 application opening is unconfirmed.",
            intake_status=APPLICATION_STATUS, application_open_confirmed=False,
            scholarship_info=SCHOLARSHIP_NOTE, scholarship_url=SCHOLARSHIP_URL,
            eligibility_questions={"scholarship": [], "deposit": []},
            scholarship_calculation={"gross": gross, "discount": 0.0, "net": gross,
                                     "eligibility_location": "scholarship_page", "notes": [SCHOLARSHIP_NOTE]},
            deposit_calculation={"available": False, "amount": None, "deadline": None, "note": DEPOSIT_NOTE,
                                 "source_url": DEPOSIT_URL},
        )
        if APPLICATION_KEY in source.raw_fees:
            try:
                application = saved_application(source, load_review(Path(settings.BASE_DIR)), course.pk)
            except (KeyError, OSError, ValueError):
                application = None
            if application:
                result.update(
                    intake_status=application["status"],
                    fee_note="Published entry-year tuition. " + application["label"] + ".",
                    application_route_observation=application,
                )
        return result
    except (AttributeError, KeyError, OSError, StopIteration, TypeError, ValueError, TuitionSource.DoesNotExist):
        return unavailable("The reviewed Cardiff Met tuition needs rechecking.")
