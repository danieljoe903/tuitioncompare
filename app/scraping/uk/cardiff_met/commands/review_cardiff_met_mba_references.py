"""Read-only local MBA reference inventory and dated admission refresh."""
import json
from datetime import timezone as utc
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.utils import timezone

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from app.scraping.uk.bcu.duplicate_references import readonly
from ..mba_reference_scan import IDS, exact_ids, typed_ids, scan_files
from .import_cardiff_met_january4 import save_report
from .preview_cardiff_met_january_mba import inspect_pair, csv_references

MODEL_KINDS = {Course: "course", Tuition: "tuition", TuitionSource: "source", TuitionUpdateAudit: "audit"}
TEXT_TYPES = {"CharField", "TextField", "JSONField", "SlugField", "URLField"}
ROW_LIMIT = 100000

def targets_for(pair):
    targets = {}
    for cid in IDS:
        fees = [row["id"] for row in pair["tuition_rows"] if row["course_id"] == cid]
        targets[cid] = {
            "course": [cid], "tuition": fees,
            "source": [row["id"] for row in pair["tuition_source_rows"] if row["tuition_id"] in fees],
            "audit": [row["id"] for row in pair["tuition_update_audit_rows"]
                      if row["tuition_id"] in fees or row["course_identifier"] == cid],
        }
    return targets

def scan_database(targets):
    with connection.cursor() as cursor:
        tables = {table.name for table in connection.introspection.get_table_list(cursor)}
    models = [m for m in apps.get_models(include_auto_created=True)
              if not m._meta.proxy and m._meta.db_table in tables]
    text_hits, generic_hits, omissions = [], [], []
    for model in models:
        manager = model._base_manager.using(connection.alias)
        for field in model._meta.concrete_fields:
            if field.primary_key or field.get_internal_type() not in TEXT_TYPES:
                continue
            rows = manager.values_list("pk", field.attname).iterator(chunk_size=200)
            for count, (pk, value) in enumerate(rows, 1):
                if count > ROW_LIMIT:
                    raise ValueError(f"Text scan exceeded row limit in {model._meta.label}.{field.name}")
                if field.get_internal_type() == "JSONField":
                    typed = typed_ids(value, targets)
                else:
                    typed = set()
                found = sorted(set(exact_ids(value)) | typed)
                if found:
                    text_hits.append({"model": model._meta.label, "field": field.name,
                                      "row_pk": str(pk), "course_ids": found})
        generic = {(field.ct_field, field.fk_field) for field in model._meta.private_fields
                   if field.__class__.__name__ == "GenericForeignKey"}
        names = {field.name for field in model._meta.concrete_fields}
        if {"content_type", "object_id"} <= names:
            generic.add(("content_type", "object_id"))
        for ct_name, object_name in generic:
            ct_field = model._meta.get_field(ct_name)
            object_field = model._meta.get_field(object_name)
            for target, kind in MODEL_KINDS.items():
                ct = ct_field.related_model._base_manager.using(connection.alias).filter(
                    app_label=target._meta.app_label, model=target._meta.model_name).values_list("pk", flat=True).first()
                if ct is None:
                    continue
                if kind == "course" and "Integer" in object_field.get_internal_type():
                    continue
                for cid, ids in targets.items():
                    rows = manager.filter(**{ct_field.attname: ct, object_field.attname + "__in": ids[kind]})
                    count = rows.count()
                    if count:
                        generic_hits.append({"model": model._meta.label, "field": object_name,
                                             "target_model": target._meta.label, "course_id": cid, "rows": count})
        if model._meta.label == "sessions.Session":
            omissions.append({"model": model._meta.label, "reason": "Encoded session payloads require separate review"})
    return {"text_and_typed_json_hits": text_hits, "generic_reference_hits": generic_hits,
            "omissions": omissions, "scanned_models": len(models)}

class Command(BaseCommand):
    help = "Review both MBA IDs, generic links, project references and refreshed January admission evidence."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("mba-references-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True)
        path = folder / "reconciliation.json"
        report = {
            "university_id": "UK018", "run_at": now.isoformat(), "status": "review",
            "database_changes": False, "retirements": 0, "retirement_approved": False,
            "admission_review": {
                "checked_on": "2026-12-07", "live_checked_by_this_command": False,
                "January_2027_application_status": "closed", "conditions_status": "closed",
                "published_deposit_date": "2026-12-04",
                "published_visa_upload_milestone": "2026-12-18",
                "source_url": "https://www.cardiffmet.ac.uk/international-students/important-dates/",
                "intake_list_url": "https://www.cardiffmet.ac.uk/international-students/january-2027-intake/",
                "intake_list_still_advertises_accepting_applications": True,
                "source_conflict": "Intake marketing text says accepting applications while the dated calendar says CLOSED.",
                "new_applications_open_confirmed": False,
            },
        }
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                pair = inspect_pair()
                report["pair"] = pair
                report["extended_database_reference_review"] = scan_database(targets_for(pair))
            report["csv_reference_review"] = csv_references(root)
            report["project_reference_review"] = scan_files(root)
            with connection.execute_wrapper(readonly):
                if inspect_pair() != pair:
                    raise ValueError("MBA rows or declared foreign-key references changed during the scan.")
        except (DatabaseError, OSError, ValueError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc
        save_report(path, report)
        self.stdout.write("MBA reference inventory saved. January applications and conditions recorded CLOSED as reviewed 7 December 2026.")
        self.stdout.write("Review project reader candidates, generic links and reported omissions before retirement.")
        self.stdout.write(f"Report {path}")
