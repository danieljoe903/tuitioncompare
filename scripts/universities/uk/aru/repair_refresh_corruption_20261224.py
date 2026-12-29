"""Guarded repair of five ARU records corrupted by the UK refresh.

Run from the project root with:
  python manage.py shell -c "exec(open('scripts/universities/uk/aru/repair_refresh_corruption_20261224.py', encoding='utf-8').read())"

This is an authorized, narrow correction. It aborts before any writes unless
all five records match the exact observed bad state and have the expected
historical audit entry. It restores the verified September 2027 intake and
published 2027/28 international tuition. It preserves scholarship and deposit.
"""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from app.fee_models import TuitionSource, TuitionUpdateAudit
from app.models import Course, Tuition

EXPECTED = {
    "C_UK003_101": {
        "title": "MA Intercultural Communication",
        "fee": Decimal("19750.00"),
        "url": "https://www.aru.ac.uk/study/postgraduate/intercultural-communication",
        "scholarship": Decimal("0.00"),
    },
    "C_UK003_20": {
        "title": "MSc International Business",
        "fee": Decimal("20925.00"),
        "url": "https://www.aru.ac.uk/study/postgraduate/international-business",
        "scholarship": Decimal("0.00"),
    },
    "C_UK003_54": {
        "title": "MSc Crop Production",
        "fee": Decimal("18825.00"),
        "url": "https://www.aru.ac.uk/study/postgraduate/crop-production",
        "scholarship": Decimal("2000.00"),
    },
    "C_UK003_78": {
        "title": "MSc Forensic Science",
        "fee": Decimal("20925.00"),
        "url": "https://www.aru.ac.uk/study/postgraduate/forensic-science",
        "scholarship": Decimal("0.00"),
    },
    "C_UK003_79": {
        "title": "MSc Applied Wildlife Conservation",
        "fee": Decimal("20925.00"),
        "url": "https://www.aru.ac.uk/study/postgraduate/applied-wildlife-conservation",
        "scholarship": Decimal("0.00"),
    },
}


def decimal(value):
    return Decimal(str(value or "0")).quantize(Decimal("0.01"))


prepared = []
errors = []
for course_id, expected in EXPECTED.items():
    course = Course.objects.filter(pk=course_id, university_id="UK003").first()
    tuition = Tuition.objects.filter(course_id=course_id, residency="INTL").first()
    source = TuitionSource.objects.filter(tuition=tuition).first() if tuition else None
    if not course or not tuition or not source:
        errors.append(f"{course_id}: course, INTL tuition, or source metadata is missing")
        continue
    if course.title != expected["title"]:
        errors.append(f"{course_id}: title changed to {course.title!r}")
    if course.course_url != expected["url"]:
        errors.append(f"{course_id}: course URL differs from the reviewed official source")
    if tuition.currency != "GBP" or source.fee_basis != "annual_tuition":
        errors.append(f"{course_id}: currency or fee basis changed")
    if (source.raw_fees or {}).get("verified") is not True:
        errors.append(f"{course_id}: saved tuition source is no longer marked verified")
    already_repaired = (
        course.start_month == "September"
        and course.start_year == 2027
        and decimal(tuition.tuition_fee) == expected["fee"]
        and source.academic_year == "2027/28"
        and source.source_url == expected["url"]
    )
    if not already_repaired:
        if (course.start_month, course.start_year) != ("January", 2027):
            errors.append(f"{course_id}: unexpected intake {course.start_month} {course.start_year}")
        if decimal(tuition.tuition_fee) != Decimal("400.00"):
            errors.append(f"{course_id}: unexpected current fee {tuition.tuition_fee}")
        if source.academic_year != "2026/27" or source.source_url != expected["url"]:
            errors.append(f"{course_id}: unexpected current tuition source year or URL")
        if decimal(tuition.scholarship) != expected["scholarship"]:
            errors.append(f"{course_id}: scholarship changed; manual review required")
        if decimal(tuition.tuition_deposit) != Decimal("4000.00"):
            errors.append(f"{course_id}: deposit changed; manual review required")
        history_exists = TuitionUpdateAudit.objects.filter(
            tuition=tuition,
            before__tuition_fee=str(expected["fee"]).removesuffix("0"),
            before__academic_year="2027/28",
            after__tuition_fee="400.00",
        ).exists()
        if not history_exists:
            # Older JSONField rows may store numeric strings with one decimal.
            history_exists = any(
                decimal(a.before.get("tuition_fee")) == expected["fee"]
                and a.before.get("academic_year") == "2027/28"
                and decimal(a.after.get("tuition_fee")) == Decimal("400.00")
                for a in TuitionUpdateAudit.objects.filter(tuition=tuition)
            )
        if not history_exists:
            errors.append(f"{course_id}: expected prior audit evidence was not found")
    prepared.append((course, tuition, source, expected, already_repaired))

