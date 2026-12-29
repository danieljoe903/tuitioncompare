"""Check the installed Compare Tuition endpoint after applying January4. Read-only."""

from pathlib import Path
import json

from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve
from django.utils import timezone

from app.models import Course
from app.scraping.uk.cardiff_met import january4_comparison
from app.scraping.uk.cardiff_met.commands.preview_cardiff_met_january4 import load_plan
from app.scraping.uk.cardiff_met.january4_import import IDS, deadline, inspect
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only


root = Path(settings.BASE_DIR)
raw_view = (root / "app/views.py").read_bytes()
assert january4_comparison.patch(raw_view) == raw_view, "Install the comparison hook first."
plan = load_plan(root)
endpoint = resolve("/api/compare-tuition/")
factory = RequestFactory()
calls = 0


def comparison(course, **overrides):
    global calls
    query = dict(destination="UK", programme=course.level, subject=course.title,
                 comparison_basis="programme_total", **overrides)
    request = factory.get("/api/compare-tuition/", query)
    request.session = {}
    response = endpoint.func(request, *endpoint.args, **endpoint.kwargs)
    assert response.status_code == 200, (course.pk, response.status_code)
    calls += 1
    row, = [r for r in json.loads(response.content)["results"] if r["course_id"] == course.pk]
    return row


connection.ensure_connection()
with connection.execute_wrapper(read_only):
    assert all(r["state"] == "already_imported" for r in inspect(plan)), "Apply the guarded import first."
    before_cutoff = timezone.now() < deadline(plan)
    for course in Course.objects.filter(pk__in=IDS).order_by("pk"):
        row = comparison(course)
        if before_cutoff:
            assert row["fee_available"] is True
            assert row["tuition_fee"] == row["net_tuition"] == 17600
            assert row["scholarship"] == 0 and row["tuition_deposit"] is None
            assert row["fee_basis"] == "full_time_course_fee"
            assert row["eligibility_questions"] == {"scholarship": [], "deposit": []}
        else:
            assert row["fee_available"] is False and row.get("tuition_fee") is None
        wrong_intake = comparison(course, intake_month="May")
        assert wrong_intake["fee_available"] is False and wrong_intake.get("tuition_fee") is None

print(f"PASS: {calls} comparison API calls; four owned fee receipts, exact intake and live deadline checked. No database writes.")
