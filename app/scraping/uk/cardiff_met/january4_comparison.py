"""Show the guarded January course fee using the Compare Tuition response shape."""

import ast
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from app.models import TuitionSource
from .commands.preview_cardiff_met_january4 import fee_snapshot, load_plan
from .january4_import import IDS, deadline, proposed_fee, receipt_matches

ANCHOR = "        # Bournemouth January3 metadata review hold v1\n"
MARKER = "        # Cardiff Met January4 published tuition v1\n"
BLOCK = (
    MARKER
    + f'        if university_id == "UK018" and course.pk in {tuple(sorted(IDS))!r}:\n'
    + "            from app.scraping.uk.cardiff_met.january4_comparison import comparison_result as cardiff_met_result\n"
    + "            results.append(cardiff_met_result(course, request, unavailable))\n"
    + "            continue\n\n"
)


def patch(raw):
    text = raw.decode("utf-8-sig")
    normal = text.replace("\r\n", "\n")
    if normal.count(ANCHOR) != 1:
        raise ValueError("Expected the installed Bournemouth anchor in compare_tuition.")
    view, = [node for node in ast.parse(normal).body
             if isinstance(node, ast.FunctionDef) and node.name == "compare_tuition"]
    anchor_line = normal[:normal.index(ANCHOR)].count("\n") + 1
    if not any(isinstance(node, ast.For) and node.lineno < anchor_line < node.end_lineno
               for node in ast.walk(view)):
        raise ValueError("The comparison anchor is outside the course loop.")
    if normal.count(BLOCK) == 1 and BLOCK + ANCHOR in normal:
        return raw
    if MARKER in normal or any(isinstance(node, ast.Constant) and node.value == "UK018"
                               for node in ast.walk(view)):
        raise ValueError("An existing Cardiff Met comparison rule requires review.")
    ending = b"\r\n" if b"\r\n" in raw else b"\n"
    anchor = ANCHOR.encode().replace(b"\n", ending)
    if raw.count(anchor) != 1:
        raise ValueError("The comparison anchor has unexpected line endings.")
    updated = raw.replace(anchor, BLOCK.encode().replace(b"\n", ending) + anchor, 1)
    compile(updated.decode("utf-8-sig"), "app/views.py", "exec")
    return updated


def comparison_result(course, request, unavailable):
    try:
        plan = load_plan(Path(settings.BASE_DIR))
        record = next(r for r in plan["records"] if r["course"]["course_id"] == course.pk)
        now = timezone.now()
        if now >= deadline(plan):
            return unavailable("The published Cardiff Met January application deadline has passed.")
        if any(getattr(course, key) != value for key, value in record["course"].items()):
            return unavailable("The reviewed Cardiff Met course details need rechecking.")
        scope = {
            "academic_year": "2026/27", "comparison_basis": "programme_total",
            "comparison_period": "programme_total", "study_period": "programme_total",
            "intake_year": "2027", "start_year": "2027", "intake_month": "January",
            "start_month": "January", "intake_start": record["january_course"]["start_date"],
            "study_mode": "full_time", "delivery": "on_campus", "work_placement": "false",
            "campus": course.location, "residency": "INTL", "duration_months": "12",
            "duration": course.duration, "currency": "GBP", "study_year": "1",
        }
        if any(any(value.strip().casefold() != scope[key].casefold() for value in request.GET.getlist(key))
               for key in scope.keys() & request.GET.keys()):
            return unavailable("Select the reviewed January 2027 full-time Cardiff Met course option.")
        before, = [row for row in record["tuitions"] if row["residency"] == "INTL"]
        tuition, = [row for row in course.tuitions.all() if row.residency == "INTL"]
        if fee_snapshot([{field: getattr(tuition, field) for field in before}]) != fee_snapshot(
            [proposed_fee(before, plan)]
        ):
            return unavailable("The reviewed Cardiff Met tuition is awaiting a verified import.")
        source = tuition.source_metadata
        if (not receipt_matches(source, plan, record)
                or source.checked_at > now):
            return unavailable("The reviewed Cardiff Met tuition evidence needs rechecking.")
        gross = float(tuition.tuition_fee)
        scholarship_note = "No scholarship deduction applied. Check your Cardiff Met offer for a confirmed award."
        deposit_note = "Check your Cardiff Met offer for your deposit amount and deadline."
        result = unavailable("")
        result.update(
            fee_available=True, fee_verified=True, fee_verification_status="verified",
            tuition_fee=gross, scholarship=0.0, net_tuition=gross, tuition_deposit=None,
            published_total=gross, currency="GBP", academic_year="2026/27",
            fee_basis="full_time_course_fee", comparison_period="programme_total",
            fee_label="One-year full-time international MSc tuition",
            study_mode="full_time", delivery="on_campus", delivery_country="UK",
            campus=course.location, qualification=source.source_course_name, duration_months=12,
            intake_year=2027, intake_month="January", intake_start=scope["intake_start"],
            fee_source_url=source.source_url, application_submission_deadline=deadline(plan).isoformat(),
            fee_note="Published international tuition before any confirmed award.",
            intake_status="applications_advertised_individual_availability_unconfirmed",
            scholarship_info=scholarship_note, scholarship_url=source.raw_fees["scholarship_url"],
            eligibility_questions={"scholarship": [], "deposit": []},
            scholarship_calculation={"gross": gross, "discount": 0.0, "net": gross,
                                     "eligibility_location": "scholarship_page", "notes": [scholarship_note]},
            deposit_calculation={"available": False, "amount": None, "deadline": None, "note": deposit_note},
        )
        return result
    except (AttributeError, KeyError, OSError, StopIteration, TypeError, ValueError, TuitionSource.DoesNotExist):
        return unavailable("The reviewed Cardiff Met tuition needs rechecking.")
