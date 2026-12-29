"""Exact database scope and ownership for the four January 2027 MSc fees."""

from decimal import Decimal
from datetime import datetime

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from .commands.preview_cardiff_met_january4 import PLAN_SHA, fee_snapshot

OWNER = "cardiff_met_january4_v1"
IDS = frozenset({"C_UK018_97", "C_UK018_138", "C_UK018_141", "C_UK018_162"})


def deadline(plan):
    return datetime.fromisoformat(plan["january"]["application_deadline_uk"])


def proposed_fee(before, plan):
    return dict(before, tuition_fee=str(plan["january"]["fee"]["amount_gbp"]),
                scholarship="0", tuition_deposit=None, scholarship_source_id=None)


def source_fields(plan, record, evidence):
    course = record["january_course"]
    fee = plan["january"]["fee"]
    return {
        "academic_year": fee["academic_year"],
        "source_url": fee["fee_source"],
        "source_course_code": "",
        "source_course_name": course["title"],
        "fee_basis": "full_time_course_fee",
        "student_contribution": None,
        "published_total": Decimal(fee["amount_gbp"]),
        "raw_fees": {
            "importer": OWNER,
            "plan_sha256": PLAN_SHA,
            "course_id": record["course"]["course_id"],
            "course_url": course["url"],
            "intake_start": course["start_date"],
            "application_deadline_uk": deadline(plan).isoformat(),
            "comparison_period": "programme_total",
            "study_mode": "full_time",
            "delivery": "on_campus",
            "duration_months": course["duration_months"],
            "scholarship_status": "offer_confirmation_required",
            "deposit_status": "offer_confirmation_required",
            "scholarship_url": plan["january"]["scholarship"]["source"],
            "evidence": evidence,
        },
    }


def receipt_matches(source, plan, record):
    try:
        evidence = source.raw_fees["evidence"]
        checked = datetime.fromisoformat(evidence["checked_at"])
        if not datetime.fromisoformat(plan["review_date"] + "T00:00:00+00:00") <= checked < deadline(plan):
            return False
        sources = evidence["sources"]
        cid = record["course"]["course_id"]
        urls = {key: plan["sources"][key]["url"] for key in ("january", "dates", "fee26")}
        urls.update({r["course"]["course_id"]: r["january_course"]["url"] for r in plan["records"]})
        if set(sources) != set(urls) or sources[cid]["url"] != record["january_course"]["url"]:
            return False
        if any(sources[key]["url"] != url or len(sources[key]["sha256"]) != 64
               or any(c not in "0123456789abcdef" for c in sources[key]["sha256"])
               for key, url in urls.items()):
            return False
        return all(getattr(source, field) == value
                   for field, value in source_fields(plan, record, evidence).items())
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def inspect(plan, *, lock=False):
    records = {r["course"]["course_id"]: r for r in plan["records"]}
    if records.keys() != IDS or len(plan["records"]) != len(IDS):
        raise ValueError("The reviewed course scope changed.")
    courses = Course.objects.filter(pk__in=IDS, university_id="UK018").order_by("pk")
    fees = Tuition.objects.filter(course_id__in=IDS).order_by("pk")
    if lock:
        courses = courses.select_for_update()
        fees = fees.select_for_update()
    course_fields = tuple(next(iter(records.values()))["course"])
    tuition_fields = tuple(next(iter(records.values()))["tuitions"][0])
    if list(courses.values(*course_fields)) != [records[cid]["course"] for cid in sorted(IDS)]:
        raise ValueError("Stored Cardiff Met course details differ from the review.")
    fee_rows = list(fees.values(*tuition_fields))
    fee_ids = [row["id"] for row in fee_rows]
    sources = {s.tuition_id: s for s in TuitionSource.objects.filter(tuition_id__in=fee_ids)}
    audits = list(TuitionUpdateAudit.objects.filter(course_identifier__in=IDS, residency="INTL"))
    inspected = []
    for cid, record in sorted(records.items()):
        before, = [t for t in record["tuitions"] if t["residency"] == "INTL"]
        other = [t for t in record["tuitions"] if t["residency"] != "INTL"]
        after = proposed_fee(before, plan)
        stored = fee_snapshot([t for t in fee_rows if t["course_id"] == cid])
        source = sources.get(before["id"])
        related = [a for a in audits if a.course_identifier == cid]
        if stored == fee_snapshot([before, *other]) and source is None and not related:
            state = "original"
        elif (stored == fee_snapshot([after, *other]) and receipt_matches(source, plan, record)
              and len(related) == 1 and related[0].tuition_id == before["id"]
              and related[0].before == before and related[0].after == after):
            state = "already_imported"
        else:
            raise ValueError(f"{cid} has tuition, evidence or audit drift.")
        inspected.append({"course_id": cid, "record": record, "before": before,
                          "after": after, "state": state})
    if len({row["state"] for row in inspected}) != 1:
        raise ValueError("Mixed import ownership. Inspect the tuition receipts before retrying.")
    return inspected


def apply_rows(plan, rows, evidence):
    for row in rows:
        before, after = row["before"], row["after"]
        updated = Tuition.objects.filter(pk=before["id"], course_id=row["course_id"], residency="INTL").update(
            tuition_fee=after["tuition_fee"], scholarship=after["scholarship"],
            tuition_deposit=None, scholarship_source_id=None,
        )
        if updated != 1:
            raise ValueError(f'{row["course_id"]} tuition row was not updated.')
        TuitionSource.objects.create(tuition_id=before["id"], **source_fields(plan, row["record"], evidence))
        TuitionUpdateAudit.objects.create(tuition_id=before["id"], course_identifier=row["course_id"],
                                          residency="INTL", before=before, after=after)
