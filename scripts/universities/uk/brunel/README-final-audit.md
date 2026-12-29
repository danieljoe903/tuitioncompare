# Brunel final audit

Extract the archive into the Academy project root after both clinical MSc imports have passed. The command uses the existing Brunel receipt checks and the combined register files in `logs/scraping-progress`.

Run the final audit and update both progress registers.

```bash
python manage.py audit_brunel_handoff --apply
```

Omit `--apply` to inspect the proposed register files in the audit folder first.

Expected reconciliation is 106 active records, 56 verified fee receipts, 50 held records and 178 comparison checks. The audit-date quote count depends on the saved evidence dates. The command does not refresh source evidence or write to the database. The report preserves January and September MBA holds separately.

The new `logs/scraping-progress/brunel-handoff-*` folder contains the audit, comparison output, database snapshot, outstanding review, proposed registers and, when present, the next UK university export. An apply also saves the original register files and a replacement journal.
