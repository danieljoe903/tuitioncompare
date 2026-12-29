# Brunel Medicine MBBS guarded import

Extract the archive over the Academy project root after installing the existing Brunel guarded-ten import and Medicine preparation. The command implementation lives in `app/scraping/uk/brunel/commands`. Django discovers it through a thin wrapper in `app/management/commands`.

Run from the project root.

```bash
python scripts/universities/uk/brunel/connect_medicine_import.py
python scripts/universities/uk/brunel/connect_medicine_import.py --apply
python manage.py import_brunel_medicine --use-reviewed-source-review
```

The preview shows the course and international tuition changes for `C_UK015_76`. The course moves from September 2026 to September 2027 and receives the reviewed course URL, A100 UCAS code, clinical training summary and admissions wording. The international tuition covers year one of the five-year MBBS. The applicant's alumni award, deposit amount and deposit deadline await individual confirmation. The comparison shows £49,395 gross and net before any confirmed deduction, with a blank deposit.

```bash
python manage.py import_brunel_medicine --apply --accept-intake-change --accept-course-details --use-reviewed-source-review
python manage.py import_brunel_medicine --use-reviewed-source-review
python manage.py shell -c "exec(open('scripts/universities/uk/brunel/test_medicine_import.py', encoding='utf-8').read())"
```

Apply should show one changed record, 52 retained fee receipts and 54 pending reviews. The repeat preview should show `already_imported` and zero changes. Apply records the original rows in `recovery-before.json` and writes the comparison receipt in the same transaction as the course and tuition changes. Reports are under `logs/brunel/medicine-import-*`. The hook installer backs up the two source files it edits.

The captured evidence is dated 9 November 2026 and valid through 16 November 2026. The source review option permits the dated captures after HTTP 403, HTTP 429 or a network failure. Changed course, portal or policy evidence blocks the import. The installed verification uses the receipt date for the Medicine comparison regression. Live comparison uses the current date.
