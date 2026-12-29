"""Complete the encoded-session omission in the MBA reference inventory."""
from datetime import timezone as utc
from pathlib import Path

from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.utils import timezone

from app.scraping.uk.bcu.duplicate_references import readonly
from ..mba_session_review import review_sessions
from .import_cardiff_met_january4 import save_report
from .preview_cardiff_met_january_mba import inspect_pair, csv_references
from .review_cardiff_met_mba_references import targets_for, scan_database


class Command(BaseCommand):
    help = "Read-only MBA session, database-link and CSV-reference check; no retirement or fee import."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        now = timezone.now().astimezone(utc.utc)
        folder = root / "logs/cardiff-met" / now.strftime("mba-sessions-%Y%m%dT%H%M%S%fZ")
        folder.mkdir(parents=True)
        path = folder / "reconciliation.json"
        report = {
            "university_id": "UK018", "run_at": now.isoformat(), "status": "review",
            "database_changes": False, "retirements": 0, "retirement_approved": False,
            "combined_register_changed": False, "live_admissions_check_performed": False,
            "scope": "Point-in-time reference review. Repeat reference checks inside any future guarded retirement.",
        }
        try:
            engine = settings.SESSION_ENGINE
            if engine not in ("django.contrib.sessions.backends.db", "django.contrib.sessions.backends.cached_db"):
                raise ValueError("Configured session engine is not database-backed; its storage requires separate review.")
            if settings.SESSION_SERIALIZER != "django.contrib.sessions.serializers.JSONSerializer":
                raise ValueError("A custom session serializer requires separate review; it will not be executed.")
            connection.ensure_connection()
            with connection.execute_wrapper(readonly):
                if Session._meta.db_table not in connection.introspection.table_names():
                    raise ValueError("Configured database session table is absent; session coverage is unconfirmed.")
                pair = inspect_pair()
                report["pair"] = pair
                extended = scan_database(targets_for(pair))
                rows = Session.objects.using(connection.alias).values_list("session_data", "expire_date").iterator(chunk_size=200)
                report["session_reference_review"] = review_sessions(rows, targets_for(pair), now, SessionStore().key_salt)
                # Only the previously recorded encoded-session omission is covered here.
                extended["omissions"] = [x for x in extended["omissions"] if x.get("model") != "sessions.Session"]
                report["extended_database_reference_review"] = extended
                if inspect_pair() != pair:
                    raise ValueError("MBA pair or declared foreign-key references changed during review.")
            report["csv_reference_review"] = csv_references(root)
            report["session_reference_review"]["configured_backend"] = engine
            if engine.endswith("cached_db"):
                report["session_reference_review"]["cache_note"] = "Database copy reviewed; cache-only divergence was not inspected."
                report["session_reference_review"]["blockers"].append("cache_divergence_not_inspected")
                report["session_reference_review"]["active_session_reference_check_passed"] = False
            report["status"] = "session_check_passed" if report["session_reference_review"]["active_session_reference_check_passed"] else "session_review_required"
        except (DatabaseError, OSError, ValueError) as exc:
            report.update(status="blocked", reason=str(exc))
            save_report(path, report)
            raise CommandError(f"{exc} Report {path}") from exc
        save_report(path, report)
        self.stdout.write(f"MBA session review: {report['status']}. No database changes or retirements.")
        candidate = pair["provisional_canonical_candidate"] or "requires review"
        self.stdout.write(f"Provisional canonical candidate: {candidate}. Inspect all reference findings before retirement.")
        self.stdout.write(f"Report {path}")
