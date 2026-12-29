# UK020 batch 12 import guide

This is one guarded batch for C_UK020_134, 136, 139 and 142. It covers confirmed September 2027 routes and verified 2027/28 fee information. It does not authorize a database write until the user runs the command with `--apply`.

## What the batch stores

- C_UK020_134: Home full-time tuition £10,050/year.
- C_UK020_136: Home full-time £13,000/year and International full-time £20,000/year.
- C_UK020_139: Home part-time installment £4,426/year for three years (£13,278 total course fee).
- C_UK020_142: Home full-time £13,000/year and International full-time £20,000/year.
- For all four: 2027 September intake, corrected official course title/URL and duration; scholarship deduction £0 because no individual award is confirmed; deposit NULL because it is offer-specific/unconfirmed.
- 2027/28 source metadata is recorded on the new/updated Tuition rows. The separate part-time fees for 136 and 142 remain in the verification ledger because the database has one fee row per residency and no study-mode field.

The official pages publish only the Home and International fee categories included above. The batch deliberately does not create a separate EU price or infer one from International tuition.

## Guarded cleanup of seeded fee rows

The project seed contains old £26,500 EU and International rows for these IDs. The official course pages do not confirm separate EU fees. For the Home-only routes 134 and 139, no International tuition price is published. If `--apply` is later used, the importer removes only those exact seeded, unlinked, unprovenanced legacy rows: EU rows for all four routes, and International rows for 134 and 139. It records each removal in `TuitionUpdateAudit`. If a row differs from the expected seed values, has source metadata, has a linked scholarship, or is duplicated, preflight stops without changes. No other residency row or course is in scope.

## Run the preview first

1. Extract this ZIP into the `academy-main` project root and allow the `app/` and `data/` folders to merge. University-specific import logic stays under `app/scraping/uk/city_st_georges/commands/`; the small `app/management/commands/` adapter only makes the command discoverable by Django.
2. Open a terminal in the folder containing `manage.py` and activate the configured project environment.
3. Run the dry run:

```bash
python manage.py import_uk020_verified_batch12
```

Expected summary: **4 courses, 6 verified tuition rows**, plus the exact legacy fee rows scheduled for removal. Review all amounts, NULL deposits, and cleanup lines. The dry run makes no database changes.

After reviewing the output, apply with:

```bash
python manage.py import_uk020_verified_batch12 --apply
```

Do not apply if the dry-run output differs from the reviewed IDs, fees, or row-removal plan. Application status for C_UK020_142 is currently not open; check the official page again when running the batch.

The current application/deadline review found no fixed application or registration date from 15 December 2026 through 10 January 2027. Adult Nursing's UCAS deadline is 13 January 2027, outside that window. The other three routes use rolling postgraduate admissions/offer-specific acceptance; their deposits remain unknown.
