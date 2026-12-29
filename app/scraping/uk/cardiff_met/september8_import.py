"""Validate and apply the exact September 2027 course and international fee scope."""

from decimal import Decimal
from hashlib import sha256
import json

from django.db import connection
from django.db.models import Q
from django.utils import timezone

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, University
from . import september8_portal
from .commands.preview_cardiff_met_january4 import fee_snapshot
from .commands.preview_cardiff_met_september8 import PLAN_PATH, PLAN_SHA, require, september_matches

OWNER = "cardiff_met_september8_v1"
FEE_PIN = "592bdd3944e36f2410e4ffeb60f71487dbb64f041bf397c0da359cbabdbeb135"
NEW_IDS = {
    "C_UK018_141": "C_UK018_PM_SEP27",
    "C_UK018_97": "C_UK018_BF_SEP27",
}
UPDATE_IDS = frozenset(f"C_UK018_{number}" for number in (22, 24, 41, 65, 74, 91))
TARGET_IDS = UPDATE_IDS | set(NEW_IDS.values())
APPLICATION_STATUS = "advertised_opening_unconfirmed"
FEE_FIELDS = ("id", "course_id", "residency", "tuition_fee", "scholarship", "tuition_deposit",
              "currency", "scholarship_source_id")


def load_fees(root):
    raw = (root / PLAN_PATH.with_name("september8-fee-baseline.json")).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == FEE_PIN, "The reviewed September fee baseline differs.")
    return json.loads(raw)


def target_course(record):
    baseline = record["baseline"]
    target = dict(baseline, start_year=2027, start_month="September",
                  intake_months="September", course_url=record["source_url"])
    if record["operation"] == "add":
        target.update(course_id=NEW_IDS[baseline["course_id"]], title=record["title"])
    return target


def tuition_after(course_id, amount, tuition_id=None):
    return {"id": tuition_id, "course_id": course_id, "residency": "INTL",
            "tuition_fee": str(amount), "scholarship": "0", "tuition_deposit": None,
            "currency": "GBP", "scholarship_source_id": None}


def source_fields(plan, record, evidence):
    return {
        "academic_year": "2027/28", "source_url": plan["fee_source"],
        "source_course_code": "", "source_course_name": record["title"],
        "fee_basis": "full_time_course_fee", "student_contribution": None,
        "published_total": Decimal(plan["fee_amount_gbp"]),
        "raw_fees": {
            "importer": OWNER, "plan_sha256": PLAN_SHA, "fee_baseline_sha256": FEE_PIN,
            "course_id": target_course(record)["course_id"], "course_url": record["source_url"],
            "intake_year": 2027, "intake_month": "September", "study_mode": "full_time",
            "delivery": "on_campus", "duration_months": 12, "comparison_period": "programme_total",
            "application_status": APPLICATION_STATUS,
            "scholarship_status": "offer_confirmation_required",
            "deposit_status": "offer_confirmation_required",
            "evidence": evidence,
        },
    }


def receipt_matches(source, plan, record):
    if source is None:
        return False
    evidence = source.raw_fees.get("evidence") if isinstance(source.raw_fees, dict) else None
    if not isinstance(evidence, dict):
        return False
    for key, url in (("course", record["source_url"]), ("fee", plan["fee_source"])):
        item = evidence.get(key)
        if not isinstance(item, dict) or item.get("url") != url or item.get("status") != "matched":
            return False
        digest = item.get("sha256")
        if not isinstance(digest, str) or len(digest) != 64 or set(digest) - set("0123456789abcdef"):
            return False
    raw_fees = source.raw_fees.copy()
    if september8_portal.KEY in raw_fees:
        course_id = target_course(record)["course_id"]
        if raw_fees.pop(september8_portal.KEY) != september8_portal.observation(course_id):
            return False
    expected = source_fields(plan, record, evidence)
    return raw_fees == expected.pop("raw_fees") and all(
        getattr(source, key) == value for key, value in expected.items()
    )


