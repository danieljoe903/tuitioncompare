"""Reconcile the two Cardiff Met standard January MBA records without writes."""

import csv
import io
from datetime import datetime, timezone as utc
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.db.models import Count, Q
from django.utils import timezone

from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit
from app.scraping.uk.bcu.duplicate_references import decode, readonly
from .import_cardiff_met_january4 import save_report

COURSE_IDS = ("C_UK018_46", "C_UK018_100")
APPLICATION_CUTOFF = datetime.fromisoformat("2026-11-20T12:00:00+00:00")
EVIDENCE = {
    "reviewed_on": "2026-11-16",
    "programme": "Standard Master of Business Administration",
    "study_mode": "full_time",
    "work_placement": False,
    "intake_month": "January",
    "intake_year": 2027,
    "duration_months_ucas": 16,
    "duration_months_cardiff_met_course_page": [12, 16],
    "start_day_ucas": "2027-01-21",
    "start_day_university_general_postgraduate_calendar": "2027-01-25",
    "confirmed_exact_start_day": None,
    "published_international_full_time_mba_fee_gbp": 19500,
    "fee_academic_year": "2026/27",
    "confirmed_applicant_scholarship_gbp": None,
    "confirmed_applicant_deposit_gbp": None,
    "sources": {
        "cardiff_met_course": "https://www.cardiffmet.ac.uk/courses/postgraduate/mba---master-of-business-administration/",
        "cardiff_met_intake": "https://www.cardiffmet.ac.uk/international-students/january-2027-intake/",
        "cardiff_met_dates": "https://www.cardiffmet.ac.uk/international-students/important-dates/",
        "cardiff_met_fee_schedule": "https://www.cardiffmet.ac.uk/support/fees-and-finance/tuition-fees/academic-year-202627/",
        "ucas_option": (
            "https://www.ucas.com/explore/courses/200ff338-ab6f-40a1-8010-318ad32f51bd/business-administration"
            "?optionId=a42183d5-6579-41b2-9289-0cad4476dcc8&studyYear=2026"
        ),
    },
}


def linked_foreign_keys(targets):
    with connection.cursor() as cursor:
        tables = {table.name for table in connection.introspection.get_table_list(cursor)}
    models = [
        model for model in apps.get_models(include_auto_created=True)
        if not model._meta.proxy and model._meta.db_table in tables
    ]
    managers = {model: model._base_manager.using(connection.alias) for model in targets}
    links = []
    for model in models:
        for field in model._meta.concrete_fields:
            target = field.related_model
            if target not in targets or not targets[target]:
                continue
            keys = managers[target].filter(pk__in=targets[target]).values_list(
                field.target_field.attname, flat=True
            )
            rows = model._base_manager.using(connection.alias).filter(**{f"{field.attname}__in": keys})
            for key, count in rows.values_list(field.attname).annotate(count=Count("pk")).order_by(field.attname):
                links.append({
                    "model": model._meta.label, "field": field.name,
                    "target_model": target._meta.label, "target_value": key, "rows": count,
                })
    return {
        "links": links,
        "unmapped_tables": sorted(tables - {model._meta.db_table for model in models} - {"django_migrations"}),
        "scope": "Django model foreign keys on existing tables",
    }


def csv_references(root):
    hits = []
    inspected = []
    for folder in (root / "data", root / "static/data"):
        for path in sorted(folder.glob("*.csv")):
            relative = path.relative_to(root).as_posix()
            inspected.append(relative)
            with io.StringIO(decode(path.read_bytes()), newline="") as stream:
                for line, row in enumerate(csv.reader(stream), 1):
                    found = sorted(set(COURSE_IDS) & {cell.strip() for cell in row})
                    if found:
                        hits.append({"path": relative, "csv_record": line, "course_ids": found})
    return {"files_inspected": inspected, "matches": hits}


def inspect_pair():
    using = connection.alias
    courses = list(Course.objects.using(using).filter(pk__in=COURSE_IDS).order_by("pk").values())
    by_id = {row["course_id"]: row for row in courses}
    if set(by_id) != set(COURSE_IDS) or any(row["university_id"] != "UK018" for row in courses):
        raise ValueError("Both exact Cardiff Met MBA IDs are required.")
    fees = list(Tuition.objects.using(using).filter(course_id__in=COURSE_IDS).order_by("pk").values())
    fee_ids = [row["id"] for row in fees]
    sources = list(TuitionSource.objects.using(using).filter(tuition_id__in=fee_ids).order_by("pk").values())
    audits = list(TuitionUpdateAudit.objects.using(using).filter(
        Q(tuition_id__in=fee_ids) | Q(course_identifier__in=COURSE_IDS)
    ).order_by("pk").values())
    references = linked_foreign_keys({
        Course: COURSE_IDS, Tuition: fee_ids,
        TuitionSource: [row["id"] for row in sources], TuitionUpdateAudit: [row["id"] for row in audits],
    })
    primary, alternate = (by_id[cid] for cid in COURSE_IDS)
    baseline_matches = all(
        row["title"] == title and row["start_year"] == 2027 and row["start_month"] == "January"
        and row["level"] == "PG" and row["location"] == "Llandaff Campus"
        and row["is_active"] and not row["work_placement"]
        for row, title in ((primary, "MBA Master of Business Administration (Jan Start)"),
                           (alternate, "MBA (Jan Start)"))
    )
    preferred = primary if baseline_matches and primary["subject_id"] is not None and alternate["subject_id"] is None else None
    return {
        "course_rows": courses, "tuition_rows": fees, "tuition_source_rows": sources,
        "tuition_update_audit_rows": audits, "database_reference_review": references,
        "course_field_differences": {
            field: {primary["course_id"]: value, alternate["course_id"]: alternate[field]}
            for field, value in primary.items() if value != alternate[field]
        },
        "baseline_mba_identity_matches": baseline_matches,
        "provisional_canonical_candidate": preferred["course_id"] if preferred else None,
        "canonical_reason": (
            "The fuller standard MBA title and existing subject link support this provisional candidate."
            if preferred else "The stored identity or subject-link comparison requires further review."
        ),
    }


class Command(BaseCommand):
    help = "Preview duplicate January 2027 Cardiff Met MBA records and their tuition evidence."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("january-mba-preview-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True)
        path = folder / "reconciliation.json"
        report = {
            "university_id": "UK018", "run_at": now.isoformat(), "reviewed_evidence": EVIDENCE,
            "published_application_cutoff": APPLICATION_CUTOFF.isoformat(),
            "published_cutoff_reached": now >= APPLICATION_CUTOFF,
            "canonical_selection_approved": False, "database_changes": False,
            "combined_register_changed": False, "actionable_import_proposals": 0,
        }
        try:
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                report.update(inspect_pair())
            report.update(status="preview", csv_reference_review=csv_references(root))
        except (DatabaseError, OSError, ValueError, csv.Error) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc
        save_report(path, report)
        candidate = report["provisional_canonical_candidate"] or "review required"
        self.stdout.write(
            "Cardiff Met January MBA preview: 2 course rows, "
            f"{len(report['tuition_rows'])} tuition rows, provisional candidate {candidate}."
        )
        self.stdout.write("The exact start day and canonical selection need review. No database changes.")
        self.stdout.write(f"Report {path}")
