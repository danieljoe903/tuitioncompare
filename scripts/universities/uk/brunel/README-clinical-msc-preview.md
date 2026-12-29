# Brunel clinical MSc guarded preview

Extract into the Academy project root after the X100 import. The command uses the existing retry patch and Brunel source captures.

```bash
python manage.py preview_brunel_clinical_msc
```

The read-only command checks the 54 existing fee receipts and compares each live Brunel course page and exact eVision form with the reviewed evidence. It reports each course separately under `logs/brunel/clinical-msc-preview-*/reconciliation.json`. Temporary access failures get up to three attempts. The original course captures are valid through 16 November 2026.

Each proposal moves the stored January 2026 record to September 2027 and uses £25,535 annual international tuition for 2027/28, the entry year. The two-year full-time routes include required clinical placements. The fee preview covers the entry year only. Scholarship and deposit amounts require applicant-specific confirmation.

A passing record reports `preview_passed_approval_required`. A source failure blocks that record individually. The public portal heading confirms the course and full-time mode. The course page supplies the September option and fee year. The preview records individual availability as unconfirmed.
