# Brunel Primary PGCE X100 guarded preview

Extract the archive into the Academy project root with the guarded Design MA import and retry patch installed. Run from the project root.

```bash
python manage.py preview_brunel_x100
```

The command verifies the 53 existing Brunel fee receipts and checks the exact Brunel course page and the government listing for B84/X100. It records the proposed changes to the stored `C_UK015_36` record and its international tuition in `logs/brunel/x100-preview-*/reconciliation.json`.

The proposed route is September 2027, one year full-time, with blended teaching and required school placements. The proposal uses £21,010 international tuition and leaves the applicant deposit and scholarship award unconfirmed. Sponsorship availability requires confirmation with Brunel. The proposed title, course code, intake year, delivery and details are visible for review.

A successful preview reports `preview_passed_approval_required`, one proposed record and zero changed records. Both live sources must match. Network timeouts and temporary server errors get up to three attempts. The command reports blocked evidence and individual source results in the same file. The original course capture is valid through 16 November 2026.

This is a read-only command with a local report. A later importer would require separate approval of the stored-record mapping and corrections.
