# CCCU final handoff audit preview

Extract into the Django project root containing manage.py. The command uses the existing Birkbeck exporter, BNU register checks and the CCCU September preview database guard.

```bash
python manage.py audit_cccu_handoff
```

The command checks UK017 against the original reviewed database export, including courses, tuition rows, fee receipts and scholarship records. It reads the combined Markdown and JSON progress registers and checks their prior UK counts. It writes the audit and two proposed register copies under `logs/scraping-progress/cccu-handoff-*/`. The installed database and both combined register files are read only. There is no apply mode.

The saved evidence accounts for 209 outstanding records and documents 28 candidate course IDs covering 31 September options. It retains January and duplicate evidence, campus and qualification differences, and the scholarship and offer-letter deposit notes. This preview uses the 12 November 2026 evidence and does not refresh external sources or test the Compare Tuition endpoint. Candidate amounts have no import or publishing authority.
