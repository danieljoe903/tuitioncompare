# Guarded Brunel Primary PGCE X100 import

Extract this archive into the Academy project root with the guarded Design MA import, its retry patch and the X100 preview installed.

```bash
python scripts/universities/uk/brunel/connect_x100_import.py --apply
python manage.py import_brunel_x100
```

The connector backs up the files it edits. The import preview rechecks the Brunel course and government B84/X100 listing, verifies the 53 prior fee receipts, and shows the exact record and tuition changes. The reviewed course capture is valid through 16 November 2026.

If the preview shows one proposed record, apply and verify.

```bash
python manage.py import_brunel_x100 --apply --accept-intake-change --accept-x100-mapping
python manage.py import_brunel_x100
python manage.py shell -c "exec(open('scripts/universities/uk/brunel/test_x100_import.py', encoding='utf-8').read())"
```

The mapping approval covers the corrected title, course code, overview, entry requirements, course URL and blended delivery with required school placements. Apply updates `C_UK015_36` to September 2027 and verifies £21,010 international tuition for the one-year PGCE. Scholarship eligibility and the deposit amount require applicant-specific confirmation. The comparison labels the delivery as blended.

Apply should report one changed record, 54 verified fees and 52 held. The repeat should report `already_imported` with zero changes. Course and tuition writes, source metadata and the audit receipt commit in one transaction. The original data is recorded in `recovery-before.json` under the import report folder.
