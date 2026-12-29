"""Read-only ownership and comparison API checks for Medicine and the remaining held routes."""
import json
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from django.urls import resolve

from app.management.commands.audit_birkbeck_handoff import stable_state
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.brunel import import_medicine_connector as connector
from app.scraping.uk.brunel import owned10, owned41, owned_medicine as medicine
from app.scraping.uk.brunel.commands.import_brunel_guarded10 import previous_guard

root = Path(settings.BASE_DIR)
connection.ensure_connection()
assert connector.connected(root)
factory = RequestFactory()
url = "/api/compare-tuition/"
endpoint = resolve(url)
calls = 0


def query(course, **scope):
    global calls
    params = dict(destination="UK", programme=course["level"], subject=course["title"], comparison_basis="annual")
    params.update(scope)
    request = factory.get(url, params)
    request.session = {
        "scholarship_eligibility": {"UK015": {medicine.COURSE_ID: {
            "answers": {"applicant_award_confirmed": True, "confirmed_award_amount": "10000"},
        }}},
    }
    response = endpoint.func(request, *endpoint.args, **endpoint.kwargs)
    calls += 1
    assert response.status_code == 200, response.content
    matches = [item for item in json.loads(response.content)["results"] if item["course_id"] == course["course_id"]]
    assert len(matches) == 1, (course["course_id"], matches)
    return matches[0]


def held(item):
    assert item["fee_available"] is False, item
    assert all(item.get(key) is None for key in ("tuition_fee", "scholarship", "net_tuition", "tuition_deposit")), item


with connection.execute_wrapper(readonly):
    today = medicine.today_local()
    before = stable_state()
    snapshot, state = medicine.read_state(root, today)
    previous_guard(root, today)
    owned = {row["course_id"] for module in (owned41, owned10) for row in module.load_plan(root)["records"]}
    assert len(owned) == 51 and len(snapshot["courses"]) == 106 and len(snapshot["tuitions"]) == 212
    courses = {row["course_id"]: row for row in snapshot["courses"]}
    course = courses[medicine.COURSE_ID]
    plan = medicine.load_plan(root)
    if state == "already_imported":
        owned.add(medicine.COURSE_ID)
        with patch.object(medicine, "today_local", return_value=date.fromisoformat(plan["assessment_date"])):
            item = query(course, study_year=1, intake_year=2027, intake_month="September", residency="INTL")
            assert item["fee_available"] and item["fee_verified"], item
            assert item["tuition_fee"] == item["net_tuition"] == 49395
            assert item["academic_year"] == "2027/28" and item["fee_basis"] == "tuition_year_1"
            assert item["scholarship"] == 0 and item["scholarship_calculation"]["status"] == "awaiting_confirmation"
            assert item["tuition_deposit"] is None and item["deposit_calculation"]["deadline"] is None
            assert item["eligibility_questions"] == {"scholarship": [], "deposit": []}
            for mismatch in (
                {"study_year": 2}, {"comparison_basis": "programme_total"}, {"residency": "HOME"},
                {"intake_year": [2027, 2028]}, {"intake_month": "January"}, {"study_mode": "part_time"},
                {"delivery": "online"}, {"work_placement": "true"}, {"application_status": "guaranteed"},
            ):
                held(query(course, **mismatch))
        with patch.object(medicine, "today_local", return_value=date.fromisoformat(plan["expires_on"]) + timedelta(days=1)):
            held(query(course))
    else:
        held(query(course))
    for course_id in courses.keys() - owned:
        held(query(courses[course_id]))
    assert medicine.read_state(root, today) == (snapshot, state) and stable_state() == before

print(f"PASS: {calls} comparison API calls. Medicine state {state}; {len(owned)} Brunel fee receipts, "
      f"{106 - len(owned)} held. Medicine checks use the receipt date. Database unchanged.")
