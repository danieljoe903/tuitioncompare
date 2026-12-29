"""Read-only X100 comparison and receipt regression."""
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
from app.scraping.uk.brunel import owned_x100 as x100
from app.scraping.uk.brunel.commands.import_brunel_guarded10 import previous_guard

root = Path(settings.BASE_DIR)
connection.ensure_connection()
factory = RequestFactory()
url = "/api/compare-tuition/"
endpoint = resolve(url)
calls = 0


def query(course, **scope):
    global calls
    params = dict(destination="UK", programme=course["level"], subject=course["title"], comparison_basis="annual")
    params.update(scope)
    request = factory.get(url, params)
    request.session = {}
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
    today = x100.today_local()
    before = stable_state()
    snapshot, state = x100.read_state(root, today)
    previous_guard(root, today)
    plan = x100.load_plan(root)
    courses = {row["course_id"]: row for row in snapshot["courses"]}
    tuition_ids = {row["id"]: row["course_id"] for row in snapshot["tuitions"]}
    owned_ids = {tuition_ids[row["tuition_id"]] for row in snapshot["sources"]}
    course = courses[x100.COURSE_ID]
    if state == "already_imported":
        receipt, = (row for row in snapshot["sources"] if row["tuition_id"] == x100.TUITION_ID)
        checked = date.fromisoformat(receipt["raw_fees"]["evidence"]["checked_on"])
        with patch.object(x100, "today_local", return_value=checked):
            item = query(course, study_year=1, intake_year=2027, intake_month="September", residency="INTL")
            assert item["fee_available"] and item["fee_verified"], item
            assert item["tuition_fee"] == item["net_tuition"] == 21010
            assert item["academic_year"] == "2027/28" and item["fee_basis"] == "tuition_year_1"
            assert item["scholarship"] == 0 and item["tuition_deposit"] is None
            assert item["delivery"] == "blended" and item["school_placements_required"] is True
            assert item["scholarship_calculation"]["status"] == "awaiting_confirmation"
            assert item["eligibility_questions"] == {"scholarship": [], "deposit": []}
            for mismatch in (
                {"study_year": 2}, {"comparison_basis": "programme_total"}, {"residency": "HOME"},
                {"intake_year": [2027, 2028]}, {"intake_month": "January"}, {"study_mode": "part_time"},
                {"delivery": "online"}, {"delivery": "on_campus"}, {"work_placement": "true"}, {"application_status": "guaranteed"},
            ):
                held(query(course, **mismatch))
        with patch.object(x100, "today_local", return_value=date.fromisoformat(plan["expires_on"]) + timedelta(days=1)):
            held(query(course))
    for course_id in sorted(courses.keys() - owned_ids):
        held(query(courses[course_id]))
    assert x100.read_state(root, today) == (snapshot, state) and stable_state() == before

print(f"PASS: {calls} comparison API calls. X100 state {state}; {len(owned_ids)} Brunel fee receipts, "
      f"{106 - len(owned_ids)} held. X100 checks use the receipt date. Database unchanged.")
