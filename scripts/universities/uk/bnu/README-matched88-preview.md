# BNU matched-course intake preview

Extract the archive into the Academy project root. The command implementation is in `app/scraping/uk/bnu/commands`, with a thin Django management-command import.

Run the evidence tests and read-only preview.

```bash
python scripts/universities/uk/bnu/test_matched88_evidence.py
python manage.py preview_bnu_matched88
```

The preview rechecks 73 course, UCAS and application-policy sources. For a temporary network failure, HTTP 403 or HTTP 429, this option permits the reviewed captures within their original validity period.

```bash
python manage.py preview_bnu_matched88 --use-reviewed-source-review
```

A changed source, redirect, HTTP 404 or expired review requires another assessment. The captured review is dated 10 November 2026 and expires on 17 November 2026.

The preview validates all 205 BNU database records against the supplied export and rechecks the installed 56-receipt Brunel guard. It writes its report under `logs/bnu/matched88-preview-*/reconciliation.json`.

The reviewed evidence gives 83 past stored intakes needing separate approval for a new intake, and five advertised January 2027 course matches with passed international application dates. BNU currently limits applications to people who do not require a UK study visa. Exact applicant scope remains to be confirmed.

January 2027 application dates differ by category. The general guidance gives 23 October 2026. Applicants based in Pakistan or Bangladesh have 2 October 2026. April 2027 dates are 22 February and 1 February 2027 respectively. These dates do not override the current visa-related application restriction.

This command has no apply option. It creates zero fee, scholarship or deposit proposals and performs zero database or register writes.
