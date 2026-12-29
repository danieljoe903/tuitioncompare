"""Review the two records sharing BNU's April 2027 Supply Chain option."""
import csv
import io
from collections import Counter
from datetime import date
from pathlib import Path

from django.apps import apps
from django.db import connection
from django.utils import timezone

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from app.scraping.uk.bcu.duplicate_pairs import id_hits, typed_hits
from app.scraping.uk.bcu.duplicate_references import decode
from app.scraping.uk.bnu import matched88 as evidence

IDS = {"C_UK016_195", "C_UK016_66"}
TABLE_TARGETS = {
    Course: "course", Tuition: "tuition", TuitionSource: "source", TuitionUpdateAudit: "audit",
}
ARCHIVE_MODELS = {TuitionSource, TuitionUpdateAudit}
OWN_FINANCIAL_LINKS = {(Tuition, "course"), (TuitionSource, "tuition"), (TuitionUpdateAudit, "tuition")}
TEXT_FIELDS = {"CharField", "TextField", "JSONField", "SlugField", "URLField"}
ROW_LIMIT = 100_000


def matches(value, targets):
    return id_hits(value, ids=IDS) | typed_hits(value, targets)


def pair_records(snapshot):
    courses = {row["course_id"]: row for row in snapshot["courses"]}
    evidence.require(IDS <= courses.keys(), "One or both Supply Chain Management records are missing.")
    records = {}
    targets = {}
    for cid in sorted(IDS):
        tuitions = [row for row in snapshot["tuitions"] if row["course_id"] == cid]
        tuition_ids = {row["id"] for row in tuitions}
        sources = [row for row in snapshot["sources"] if row["tuition_id"] in tuition_ids]
        audits = [row for row in snapshot["tuition_update_audits"]
                  if row["course_identifier"] == cid or row["tuition_id"] in tuition_ids]
        records[cid] = {
            "course": courses[cid], "tuitions": tuitions,
            "sources": sources, "tuition_update_audits": audits,
        }
        targets[cid] = {
            "course": [cid], "tuition": sorted(tuition_ids),
            "source": [row["id"] for row in sources], "audit": [row["id"] for row in audits],
        }
    return records, targets


def counts_for_values(values, targets, field):
    counts = Counter()
    for index, value in enumerate(values, 1):
        if index > ROW_LIMIT:
            raise ValueError(f"Reference scan exceeded {ROW_LIMIT} rows for {field}.")
        counts.update(matches(value, targets))
    return counts


def database_references(targets):
    with connection.cursor() as cursor:
        tables = {row.name for row in connection.introspection.get_table_list(cursor)}
    models = [model for model in apps.get_models(include_auto_created=True)
              if not model._meta.proxy and model._meta.db_table in tables]
    refs = []

    def record(cid, field, count, kind, archive=False):
        if count:
            refs.append({"course_id": cid, "field": field, "rows": count,
                         "kind": kind, "financial_or_audit_link": archive})

    for model in models:
        label = model._meta.label
        manager = model._base_manager
        archive = model in ARCHIVE_MODELS or label == "admin.LogEntry"
        for field in model._meta.concrete_fields:
            name = f"{label}.{field.name}"
            target = field.related_model
            if target in TABLE_TARGETS:
                for cid, ids in targets.items():
                    keys = ids[TABLE_TARGETS[target]]
                    if not keys:
                        continue
                    values = target._base_manager.filter(pk__in=keys).values_list(
                        field.target_field.attname, flat=True
                    )
                    count = manager.filter(**{field.attname + "__in": values}).count()
                    record(cid, name, count, "foreign_key", archive or (model, field.name) in OWN_FINANCIAL_LINKS)
            if not field.primary_key and field.get_internal_type() in TEXT_FIELDS:
                counts = counts_for_values(manager.values_list(field.attname, flat=True).iterator(chunk_size=200),
                                           targets, name)
                for cid, count in counts.items():
                    record(cid, name, count, "course_id_or_typed_json", archive)
        generic_fields = {(field.ct_field, field.fk_field) for field in model._meta.private_fields
                          if field.__class__.__name__ == "GenericForeignKey"}
        if {"content_type", "object_id"} <= {field.name for field in model._meta.concrete_fields}:
            generic_fields.add(("content_type", "object_id"))
        for content_type_name, object_name in generic_fields:
            content_type = model._meta.get_field(content_type_name)
            object_field = model._meta.get_field(object_name)
            for target, kind in TABLE_TARGETS.items():
                if target is Course and "Integer" in object_field.get_internal_type():
                    continue
                ct_id = content_type.related_model._base_manager.filter(
                    app_label=target._meta.app_label, model=target._meta.model_name
                ).values_list("pk", flat=True).first()
                if ct_id is None:
                    continue
                for cid, ids in targets.items():
                    if not ids[kind]:
                        continue
                    count = manager.filter(**{content_type.attname: ct_id,
                                              object_field.attname + "__in": ids[kind]}).count()
                    record(cid, f"{label}.{object_name}", count, "generic_reference", archive)
        if label == "sessions.Session":
            sessions = manager.filter(expire_date__gt=timezone.now()).iterator(chunk_size=200)
            for cid, count in counts_for_values((session.get_decoded() for session in sessions),
                                                targets, label).items():
                record(cid, label, count, "active_session")
    return {"references": refs, "model_count": len(models),
            "unmapped_tables": sorted(tables - {model._meta.db_table for model in models} - {"django_migrations"})}


