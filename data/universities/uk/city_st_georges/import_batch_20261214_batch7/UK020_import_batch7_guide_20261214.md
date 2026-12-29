# UK020 import batch 7 — 14 December 2026

## Scope

This guarded batch contains seven confirmed September 2027 routes: C_UK020_157, 160, 161, and 168–171. It contains 14 Home/International tuition rows for academic year 2027/28. January and unresolved records are excluded.

## What the command changes

The command updates only the listed existing, active UK020 course records: official title, duration, 2027 September intake, and official course URL. It adds or updates each course’s Home and International GBP tuition rows. Scholarship deduction is set to £0 because no individual award is confirmed. Deposit is left blank because no fixed course deposit is published; this clears unsupported seeded deposit values. Other fee years and EU tuition rows are untouched.

The batch does not add scholarship eligibility questions or claim any automatic award. Net tuition equals gross tuition until an applicant-specific award is confirmed.

## Install using File Explorer

1. Download and extract the ZIP into the project root folder (`academy-main`).
2. In the extraction prompt, allow folders to merge and replace only the included verification ledger JSON if prompted.
3. Open a terminal at the project root and activate the existing `venv312` environment.
4. Run the dry run first:

```bash
python manage.py import_uk020_verified_batch7
```

5. Review that it lists exactly seven courses and 14 tuition rows. Only after reviewing the output, apply the import:

```bash
python manage.py import_uk020_verified_batch7 --apply
```

## Integrity and deadline handling

The command verifies SHA-256 hashes for the course, tuition, and batch-ledger files. It checks the fixed seven-ID allowlist, verifies each against the original source title and reviewed official title/duration/URL, rejects duplicate IDs and tuition rows, enforces September 2027 entry, rejects any explicit application or registration date from 14 December 2026 through 10 January 2027, and rejects any default scholarship deduction or fixed deposit. It also checks that each course exists and is active and that Home/International tuition rows are not duplicated.

City’s general postgraduate policy says most applications are rolling and can close when full; the seven selected routes are September 2027 entries. No fixed course-specific application/registration cutoff within the exclusion window was found. This does not resolve the January routes, which remain pending.

## Files

- `app/management/commands/import_uk020_verified_batch7.py` — guarded dry-run/apply command
- `data/universities/uk/city_st_georges/import_batch_20261214_batch7/uk020_courses_import.csv` — seven course updates
- `data/universities/uk/city_st_georges/import_batch_20261214_batch7/uk020_tuition_import.csv` — 14 tuition rows
- `data/universities/uk/city_st_georges/import_batch_20261214_batch7/uk020_course_verification_ledger_20261214.csv` — evidence tied to this batch
- `data/universities/uk/city_st_georges/import_batch_20261214_batch7/uk020_verified_import_batch7_20261214.json` — approved ID scope and file hashes
- `data/universities/uk/city_st_georges/uk020_group_review_C151_C175_20261214.md` — complete grouped review

**No database write has been performed by preparing this package.**
