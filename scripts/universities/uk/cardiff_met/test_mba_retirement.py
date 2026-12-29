"""Run through manage.py shell after apply; performs no database writes."""
import io
from django.core.management import call_command
from django.conf import settings
from django.db import connection
from pathlib import Path
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.cardiff_met.mba_retirement import (
    financial_state, expected_after, load_baseline, load_receipt, db_review, verify_importer_rejection,
)

root = Path(settings.BASE_DIR).resolve()
connection.ensure_connection()
baseline = load_baseline(root)
receipt = load_receipt(root, baseline)
assert receipt, "Owned signed retirement receipt is required."
before, _, _ = db_review()
assert financial_state(before) == expected_after(baseline), "Retired MBA or retained tuition history drifted."
with connection.execute_wrapper(readonly):
    call_command("retire_cardiff_met_mba_duplicate", stdout=io.StringIO())
    result = verify_importer_rejection()
after, _, _ = db_review()
assert financial_state(before) == financial_state(after)
assert result["main_csv_guard_rejects_duplicate"] and result["topup_guard_rejects_duplicate"]
print("PASS: signed retirement receipt, canonical MBA retained, duplicate inactive, all four tuition rows preserved, CSV importer rejection and read-only repeat. No comparison API requests or source refresh.")
