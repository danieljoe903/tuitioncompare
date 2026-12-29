"""Display published BNU tuition and conditional funding on Compare Tuition."""
from datetime import date
from decimal import Decimal
from functools import lru_cache

from django.conf import settings

from app.models import Course, TuitionSource
from app.scraping.uk.bnu import matched88 as evidence
from app.scraping.uk.bnu import pgt12_comparison as hold
from app.scraping.uk.bnu import pgt3_import
from app.scraping.uk.bnu.pgt12_import import load_plan, load_supply_item

NOTICE = (
    "The reviewed BNU application route for this campus course was for applicants "
    "who do not need a UK study visa. Confirm availability with BNU for your intake."
)
DISPLAY_BLOCK = hold.BLOCK.replace(
    "BNU postgraduate12 applicant scope hold v1",
    "BNU postgraduate12 published tuition v1",
).replace(
    '            results.append(unavailable("Confirm the BNU application route and offer before comparing this fee."))\n',
    "            from app.scraping.uk.bnu.pgt12_public_comparison import comparison_result as bnu_result\n"
    "            results.append(bnu_result(course, request, unavailable))\n",
)


def display_installed(raw):
    normal = raw.decode("utf-8-sig").replace("\r\n", "\n")
    if pgt3_import.BLOCK in normal:
        if normal.count(pgt3_import.BLOCK + SUPPLY_BLOCK + DISPLAY_BLOCK) != 1:
            return False
        normal = normal.replace(pgt3_import.BLOCK, "", 1)
    if SUPPLY_BLOCK in normal:
        if normal.count(SUPPLY_BLOCK + DISPLAY_BLOCK) != 1:
            return False
        normal = normal.replace(SUPPLY_BLOCK, "", 1)
    if normal.count(DISPLAY_BLOCK) != 1:
        return False
    restored = normal.replace(DISPLAY_BLOCK, hold.BLOCK, 1).encode("utf-8")
    return hold.patch(restored) == restored


def patch(raw):
    if display_installed(raw):
        return raw
    if hold.patch(raw) != raw:
        raise ValueError("Expected the installed BNU comparison hold for the 12 imported courses.")
    ending = "\r\n" if b"\r\n" in raw else "\n"
    old = hold.BLOCK.replace("\n", ending).encode("utf-8")
    if raw.count(old) != 1:
        raise ValueError("The BNU comparison hold has unexpected line endings.")
    updated = raw.replace(old, DISPLAY_BLOCK.replace("\n", ending).encode("utf-8"), 1)
    compile(updated.decode("utf-8-sig"), "app/views.py", "exec")
    return updated


@lru_cache(maxsize=1)
def reviewed_items(root):
    _, _, items = load_plan(root)
    return {item["course_id"]: item["after"] for item in items}


def funding_options(review, gross):
    options = []
    for title, key in (
        ("Vice-Chancellor postgraduate scholarship", "example_net_if_vc_all_conditions_confirmed"),
        ("BNU alumni discount", "example_net_if_alumni_all_conditions_confirmed"),
    ):
        value = review[key]
        if value is not None:
            net = Decimal(value)
            options.append({"name": title, "deduction": float(gross - net), "net_tuition": float(net),
                            "status": "conditional"})
    return options


@lru_cache(maxsize=1)
def reviewed_supply(root):
    baseline = evidence.load(root)["baseline"]
    return load_supply_item(root, baseline)["after"]


