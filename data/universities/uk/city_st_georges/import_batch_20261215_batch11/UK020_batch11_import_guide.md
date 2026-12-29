# UK020 batch 11 import guide

This guarded batch contains five confirmed Bayes September 2027 MSc routes: C_UK020_126, 127, 128, 130 and 131. It does not contain C_UK020_129 or the online February-start courses C_UK020_132–133. No database write has been made by preparing this ZIP.

The courses have verified 2027/28 Home and International fees, 12-month full-time duration, and a confirmed £2,000 full-time MSc deposit. Bayes applications are rolling and close when courses fill; registration should be completed at least five days before induction. The confirmed course starts are in September 2027, outside the 10 January cutoff. Scholarship schemes are conditional/competitive and not applicant awards; the batch stores a £0 deduction, so net tuition equals gross tuition.

## Run the preview

1. Extract the ZIP into the `academy-main` project root and allow the `app/` and `data/` folders to merge. The importer implementation is organized under `app/scraping/uk/city_st_georges/commands/`, with a small Django CLI adapter under `app/management/commands/` so `manage.py` can discover the command.
2. Open a terminal in the project folder containing `manage.py` and activate your project environment.
3. Run the dry run:

```bash
python manage.py import_uk020_verified_batch11
```

Expect **5 courses and 10 tuition rows**. Check the displayed titles, amounts, September 2027 intake and £2,000 deposits. A dry run makes no database changes.

After reviewing the output, apply with:

```bash
python manage.py import_uk020_verified_batch11 --apply
```

The importer checks file hashes, the exact fixed ID scope, official route data, 2027/28 fees, deposit, scholarship and deadline facts, and existing database values before writing. If a guard fails, stop and share the full error output for review.
