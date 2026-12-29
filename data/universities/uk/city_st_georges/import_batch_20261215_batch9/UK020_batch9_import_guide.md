# UK020 batch 9 import guide

This guarded batch covers only these eight matched September 2027 routes:

- C_UK020_84–88
- C_UK020_90
- C_UK020_92
- C_UK020_99

It updates each course's official title, 2027 intake, standard full-time duration, and official course URL, plus Home and International 2027/28 tuition. It stores no scholarship deduction because no applicant-specific tuition award is confirmed. Any unconfirmed deposits are stored as NULL. EU tuition rows and scholarship eligibility content are not changed.

C_UK020_93 is excluded because its Diagnostic Radiography programme is awaiting professional approval. C_UK020_89, 91, 94–98, and 100 remain pending because their title/route mapping is unresolved or no exact current route was confirmed. The January deadline cases remain outside this batch.

## Install

Extract the ZIP into the `academy-main` project folder and allow the existing `app` and `data` folders to merge. The ZIP preserves the required relative paths.

## Preview first

From the project root, activate the project's `venv312` environment, then run:

```bash
python manage.py import_uk020_verified_batch9
```

The default run performs preflight only and makes no database changes. Review every course, tuition, duration, and unknown-deposit line. The command stops on changed batch hashes, unexpected route or fee data, an application/registration deadline from 15 December 2026 through 10 January 2027, missing/inactive courses, duplicate tuition rows, or unexpected existing tuition/scholarship state.

Only if the dry-run output matches the reviewed batch, apply it with:

```bash
python manage.py import_uk020_verified_batch9 --apply
```

The importer uses a database transaction. It does not update the database during dry-run. Do not use `--apply` if the preflight raises an error or differs from the listed reviewed values.

## Financial values

Home tuition is £10,050 for all eight routes. International tuition is £23,360 for C_UK020_84–87; £23,150 for C_UK020_88 and 90; £21,330 for C_UK020_92; and £20,380 for C_UK020_99. Baseline net equals tuition. Conditional alumni discounts are not applied. Deposits remain unknown/NULL.
