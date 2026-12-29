# CCCU September 2027 read-only preview

Extract the package into the Django project root that contains manage.py. Merge the directory structure with the existing project.

```bash
python manage.py preview_cccu_september52
```

The command checks the 209 active UK017 IDs and the reviewed course fields for the 52 selected records before and after fetching public pages. It writes a JSON report under `logs/cccu/september52-preview-*/`. It performs no course, tuition, scholarship, deposit, comparison or register writes. It has no apply mode.

- Course details include the pinned title, qualification, intake, duration, campus, mode and delivery when stated. Proposed course field changes are documentary.
- UCAS checks bind provider C10 and the exact 2027 option by course code, qualification, location, duration, study mode and placement. A listed international vacancy before the equal-consideration deadline does not establish individual visa sponsorship, a CAS deadline or a guaranteed place.
- A matched direct form corroborates the course and September start. Its international window remains pending. Missing links, changed details and failed requests stay visible in the report.
- A UCAS international fee is recorded as an observation for a later fee review. The preview does not approve or publish tuition, a scholarship deduction, net tuition or a deposit.
- The 157 other active UK017 records, including the January records, are outside the September preview.

## If the public sources time out

```bash
python manage.py preview_cccu_september52 --use-reviewed-source-review
```

This still tries live sources first. Network failures, HTTP 403 and HTTP 429 can use the
hash-verified results captured on 12 November 2026 for up to seven days from capture.
Reports retain the actual capture and expiry timestamps and distinguish dated UCAS
vacancy evidence from current live checks. Source mismatches, redirects and other HTTP
errors still require rechecks. No fee, funding or import authority comes from dated evidence.
