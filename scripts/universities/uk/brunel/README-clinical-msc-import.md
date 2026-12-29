# Guarded Brunel clinical MSc import

Extract the archive into the Academy project root with the X100 import, retry patch and clinical MSc preview installed.

```bash
python scripts/universities/uk/brunel/connect_clinical_msc_import.py --apply
python manage.py import_brunel_clinical_msc
```

The connector backs up its edits. The import preview checks each course and eVision form again against the approved September 2027 plans. The course captures are valid through 16 November 2026. Apply and verify with the following commands.

```bash
python manage.py import_brunel_clinical_msc --apply --accept-intake-changes --accept-course-changes
python manage.py import_brunel_clinical_msc
python manage.py shell -c "exec(open('scripts/universities/uk/brunel/test_clinical_msc_import.py', encoding='utf-8').read())"
```

Both passing records give two changes, 56 verified fees and 50 held. If a source fails for one record, apply writes only the passing record. The repeat checks any pending course. Once both are imported, the repeat reports `already_imported` with zero changes.

Each receipt covers £25,535 international tuition for the 2027/28 entry year of a two-year full-time MSc with required clinical placements. Scholarship and deposit amounts require applicant-specific confirmation. Each apply commits the selected course and international tuition changes with their receipts in one transaction. The import report folder contains a pre-write recovery file.
