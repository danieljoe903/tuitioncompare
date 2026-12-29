# UK020 batch 10 import guide

This package contains a guarded Django importer and review data for two confirmed City St George’s routes: C_UK020_89 and C_UK020_91. It does not include pending route reviews. The importer has not written to your database.

## Included routes

- **C_UK020_89 — BSc (Hons) Mathematics with Data Science:** September 2027; 3 years full-time (4 with placement); 2027/28 tuition £10,050 Home and £23,150 International. UCAS equal-consideration date: 13 January 2027.
- **C_UK020_91 — BMid (Hons) Midwifery:** September 2027; 3 years full-time; 2027/28 tuition £10,050 Home and £31,940 International. City course-page application deadline: 31 January 2027.

Both deadlines fall after the 10 January cutoff. No course-specific fixed deposit is confirmed, so the importer stores NULL. No applicant-specific tuition scholarship is confirmed, so it stores a £0 deduction and net tuition equal to gross tuition. Conditional alumni discounts and NHS support are not treated as confirmed tuition deductions.

C_UK020_94 remains pending professional approval. C_UK020_95–98 and C_UK020_100 remain pending route/title confirmation.

## Install and preview

1. Extract this ZIP into the root of your `academy-main` project, allowing the `app/` and `data/` folders to merge with existing folders.
2. Activate the project virtual environment and open a terminal in the folder containing `manage.py`.
3. Run the dry-run first:

```bash
python manage.py import_uk020_verified_batch10
```

Review that preflight reports 2 courses and 4 Home/International tuition rows, and that the displayed titles, fees, and NULL deposit status are expected. The dry run makes no database changes.

Only after reviewing the preflight, apply the batch:

```bash
python manage.py import_uk020_verified_batch10 --apply
```

The importer checks the manifest hashes, fixed course IDs, source rows, verified ledger facts, deadlines, and existing database values before applying updates. If its guards fail, stop and share the complete error output for review.