def csv_references(root, targets):
    hits = []
    inspected = []
    for folder in (root / "data", root / "static/data"):
        for path in sorted(folder.glob("*.csv")):
            relative = path.relative_to(root).as_posix()
            reader = csv.DictReader(io.StringIO(decode(path.read_bytes()), newline=""))
            counts = counts_for_values(reader, targets, relative)
            inspected.append(relative)
            for cid, count in counts.items():
                hits.append({"path": relative, "course_id": cid, "rows": count})
    return {"files_inspected": inspected, "references": hits}


def build_report(snapshot, baseline, bindings, review, today, database, csv):
    records, _ = pair_records(snapshot)
    original, _ = pair_records(baseline)
    portal = {cid: bindings[cid] for cid in sorted(IDS)}
    first, second = portal.values()
    evidence.require(first == second and first["portal_course_id"] == 80558
                     and first["month"] == "April" and first["year"] == 2027,
                     "The saved April application bindings differ.")
    candidates = {}
    for row in review["records"]:
        cid = row["course_id"]
        if cid in IDS:
            option, = [o for o in row["options"] if o["month"] == "April" and o["year"] == 2027]
            candidates[cid] = {
                key: option[key] for key in ("fee_year", "gross_fee_amount", "currency",
                                             "application_scope", "scholarship", "deposit")
            }
    evidence.require(len(candidates) == 2 and candidates["C_UK016_195"] == candidates["C_UK016_66"],
                     "The reviewed April tuition or funding terms differ.")

    def normalised(row):
        return dict(row, tuitions=evidence.normalise({
            "tuitions": row["tuitions"], "scholarships": [], "university": {},
        })["tuitions"])

    drift = [cid for cid in sorted(IDS) if normalised(records[cid]) != normalised(original[cid])]
    references = [ref for ref in database["references"] if not ref["financial_or_audit_link"]]
    fresh = date.fromisoformat(review["assessment_date"]) <= today <= date.fromisoformat(review["evidence_review_until"])
    recommended = None
    if not drift and not references and not csv["references"] and not database["unmapped_tables"] and fresh:
        recommended = "C_UK016_66"
    left, right = [records[cid]["course"] for cid in sorted(IDS)]
    return {
        "university_id": "UK016", "mode": "read_only_duplicate_review",
        "run_date": today.isoformat(), "evidence_reviewed_on": review["assessment_date"],
        "source_recheck_required": not fresh, "shared_portal_option": first,
        "reviewed_april_fee_and_funding": candidates["C_UK016_66"],
        "stored_records": records, "records_changed_since_review": drift,
        "course_field_differences": {key: [left[key], right[key]]
                                     for key in left if left[key] != right[key]},
        "course_field_difference_order": sorted(IDS),
        "database_reference_review": database, "csv_reference_review": csv,
        "operational_database_references": references,
        "provisional_canonical_candidate": recommended,
        "canonical_reason": (
            "Earlier stored record, with the standard programme title and the same April option."
            if recommended else "Review outstanding references, unscanned tables, record changes or evidence dates."
        ),
        "canonical_selection_approved": False, "database_changes": False,
    }
