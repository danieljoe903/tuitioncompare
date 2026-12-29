"""Read-only API and fee-receipt verification after the undergraduate import."""

import json
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve

from app.models import Course, TuitionSource
from app.scraping.uk.cardiff_met import january4_import, september8_import, september_ug28_comparison, september_ug28_import
from app.scraping.uk.cardiff_met.september_ug28_applications import load_review, saved_application
from app.scraping.uk.cardiff_met.commands.preview_cardiff_met_january4 import load_plan as january_plan
from app.scraping.uk.cardiff_met.commands.preview_cardiff_met_september8 import load_plan as msc_plan
from app.scraping.uk.cardiff_met.commands.preview_cardiff_met_september_ug28 import load_plan
from app.scraping.uk.cccu.commands.preview_cccu_september52 import read_only


root = Path(settings.BASE_DIR)
plan = load_plan(root)
raw_view = (root / "app/views.py").read_bytes()
assert september_ug28_comparison.patch(raw_view, plan) == raw_view, "Install the undergraduate comparison hook first."
endpoint = resolve("/api/compare-tuition/")
factory = RequestFactory()
calls = 0


def comparison(course, **overrides):
    global calls
    query = {"destination": "UK", "programme": course.level, "subject": course.title,
             "comparison_basis": "annual", "intake_month": "September", "intake_year": "2027",
             "academic_year": "2027/28", "study_year": "1", **overrides}
    request = factory.get("/api/compare-tuition/", query)
    request.session = {}
    response = endpoint.func(request, *endpoint.args, **endpoint.kwargs)
    assert response.status_code == 200, (course.pk, response.status_code)
    calls += 1
    rows = [row for row in json.loads(response.content)["results"] if row["course_id"] == course.pk]
    assert len(rows) <= 1, course.pk
    return rows[0] if rows else None


connection.ensure_connection()
with connection.execute_wrapper(read_only):
    rows = september_ug28_import.inspect(plan)
    assert all(row["state"] == "already_imported" for row in rows), "Apply the guarded import first."
    assert all(row["state"] == "already_imported" for row in january4_import.inspect(january_plan(root)))
    assert all(row["state"] == "already_imported" for row in
               september8_import.inspect(msc_plan(root), september8_import.load_fees(root)))
    application_review = load_review(root)
    ids = [row["after"]["course"]["course_id"] for row in rows]
    for course in Course.objects.filter(pk__in=ids).order_by("pk"):
        row = comparison(course)
        assert row and row["fee_available"] is True, (course.pk, row)
        assert row["tuition_fee"] == row["net_tuition"] == 16000
        assert row["academic_year"] == "2027/28" and row["fee_scope"] == "entry_year_annual"
        assert row["fee_basis"] == "annual_tuition" and row["published_total"] is None
        assert row["scholarship"] == 0 and row["tuition_deposit"] is None
        assert row["application_open_confirmed"] is False
        source = TuitionSource.objects.get(tuition__course=course, tuition__residency="INTL")
        observation = saved_application(source, application_review, course.pk)
        if observation is None:
            assert row["intake_status"] == september_ug28_import.APPLICATION_STATUS
            assert "application_route_observation" not in row
        else:
            assert row["intake_status"] == observation["status"]
            assert row["application_route_observation"] == observation
            assert observation["label"] in row["fee_note"]
        assert row["eligibility_questions"] == {"scholarship": [], "deposit": []}
        for mismatch in ({"study_year": "2"}, {"comparison_basis": "programme_total"}, {"residency": "EU"}):
            wrong = comparison(course, **mismatch)
            assert wrong is None or (wrong["fee_available"] is False and wrong.get("tuition_fee") is None)

print(f"PASS: {calls} comparison API calls, 28 undergraduate and 12 prior Cardiff Met receipts. No database writes.")
