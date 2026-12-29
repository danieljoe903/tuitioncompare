# UK020 batch 13 — C_UK020_192

This is a guarded, dry-run-first import for one route: **BSc (Hons) Computer Science with Integrated Foundation Year (UCAS G40F)**, September 2027.

## Reviewed values

- Duration: 4 years full-time, including a one-year foundation stage.
- 2027/28 Home tuition: £10,050; confirmed scholarship deduction: £0; baseline net Home fee: £10,050.
- International: N/A for this route because the official route page says it is currently available only to Home students. No International fee row is included.
- Deposit: not published for this route; represented as NULL.
- UCAS equal-consideration date: 13 January 2027 at 18:00 UK time. This is after the project’s 10 January exclusion, and is not a final course closing or registration date.
- No database write has been performed. The batch leaves `database_import_authorized=false`.

## Install and preview

Extract this ZIP into the project root (`academy-main`) and allow folders/files to merge. Then activate the project virtual environment and run:

```bash
python manage.py import_uk020_verified_batch13
```

Review the one-course, one-Home-row preflight. The importer also checks the legacy EU and International rows against the exact seeded values and will remove only those exact unproven seed rows on apply. Unexpected changes, mismatched existing fee provenance, linked scholarships, duplicates, inactive/missing course records, fee changes, or a deadline inside the excluded window stop the command. A matching Home provenance row created by this batch is accepted on a repeat dry run; once the saved batch values match, the command reports that it is already applied and makes no further writes.

Only if the dry run passes and you decide to apply it, run:

```bash
python manage.py import_uk020_verified_batch13 --apply
```

The import code is stored in `app/scraping/uk/city_st_georges/commands/`; `app/management/commands/` contains only the Django CLI adapter.
