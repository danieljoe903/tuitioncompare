"""Verify the saved database state after applying UK020 batch 12.

Run from the project root with:
    python manage.py shell < app/scraping/uk/city_st_georges/commands/verify_uk020_batch12.py
"""

from decimal import Decimal

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit


EXPECTED = {
    "C_UK020_134": {
        "title": "Adult Nursing MSc (Pre-registration)",
        "duration": "2 years full-time (minimum)",
        "url": "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/adult-nursing-pre-registration/2027",
        "fees": {"HOME": Decimal("10050.00")},
        "removed": {"EU", "INTL"},
    },
    "C_UK020_136": {
        "title": "Clinical Neuroscience Practice MSc",
        "duration": "1 year FT; 2 years PT",
        "url": "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/clinical-neuroscience-practice",
        "fees": {"HOME": Decimal("13000.00"), "INTL": Decimal("20000.00")},
        "removed": {"EU"},
    },
    "C_UK020_139": {
        "title": "Advanced Clinical Practice (Tooting) MSc",
        "duration": "3 years part-time",
        "url": "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/advanced-clinical-practice-tooting",
        "fees": {"HOME": Decimal("4426.00")},
        "removed": {"EU", "INTL"},
    },
    "C_UK020_142": {
        "title": "Clinical, Social and Cognitive Neuroscience MSc",
        "duration": "1 year FT; 2 years PT",
        "url": "https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/clinical-social-and-cognitive-neuroscience/2027",
        "fees": {"HOME": Decimal("13000.00"), "INTL": Decimal("20000.00")},
        "removed": {"EU"},
    },
}

errors = []
verified_fee_count = 0

for course_id, expected in EXPECTED.items():
    course = Course.objects.filter(pk=course_id, university_id="UK020").first()
    if course is None:
        errors.append(f"{course_id}: course row not found")
        continue

    for field, value in (
        ("title", expected["title"]),
        ("duration", expected["duration"]),
        ("course_url", expected["url"]),
        ("start_year", 2027),
        ("start_month", "September"),
        ("intake_months", "September"),
    ):
        if getattr(course, field) != value:
            errors.append(f"{course_id}: {field} is {getattr(course, field)!r}; expected {value!r}")
    if not course.is_active:
        errors.append(f"{course_id}: course is inactive")

    fees = list(Tuition.objects.filter(course=course).order_by("residency", "pk"))
    actual_residencies = {fee.residency for fee in fees}
    if actual_residencies != set(expected["fees"]):
        errors.append(
            f"{course_id}: tuition categories are {sorted(actual_residencies)}; "
            f"expected {sorted(expected['fees'])}"
        )
    for fee in fees:
        fee_expected = expected["fees"].get(fee.residency)
        if fee_expected is None:
            continue
        verified_fee_count += 1
        if fee.tuition_fee != fee_expected:
            errors.append(f"{course_id}/{fee.residency}: tuition {fee.tuition_fee}; expected {fee_expected}")
        if fee.scholarship != Decimal("0.00"):
            errors.append(f"{course_id}/{fee.residency}: scholarship deduction is {fee.scholarship}; expected 0.00")
        if fee.net_tuition_fee != fee_expected:
            errors.append(f"{course_id}/{fee.residency}: net tuition is {fee.net_tuition_fee}; expected {fee_expected}")
        if fee.tuition_deposit is not None:
            errors.append(f"{course_id}/{fee.residency}: deposit is {fee.tuition_deposit}; expected NULL")
        if fee.currency != "GBP":
            errors.append(f"{course_id}/{fee.residency}: currency is {fee.currency}; expected GBP")
        if fee.scholarship_source_id is not None:
            errors.append(f"{course_id}/{fee.residency}: unexpected linked scholarship source")

        metadata = TuitionSource.objects.filter(tuition=fee).first()
        if metadata is None:
            errors.append(f"{course_id}/{fee.residency}: 2027/28 fee source metadata missing")
        else:
            if metadata.academic_year != "2027/28":
                errors.append(f"{course_id}/{fee.residency}: metadata year is {metadata.academic_year!r}")
            if metadata.source_url != expected["url"]:
                errors.append(f"{course_id}/{fee.residency}: metadata source URL mismatch")
            if metadata.source_course_code != course_id:
                errors.append(f"{course_id}/{fee.residency}: metadata course code mismatch")
            if course_id == "C_UK020_139":
                raw = metadata.raw_fees or {}
                if metadata.published_total != Decimal("13278.00"):
                    errors.append("C_UK020_139: full-course fee metadata should be 13278.00")
                if raw.get("annual_installment_gbp") != "4426.00" or raw.get("installments") != 3:
                    errors.append("C_UK020_139: three annual installments of 4426.00 were not recorded")

    audit_rows = TuitionUpdateAudit.objects.filter(course_identifier=course_id)
    removed = {
        row.residency
        for row in audit_rows
        if isinstance(row.after, dict) and row.after.get("status") == "removed_unverified_seed_fee"
    }
    if removed != expected["removed"]:
        errors.append(
            f"{course_id}: removal audit categories are {sorted(removed)}; "
            f"expected {sorted(expected['removed'])}"
        )
    has_course_error = any(e.startswith((course_id + ":", course_id + "/")) for e in errors)
    print(f"{course_id}: {'FAIL' if has_course_error else 'PASS'}")

print(f"Verified courses: {len(EXPECTED)}; verified tuition rows: {verified_fee_count}; expected removal audit entries: 6.")
if errors:
    print("Verification issues:")
    for error in errors:
        print(f"- {error}")
    raise SystemExit(1)
print("Batch 12 saved course, tuition, metadata, and cleanup audit checks passed.")