def inspect(plan, fee_baseline, *, lock=False):
    using = connection.alias
    course_fields = tuple(plan["records"][0]["baseline"])
    courses_query = Course.objects.using(using).filter(university_id="UK018").order_by("pk")
    fees_query = Tuition.objects.using(using).filter(course_id__in=TARGET_IDS).order_by("pk")
    if lock:
        University.objects.using(using).select_for_update().get(pk="UK018")
        courses_query = courses_query.select_for_update()
        fees_query = fees_query.select_for_update()
    courses = list(courses_query.values(*course_fields))
    by_id = {row["course_id"]: row for row in courses}
    collisions = set(Course.objects.using(using).filter(pk__in=NEW_IDS.values())
                     .exclude(university_id="UK018").values_list("pk", flat=True))
    require(not collisions, f"Reserved September ID collision: {sorted(collisions)}.")

    fees = list(fees_query.values(*FEE_FIELDS))
    sources = TuitionSource.objects.using(using).filter(tuition_id__in=[fee["id"] for fee in fees])
    fee_ids = [fee["id"] for fee in fees if fee["residency"] == "INTL"]
    audits_query = TuitionUpdateAudit.objects.using(using).filter(residency="INTL")
    audits = audits_query.filter(Q(course_identifier__in=TARGET_IDS) | Q(tuition_id__in=fee_ids))
    if lock:
        sources = sources.select_for_update()
        audits = audits.select_for_update()
    source_by_fee = {source.tuition_id: source for source in sources}
    audits = list(audits)

    results = []
    for record in plan["records"]:
        baseline = record["baseline"]
        target = target_course(record)
        cid = target["course_id"]
        update = record["operation"] == "update"
        before = baseline if update else None
        current = by_id.get(cid)
        matches = september_matches(courses, record)
        expected = [cid] if current is not None else []
        require(matches == expected, f"{cid} has an unexpected September match: {matches}.")
        if not update:
            require(by_id.get(baseline["course_id"]) == baseline,
                    f"{baseline['course_id']} January reference differs from the preview.")
        stored_fees = [fee for fee in fees if fee["course_id"] == cid]
        expected_fees = fee_baseline.get(cid, [])
        previous = next((fee for fee in expected_fees if fee["residency"] == "INTL"), None)
        current_intl = [fee for fee in stored_fees if fee["residency"] == "INTL"]
        fee_id = previous["id"] if previous else current_intl[0]["id"] if len(current_intl) == 1 else None
        after_fee = tuition_after(cid, plan["fee_amount_gbp"], fee_id)
        before_audit = {"course": before, "tuition": previous}
        after_audit = {"course": target, "tuition": after_fee}
        source = source_by_fee.get(fee_id)
        related = [audit for audit in audits if audit.course_identifier == cid or (fee_id is not None and audit.tuition_id == fee_id)]
        if current == before and fee_snapshot(stored_fees) == fee_snapshot(expected_fees) and not source and not related:
            state = "original"
        elif (current == target
              and fee_snapshot(stored_fees) == fee_snapshot([after_fee, *(fee for fee in expected_fees if fee["residency"] != "INTL")])
              and receipt_matches(source, plan, record) and len(related) == 1
              and related[0].course_identifier == cid and related[0].tuition_id == fee_id
              and related[0].before == before_audit and related[0].after == after_audit):
            state = "already_imported"
        else:
            raise ValueError(f"{cid} has course, tuition, source or audit drift.")
        results.append({"state": state, "record": record, "before": before_audit, "after": after_audit})
    require(len(results) == 8 and len({row["state"] for row in results}) == 1,
            "The September batch has mixed ownership or an unexpected scope.")
    return results


def apply_rows(plan, rows, source_report):
    using = connection.alias
    for row, source in zip(rows, source_report["records"], strict=True):
        record = row["record"]
        after = row["after"]
        target = after["course"]
        cid = target["course_id"]
        fee = after["tuition"]
        values = {key: value for key, value in fee.items() if key not in {"id", "course_id", "residency"}}
        if record["operation"] == "add":
            Course.objects.using(using).create(**target, university_id="UK018")
            tuition = Tuition.objects.using(using).create(course_id=cid, residency="INTL", **values)
            fee["id"] = tuition.pk
        else:
            require(Course.objects.using(using).filter(pk=cid, university_id="UK018").update(
                start_year=target["start_year"], course_url=target["course_url"], updated_at=timezone.now()
            ) == 1, f"{cid} course update did not affect one row.")
            require(Tuition.objects.using(using).filter(pk=fee["id"], course_id=cid, residency="INTL").update(
                **values
            ) == 1, f"{cid} tuition update did not affect one row.")
        evidence = {"checked_at": source_report["checked_at"], "course": source["course_source"],
                    "fee": source_report["fee_source"]}
        TuitionSource.objects.using(using).create(tuition_id=fee["id"], **source_fields(plan, record, evidence))
        TuitionUpdateAudit.objects.using(using).create(
            tuition_id=fee["id"], course_identifier=cid, residency="INTL",
            before=row["before"], after=after,
        )
