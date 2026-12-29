# Brunel Design Strategy and Innovation MA preparation

Extract the archive into the Academy project root with the existing Brunel reviews, both September fee imports and the Medicine preparation and import installed. Run the preparation from the project root.

```bash
python manage.py prepare_brunel_design_ma
```

The command checks the 52 owned fee receipts and compares the proposed September 2027 MA application code with the prior imports. It writes a read-only report under `logs/brunel/design-ma-preparation-*`. The report shows the stored January record and the proposed one-year full-time September option, including its £25,535 international first-year tuition. It preserves all 54 outstanding reasons and leaves the database and combined register untouched.

If both live checks match, the report shows `guarded_preparation_complete_import_pending`. An unavailable page, redirect, changed course projection or wrong portal heading produces `documentary_proposal_source_recheck_required`. The dated 9 November 2026 capture is valid through 16 November 2026. The portal check confirms the course and mode. Applicant capacity, scholarship eligibility and deposit terms require separate confirmation.

Occupational Therapy and Physiotherapy remain separate two-year clinical courses. Their reviewed September pages show £25,535 for the first year. Exact international availability and clinical placement classification still require review. The Sustainability alternative shares its application code with the already-owned September record.
