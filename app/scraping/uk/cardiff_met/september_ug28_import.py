"""Database validation and audited writes for the reviewed Cardiff Met UG intake."""

from collections import defaultdict
from datetime import datetime

from django.db import connection
from django.db.models import Q
from django.utils import timezone

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, University
from .commands.preview_cardiff_met_january4 import fee_snapshot
from .commands.preview_cardiff_met_september_ug28 import PLAN_SHA, potential_duplicates, require
from .september_ug28_applications import APPLICATION_KEY
from .september8_import import APPLICATION_STATUS, FEE_FIELDS, tuition_after

OWNER = "cardiff_met_september_ug28_v1"
FEE_BASIS = "annual_tuition"
SCHOLARSHIP_URL = "https://www.cardiffmet.ac.uk/international-students/fees-and-finance/international-scholarships/"
DEPOSIT_URL = "https://www.cardiffmet.ac.uk/support/fees-and-finance/payments/payment-deadlines/"
DEADLINES_URL = "https://www.cardiffmet.ac.uk/international-students/important-dates/"
FUNDING = {
    "reviewed_on": "2026-11-13",
    "scholarship": {
        "source": SCHOLARSHIP_URL,
        "confirmed_amount_gbp": None,
        "confirmation": "applicant_offer",
        "general_2027_28_award_amount_confirmed": False,
        "prior_2026_27_undergraduate_award_gbp": 2500,
        "prior_2026_27_full_fee_discount_up_to_gbp": 1000,
        "separate_eu_scheme": {
            "eligibility": "full_time_students_from_selected_eu_countries",
            "published_2027_28_annual_deduction_gbp": 6210,
            "published_2027_28_annual_tuition_gbp": 9790,
        },
    },
    "scholarship_page_questions": [
        "Does your Cardiff Met offer specify a scholarship amount or confirm EU scholarship eligibility?",
        "Does Cardiff Met confirm a full-fee discount for your intake and payment deadline?",
        "What deposit amount and payment deadline does your offer specify?",
    ],
    "deposit": {
        "source": DEPOSIT_URL,
        "confirmed_amount_gbp": None,
        "confirmation": "applicant_offer",
        "regional_guidance_source": DEADLINES_URL,
        "published_ug_deadlines_uk_local": {
            "bangladesh_and_pakistan": "2027-07-23T12:00:00+01:00",
            "india_nepal_sri_lanka_ghana_nigeria_and_all_west_africa": "2027-08-06T12:00:00+01:00",
            "rest_of_world": "2027-08-20T12:00:00+01:00",
        },
    },
}
SCHOLARSHIP_NOTE = ("No scholarship deduction applied. Cardiff Met confirms awards in the offer. "
                    "Check the scholarship page for eligibility.")
DEPOSIT_NOTE = "Check the Cardiff Met offer for the exact deposit amount and payment deadline."


def target_course(record):
    return dict(record["course"], start_year=2027, course_url=record["course_url"],
                ucas_cao_code=record["ucas_code"])


def source_fields(plan, record, evidence):
    return {
        "academic_year": plan["fee_year"],
        "source_url": plan["source_fee_url"],
        "source_course_code": record["ucas_code"],
        "source_course_name": record["course"]["title"],
        "fee_basis": FEE_BASIS,
        "student_contribution": None,
        "published_total": None,
        "raw_fees": {
            "importer": OWNER, "plan_sha256": PLAN_SHA,
            "course_id": record["course"]["course_id"], "course_url": record["course_url"],
            "ucas_url": record["ucas_url"], "ucas_reviewed_on": plan["reviewed_on"],
            "ucas_observation": record["observations"],
            "intake_year": 2027, "intake_month": "September", "study_mode": "full_time",
            "delivery": "on_campus", "duration_months": 36,
            "comparison_period": "annual", "fee_scope": "entry_year_annual", "study_year": 1,
            "application_status": APPLICATION_STATUS, "funding_review": FUNDING,
            "evidence": evidence,
        },
    }


def receipt_matches(source, plan, record):
    if source is None or not isinstance(source.raw_fees, dict):
        return False
    evidence = source.raw_fees.get("evidence")
    if not isinstance(evidence, dict) or not isinstance(evidence.get("fee_source"), dict):
        return False
    fee = evidence["fee_source"]
    digest = fee.get("sha256")
    try:
        checked = datetime.fromisoformat(evidence["checked_at"])
        checked_in_order = checked <= source.checked_at
    except (TypeError, ValueError, KeyError):
        return False
    if (not checked_in_order or fee.get("url") != plan["source_fee_url"] or fee.get("status") != "matched"
            or fee.get("evidence") != {"academic_year": plan["fee_year"], "currency": "GBP",
                                      "amount": plan["entry_year_annual_tuition_gbp"]}
            or not isinstance(digest, str) or len(digest) != 64 or set(digest) - set("0123456789abcdef")):
        return False
    raw_fees = source.raw_fees.copy()
    raw_fees.pop(APPLICATION_KEY, None)
    expected = source_fields(plan, record, evidence)
    return raw_fees == expected.pop("raw_fees") and all(
        getattr(source, key) == value for key, value in expected.items()
    )