if errors:
    print("ARU repair aborted; no database changes made:")
    for error in errors:
        print("-", error)
else:
    print("Preflight passed for all five ARU records:")
    for course, tuition, source, expected, already_repaired in prepared:
        if already_repaired:
            print(f"- {course.pk}: already restored; fee £{tuition.tuition_fee}; intake September 2027")
        else:
            print(f"- {course.pk}: £{tuition.tuition_fee} -> £{expected['fee']}; January 2027 -> September 2027; source year {source.academic_year} -> 2027/28")
    changes = [item for item in prepared if not item[4]]
    if not changes:
        print("No changes needed.")
    else:
        with transaction.atomic():
            for course, tuition, source, expected, _ in changes:
                before = {
                    "tuition_fee": str(tuition.tuition_fee),
                    "scholarship": str(tuition.scholarship),
                    "net_tuition_fee": str(tuition.net_tuition_fee),
                    "tuition_deposit": None if tuition.tuition_deposit is None else str(tuition.tuition_deposit),
                    "academic_year": source.academic_year,
                    "source_url": source.source_url,
                    "start_month": course.start_month,
                    "start_year": course.start_year,
                }
                course.start_month = "September"
                course.start_year = 2027
                course.save(update_fields=["start_month", "start_year", "updated_at"])

                tuition.tuition_fee = expected["fee"]
                tuition.save(update_fields=["tuition_fee"])

                raw = dict(source.raw_fees or {})
                raw["annual_tuition"] = str(expected["fee"])
                if "fee_amount" in raw:
                    raw["fee_amount"] = str(expected["fee"])
                raw["academic_year"] = "2027/28"
                raw["currency"] = tuition.currency
                raw["manual_reconciliation"] = {
                    "status": "restored_from_verified_official_2027_28_fee",
                    "reason": "The prior refresh misread an alumni scholarship mention of £400 as tuition.",
                    "source_url": expected["url"],
                    "verified_amount": str(expected["fee"]),
                    "verified_at": timezone.now().isoformat(),
                    "preserved_scholarship": str(tuition.scholarship),
                    "preserved_deposit": None if tuition.tuition_deposit is None else str(tuition.tuition_deposit),
                }
                source.academic_year = "2027/28"
                source.source_url = expected["url"]
                source.raw_fees = raw
                source.save(update_fields=["academic_year", "source_url", "raw_fees", "checked_at"])

                after = {
                    "tuition_fee": str(tuition.tuition_fee),
                    "scholarship": str(tuition.scholarship),
                    "net_tuition_fee": str(tuition.net_tuition_fee),
                    "tuition_deposit": None if tuition.tuition_deposit is None else str(tuition.tuition_deposit),
                    "academic_year": source.academic_year,
                    "source_url": source.source_url,
                    "start_month": course.start_month,
                    "start_year": course.start_year,
                }
                TuitionUpdateAudit.objects.create(
                    tuition=tuition,
                    course_identifier=course.pk,
                    residency="INTL",
                    before=before,
                    after=after,
                )
        print("Applied guarded ARU repair to five courses. Scholarship and deposit values were preserved.")
        for course, tuition, source, expected, _ in changes:
            print(f"- {course.pk}: intake={course.start_month} {course.start_year}; tuition=£{tuition.tuition_fee}; net=£{tuition.net_tuition_fee}; deposit=£{tuition.tuition_deposit}")
