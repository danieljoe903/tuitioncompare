"""Read-only verification against the installed Compare Tuition endpoint."""

import json
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve

from app.models import Course, TuitionSource
from app.scraping.uk.cardiff_met import september8_comparison, september8_portal
from app.scraping.uk.cardiff_met.commands.preview_cardiff_met_september8 import load_plan
from app.scraping.uk.cardiff_met.january4_import import inspect as inspect_january
from app.scraping.uk.cardiff_met.commands.preview_cardiff_met_january4 import load_plan as load_january_plan
from app.scraping.uk.cardiff_met.september8_import import APPLICATION_STATUS, TARGET_IDS, inspect, load_fees
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only


root = Path(settings.BASE_DIR)
raw = (root / "app/views.py").read_bytes()
assert september8_comparison.patch(raw) == raw, "Install the September comparison hook first."
plan = load_plan(root)
endpoint = resolve("/api/compare-tuition/")
factory = RequestFactory()
calls = 0


def comparison(course, **overrides):
    global calls
    query = {"destination": "UK", "programme": course.level, "subject": course.title,
             "comparison_basis": "programme_total", **overrides}
    request = factory.get("/api/compare-tuition/", query)
    request.session = {}
    response = endpoint.func(request, *endpoint.args, **endpoint.kwargs)
    assert response.status_code == 200, (course.pk, response.status_code)
    calls += 1
    rows = [row for row in json.loads(response.content)["results"] if row["course_id"] == course.pk]
    assert len(rows) <= 1, (course.pk, rows)
    return rows[0] if rows else None


connection.ensure_connection()
with connection.execute_wrapper(read_only):
    assert all(row["state"] == "already_imported" for row in inspect(plan, load_fees(root)))
    assert all(row["state"] == "already_imported" for row in inspect_january(load_january_plan(root)))
    for course in Course.objects.filter(pk__in=TARGET_IDS).order_by("pk"):
        row = comparison(course, intake_month="September", intake_year="2027")
        assert row and row["fee_available"] is True, (course.pk, row)
        assert row["tuition_fee"] == row["net_tuition"] == 17600
        assert row["academic_year"] == "2027/28" and row["fee_basis"] == "full_time_course_fee"
        assert row["scholarship"] == 0 and row["tuition_deposit"] is None
        raw_fees = TuitionSource.objects.get(tuition__course=course, tuition__residency="INTL").raw_fees
        observation = raw_fees.get(september8_portal.KEY)
        assert row["application_open_confirmed"] is False
        if observation is None:
            assert row["intake_status"] == APPLICATION_STATUS
            assert "application_portal_observation" not in row
        else:
            assert observation == september8_portal.observation(course.pk)
            assert row["intake_status"] == september8_portal.STATUS
            assert row["application_portal_observation"] == observation
            assert september8_portal.DISPLAY_NOTE in row["fee_note"]
        assert row["eligibility_questions"] == {"scholarship": [], "deposit": []}
        for mismatch in ({"intake_month": "January"}, {"academic_year": "2026/27"}, {"residency": "EU"}):
            wrong = comparison(course, **mismatch)
            assert wrong is None or (wrong["fee_available"] is False and wrong.get("tuition_fee") is None)

print(f"PASS: {calls} comparison API calls, eight September and four January fee receipts. No database writes.")