def inspect(plan, *, lock=False):
    records = plan["records"]
    ids = {record["course"]["course_id"] for record in records}
    require(len(records) == len(ids) == 28, "Unexpected Cardiff Met undergraduate import scope.")
    using = connection.alias
    courses = Course.objects.using(using).filter(university_id=plan["university_id"]).order_by("pk")
    tuitions = Tuition.objects.using(using).filter(course_id__in=ids).order_by("pk")
    if lock:
        University.objects.using(using).select_for_update().get(pk=plan["university_id"])
        courses = courses.select_for_update()
        tuitions = tuitions.select_for_update()
    courses = list(courses.values(*records[0]["course"]))
    course_by_id = {row["course_id"]: row for row in courses}
    fees_by_course = defaultdict(list)
    intl_ids = []
    for fee in tuitions.values(*FEE_FIELDS):
        fees_by_course[fee["course_id"]].append(fee)
        if fee["residency"] == "INTL":
            intl_ids.append(fee["id"])
    sources = TuitionSource.objects.using(using).filter(tuition_id__in=intl_ids).order_by("pk")
    audits = TuitionUpdateAudit.objects.using(using).filter(
        Q(course_identifier__in=ids, residency="INTL") | Q(tuition_id__in=intl_ids)
    ).order_by("pk")
    if lock:
        sources = sources.select_for_update()
        audits = audits.select_for_update()
    source_by_fee = {source.tuition_id: source for source in sources}
    audits = list(audits)

    results = []
    for record in records:
        baseline = record["course"]
        cid = baseline["course_id"]
        duplicates = potential_duplicates(courses, record)
        require(not duplicates, f"{cid} has a potential September duplicate: {duplicates}.")
        current = course_by_id.get(cid)
        previous, = [fee for fee in record["tuitions"] if fee["residency"] == "INTL"]
        other_fees = [fee for fee in record["tuitions"] if fee["residency"] != "INTL"]
        fee_id = previous["id"]
        source = source_by_fee.get(fee_id)
        related = [audit for audit in audits if audit.course_identifier == cid or audit.tuition_id == fee_id]
        before = {"course": baseline, "tuition": previous}
        after = {"course": target_course(record),
                 "tuition": tuition_after(cid, plan["entry_year_annual_tuition_gbp"], fee_id)}
        stored = fee_snapshot(fees_by_course[cid])
        if current == baseline and stored == fee_snapshot(record["tuitions"]) and not source and not related:
            state = "original"
        elif (current == after["course"] and stored == fee_snapshot([after["tuition"], *other_fees])
              and receipt_matches(source, plan, record) and len(related) == 1
              and related[0].course_identifier == cid and related[0].tuition_id == fee_id
              and related[0].residency == "INTL" and related[0].before == before and related[0].after == after):
            state = "already_imported"
        else:
            raise ValueError(f"{cid} has course, tuition, source or audit drift.")
        results.append({"record": record, "state": state, "before": before, "after": after})
    require(len({row["state"] for row in results}) == 1, "Mixed ownership across the 28 undergraduate rows.")
    return results


def apply_rows(plan, rows, preview):
    using = connection.alias
    evidence = {key: preview[key] for key in ("checked_at", "fee_source")}
    for row in rows:
        course = row["after"]["course"]
        cid = course["course_id"]
        fee = row["after"]["tuition"]
        values = {key: value for key, value in fee.items() if key not in {"id", "course_id", "residency"}}
        require(Course.objects.using(using).filter(pk=cid, university_id=plan["university_id"]).update(
            start_year=course["start_year"], course_url=course["course_url"],
            ucas_cao_code=course["ucas_cao_code"], updated_at=timezone.now(),
        ) == 1, f"{cid} course update did not affect one row.")
        require(Tuition.objects.using(using).filter(pk=fee["id"], course_id=cid, residency="INTL").update(
            **values
        ) == 1, f"{cid} tuition update did not affect one row.")
        TuitionSource.objects.using(using).create(tuition_id=fee["id"], **source_fields(plan, row["record"], evidence))
        TuitionUpdateAudit.objects.using(using).create(
            tuition_id=fee["id"], course_identifier=cid, residency="INTL",
            before=row["before"], after=row["after"],
        )
