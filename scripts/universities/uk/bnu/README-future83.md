BNU UK016 future83 read-only review

Extract this ZIP into the Academy project root. Keep the previously installed matched88 package and its pinned source captures. This package adds files only; it does not replace that evidence or any existing command.

Run from the project root with the existing venv activated:

python scripts/universities/uk/bnu/test_future83_evidence.py
python manage.py review_bnu_future83

For a timeout, HTTP 403 or HTTP 429, explicitly allow the still-valid reviewed evidence:

python manage.py review_bnu_future83 --use-reviewed-source-review

The command has no --apply option. It checks the full 205-course baseline, the 56 Brunel receipts, source evidence and unchanged database state. Reports are saved under logs/bnu/future83-review-*/reconciliation.json. Failed or changed sources retain related holds. Original evidence expires 17 November 2026 and is never silently renewed.

Read future83-review.md for the 83-row inventory and future83-reviewed-evidence.json for the fresh public-source findings. These supplied reports did not connect to your database. The management command provides current installed database checks.

Scope: 83 September alternatives, 26 April observations, 27 January observations with passed application dates. Counts overlap. Eight placement rows need exact option binding. BNU's current UK study-visa restriction and no-visa applicant confirmations remain explicit. Generic application links do not establish acceptance. No course/fee/funding/API/frontend/scheduler/register changes are made.