def comparison_result(course, request, unavailable, *, supply_chain=False, pgt3=False):
    try:
        root = str(settings.BASE_DIR)
        if supply_chain:
            if not Course.objects.filter(pk="C_UK016_195", university_id="UK016",
                                         is_active=False).exists():
                return unavailable("The reviewed BNU April option is awaiting the guarded update.")
            after = reviewed_supply(root)
        elif pgt3:
            after = pgt3_import.comparison_items(root)[str(course.pk)]
        else:
            after = reviewed_items(root)[str(course.pk)]
        expected_course = after["course"]
        course_fields = ("university_id", "is_active", "title", "level", "location", "duration",
                         "work_placement", "start_year", "start_month", "course_url")
        if any(getattr(course, key) != expected_course[key] for key in course_fields):
            return unavailable("The reviewed BNU course details need rechecking.")
        tuition, = [row for row in course.tuitions.all() if row.residency == "INTL"]
        expected_fee = after["tuition"]
        gross = Decimal(expected_fee["tuition_fee"])
        if (tuition.pk != expected_fee["id"] or tuition.tuition_fee != gross
                or tuition.currency != "GBP" or tuition.scholarship != 0
                or tuition.scholarship_source_id is not None or tuition.tuition_deposit is not None):
            return unavailable("The imported BNU tuition needs rechecking.")
        source = tuition.source_metadata
        if any(getattr(source, key) != value for key, value in after["source"].items()):
            return unavailable("The reviewed BNU tuition evidence needs rechecking.")

        raw = source.raw_fees
        fee_evidence = raw["published_annual_tuition"]
        today = evidence.today_local()
        if not date.fromisoformat(fee_evidence["reviewed_on"]) <= today <= date.fromisoformat(fee_evidence["review_until"]):
            return unavailable("The dated BNU tuition and application evidence needs rechecking.")
        duration_months = int(course.duration.split()[0]) * 12
        study_mode, delivery = "full_time", "on_campus"
        fee_label = "International entry-year tuition"
        notice = NOTICE
        if pgt3:
            scope = raw["comparison_scope"]
            study_mode, delivery, fee_label = (scope[key] for key in ("study_mode", "delivery", "fee_label"))
            if delivery == "distance_learning":
                notice = "The reviewed BNU option is part-time distance learning. Confirm availability for your intake."
        expected = {
            "academic_year": source.academic_year, "start_year": str(course.start_year),
            "intake_year": str(course.start_year), "start_month": course.start_month,
            "intake_month": course.start_month, "comparison_basis": "annual", "study_year": "1",
            "study_period": "entry_year", "study_mode": study_mode, "delivery": delivery,
            "work_placement": "false", "campus": course.location, "residency": "INTL",
            "duration": course.duration, "duration_months": str(duration_months),
        }
        if any(
            any(value.strip().casefold() != expected[key].casefold() for value in request.GET.getlist(key))
            for key in expected.keys() & request.GET.keys()
        ) or request.GET.get("intake_start"):
            return unavailable("Select the reviewed BNU entry-year option." if pgt3
                               else "Select the reviewed BNU full-time entry-year option.")

        review = raw["scholarship_review"]
        options = funding_options(review, gross)
        notes = [raw["display_messages"]["scholarship"]]
        for option in options:
            notes.append(
                f"{option['name']} if confirmed: £{option['deduction']:,.2f} off, "
                f"giving net tuition of £{option['net_tuition']:,.2f}."
            )
        if len(options) > 1:
            notes.append("Choose one eligible award.")
        if review["alumni_multiyear_fee_basis_requires_confirmation"]:
            notes.append("Confirm the alumni discount amount and year with BNU.")
        deposit_note = raw["display_messages"]["deposit"]
        result = unavailable("")
        result.update(
            fee_available=True, fee_verified=True, fee_verification_status="verified",
            tuition_fee=float(gross), scholarship=0.0, net_tuition=float(gross), tuition_deposit=None,
            currency="GBP", academic_year=source.academic_year, fee_basis="tuition_year_1",
            fee_label=fee_label, fee_study_year=1,
            comparison_period="annual", study_period="entry_year", study_mode=study_mode,
            delivery=delivery, delivery_country="UK", campus=course.location,
            qualification=source.source_course_name, duration_months=duration_months,
            intake_year=course.start_year, intake_month=course.start_month,
            fee_source_url=source.source_url, fee_note=notice,
            intake_status="application_option_advertised_individual_availability_unconfirmed",
            evidence_expires_on=fee_evidence["review_until"],
            application_scope=raw["application_scope"],
            scholarship_info=" ".join(notes),
            eligibility_questions={"scholarship": [], "deposit": []},
            scholarship_calculation={
                "gross": float(gross), "discount": 0.0, "net": float(gross),
                "eligibility_location": "scholarship_page", "notes": notes,
                "conditional_options": options,
            },
            deposit_calculation={"available": False, "amount": None, "deadline": None, "note": deposit_note},
        )
        if pgt3:
            result["published_total"] = None
        return result
    except (OSError, KeyError, ValueError, TypeError, AttributeError, TuitionSource.DoesNotExist):
        return unavailable("The reviewed BNU tuition needs rechecking.")


SUPPLY_BLOCK = (
    "        # BNU April Supply Chain ownership v1\n"
    '        if university_id == "UK016" and course.pk in {"C_UK016_66", "C_UK016_195"}:\n'
    '            if not course.is_active:\n'
    '                continue\n'
    '            from app.scraping.uk.bnu.pgt12_public_comparison import supply_result\n'
    '            results.append(supply_result(course, request, unavailable))\n'
    '            continue\n\n'
)


def supply_result(course, request, unavailable):
    if course.pk == "C_UK016_66":
        return comparison_result(course, request, unavailable, supply_chain=True)
    return unavailable("This BNU record shares the reviewed April application option.")
