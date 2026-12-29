# Guarded Brunel Design MA import

Extract this archive into the Academy project root after the Medicine import and Design MA preparation package are installed. Run the connector and preview from the project root.

```bash
python scripts/universities/uk/brunel/connect_design_ma_import.py
python scripts/universities/uk/brunel/connect_design_ma_import.py --apply
python manage.py import_brunel_design_ma
```

The connector backs up the source files it edits. The preview checks the exact September course and portal again using live HTTP responses. The dated evidence is valid through 16 November 2026. If both checks pass and the preview shows one proposed record, run the guarded apply and verification.

```bash
python manage.py import_brunel_design_ma --apply --accept-intake-change --accept-title-change
python manage.py import_brunel_design_ma
python manage.py shell -c "exec(open('scripts/universities/uk/brunel/test_design_ma_import.py', encoding='utf-8').read())"
```

Apply updates `C_UK015_72` to the standard one-year full-time September 2027 Design Strategy and Innovation MA. The international fee is £25,535 for the first study year. Scholarship and deposit amounts require applicant-specific confirmation. Apply should report one changed record, 53 owned fee receipts and 53 pending reviews. The repeat preview should report `already_imported` with zero changes.

The command records the original values in `recovery-before.json` in the import report folder under `logs/brunel/design-ma-import-*`. Course, international tuition, source metadata and audit changes are committed together. The new verification checks the Design MA comparison route and all held records. It validates the earlier receipts through their ownership guards.
