# UK automatic database refresh

The weekly task covers **UK001–UK013 and UK015–UK020** and runs on Mondays at 02:00 local time. UK014 (Bournemouth) is temporarily paused because its current official source checks returned HTTP 403. Its adapter and records remain available for a later manual recheck. UK021 and later are excluded.

## Live adapters

UK001 keeps its dedicated Abertay workflow. UK002–UK020 now have adapters in their existing university folders, connected to the weekly runner. Those adapters fetch saved official course/fee source URLs and update:

- Source-verified annual tuition when exact course and residency matches are found, updating `TuitionSource` academic-year/source metadata and creating a `TuitionUpdateAudit` entry when the value changes.
- Course duration when the official page title and a single duration are unambiguous.
- An International tuition deposit when a course page states one unconditional numeric amount; general or applicant-specific policies remain untouched.
- A successful check timestamp on every verified tuition source row, including rows whose published amount is unchanged.
- Only active courses with a tuition source carrying explicit saved verification evidence enter the automatic course refresh. This includes the shared `raw_fees["verified"] = true` marker and known reviewed-import markers (final-fee flags, explicit verified amount fields, approved fee methods, structured guarded-import evidence, Bournemouth's dated/hash-bound source receipts, and Buckinghamshire New's exact reviewed importer scopes). A non-empty fee, URL, or year alone is not enough. Other courses/tuition rows are skipped and do not inflate pending counts.
- The generic comparison catalogue applies the same saved verification-marker check. University-specific guarded comparison routes continue to validate their exact reviewed course and fee snapshots. A university is not treated as verified wholesale.
- The 25 December 2026 run found 39 Bournemouth and 16 Buckinghamshire New tuition-source rows with those guarded provenance shapes. Canterbury Christ Church and Cardiff University had no `TuitionSource` rows in the live database audit output supplied for reconciliation; no marker is fabricated for them. They need a verified fee-source import before the scheduler can update their course fees.

If the source URL is outside the university's HTTPS domain, the page fails, the fee basis is unsupported, provenance is not verified, or matching is ambiguous, the field is reported as pending and left unchanged. The shared parser will not guess. It does not rerun static reviewed batch imports.

Scholarship refreshes run separately from tuition/duration refreshes, so a scholarship-page failure cannot roll back valid fee changes. The shared year-aware writer stores separate award records by academic year and an audit trail. It changes a universal tuition deduction only for a confirmed fixed, unconditional award with exact course and residency scope. Conditional, competitive, and maximum awards remain in `ScholarshipRule` for profile-aware calculation; they are not subtracted from every student's fee. An explicitly confirmed no-offer result can withdraw that year's offer and clear only tuition deductions linked to it. A failed, missing, or ambiguous page leaves stored values unchanged.

Each UK001–UK020 university folder has a `scholarship_refresh_adapter.py` with official scholarship/funding source URLs. The scheduled runner invokes UK001–UK013 and UK015–UK020; UK014 remains available for manual rechecks. The bounded shared extractor follows same-domain scholarship links and can save year-specific offers when the official page explicitly confirms the target year, tuition amount, and study level. The adapter contract is documented in `app/scraping/uk/refresh/SCHOLARSHIP_ADAPTER_CONTRACT.md`.

Eligibility, course scope, application/competition status, study-year coverage, and stacking are not guessed. If those rules cannot be completely mapped, the award is saved as unverified/pending and does not change tuition deductions or net fees. Failed pages, ambiguous amounts, and awards missing from refreshed source pages are also reported as pending; they do not become £0 or get silently withdrawn. A university-specific rule can update a deduction only after its full conditions and year scope are confirmed.

Each scheduled run writes updated fields and pending reasons under `logs/uk-database-refresh/`. Pending records do not block successful updates for other records or universities. School-specific parser improvements belong in `app/scraping/uk/<university>/refresh_adapter.py`; the shared extractor lives in `app/scraping/uk/refresh/verified_source_adapter.py`.

Every scheduled run report includes the exact scheduled scope, the paused UK014 reason, and separate course/fee and scholarship pending cases. A successful unchanged fee check still refreshes that row's `TuitionSource.checked_at` timestamp.

## Run once

From the project root with the configured Python environment and database available:

```powershell
python manage.py update_uk_database --university-ids UK001,UK002,UK003,UK004,UK005,UK006,UK007,UK008,UK009,UK010,UK011,UK012,UK013,UK015,UK016,UK017,UK018,UK019,UK020
```

The command applies supported updates automatically; it has no separate `--apply` flag. Reports are written under `logs/uk-database-refresh/`.
Every scheduled run report includes the exact UK001–UK013 and UK015–UK020 scope, records UK014 as paused, and separates course/fee pending cases from scholarship pending cases. A successful unchanged fee check still refreshes that row's `TuitionSource.checked_at` timestamp.

To run one institution:

```powershell
python manage.py update_uk_database --university-ids UK002
```

## Install the weekly Windows task

From PowerShell in the project root, run the setup script. It performs one immediate update first; if that succeeds, it installs the weekly task unless the same task already points at this project:

```powershell
.\scraper_scheduler\setup_uk_auto_refresh.ps1
```

The script checks the project root, virtual environment, database command, and exact scheduled scope. It runs one refresh for UK001–UK013 and UK015–UK020 first; UK014 is explicitly paused. If the initial refresh fails, it does not install the task. It does not replace an existing task that points somewhere else; inspect that task before changing it. To install without an immediate refresh, pass `-SkipInitialRefresh`.

## Run on PythonAnywhere

PythonAnywhere uses Linux scheduled tasks, so the Windows PowerShell setup scripts do not apply there. Use `pythonanywhere_weekly.py` as the scheduled-task entry point. PythonAnywhere's task page schedules daily or hourly tasks; this wrapper checks `Africa/Lagos` time and launches the database refresh only on Mondays.

1. Upload/extract the project on PythonAnywhere and configure its database connection and environment variables.
2. Create/activate the project's PythonAnywhere virtualenv and install `requirements.txt` into it.
3. In a PythonAnywhere Bash console, enter the project root and run `python manage.py check`. Ensure its configured database is the intended live database.
4. In **Tasks**, add a daily task for **01:00 UTC** (02:00 in Lagos) using the absolute command below. Replace `<username>` and `<project-path>` with the actual paths on the account:

   ```bash
   /home/<username>/.virtualenvs/<venv-name>/bin/python /home/<username>/<project-path>/scraper_scheduler/pythonanywhere_weekly.py
   ```

The wrapper starts `manage.py update_uk_database` for UK001–UK013 and UK015–UK020, records the output under `logs/uk-database-refresh/pythonanywhere/`, and uses a lock to avoid overlapping runs. The status file also records UK014 as paused and why. A non-Monday invocation exits without touching the database. To run a one-off refresh manually, use the same virtualenv interpreter with the configured IDs from the project root; add UK014 only after its official sources can be revalidated.
Its `last-status.json` mirrors the Django report's `success` or `partial` result and includes pending counts, so a partial run is not labelled as a complete success.

The task runs against the database configured in that PythonAnywhere deployment. It does not copy a local database to PythonAnywhere or configure the account's task for you. Check that the account plan includes scheduled tasks; PythonAnywhere limits availability and task counts by account type.

## Failure and pending handling

Each university's updates use a separate transaction. A failed adapter is rolled back and listed as pending while successful universities still commit. If one record cannot be parsed or matched, that field remains unchanged and is included in the run report.
