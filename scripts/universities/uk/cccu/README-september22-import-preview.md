# CCCU September 2027 read-only fee import preview

Extract into the Django project root that contains manage.py. This uses the read-only database guard already installed with the CCCU September 52 preview.

```bash
python manage.py preview_cccu_september22_import
```

The command uses the 12 November 2026 reviewed evidence and queries current course and tuition rows for these 22 UK017 IDs. The report includes before values, any course-field differences or duplicate tuition rows, and a documentary candidate for each matching course. It writes a JSON report under `logs/cccu/september22-import-preview-*/reconciliation.json`.

The proposed £17,750 annual fee is scoped to the university's non-EEA entrant category. £16,250 is a conditional illustration for eligible students who receive the £1,500 reduction. The report leaves confirmed award and net tuition unset. Deposit amount and deadline depend on the offer letter. The individual university fee pages were still being finalised at review, so each record retains that blocker. The preview uses dated evidence and does not fetch current vacancies or issue a new source verification. It has no apply mode and writes no database, Compare Tuition or progress-register changes.
