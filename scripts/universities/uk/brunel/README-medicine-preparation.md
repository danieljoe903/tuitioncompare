# Brunel Medicine MBBS guarded preparation

Extract the package into the project root containing `manage.py`. It uses the installed remaining55 review and guarded10 ownership hooks. The preview reconciles the 51 Brunel receipts and checks the Bournemouth receipt guard.

```bash
python scripts/universities/uk/brunel/test_medicine_preparation.py
python manage.py prepare_brunel_medicine --use-reviewed-source-review
```

The command writes a read-only preview to `logs/brunel/medicine-preparation-*/reconciliation.json`. The report includes exact before and proposed course and international tuition rows for C_UK015_76. A successful run reports one supported fee preparation and `guarded_preparation_complete_import_pending`.

| Field | Stored | Proposed |
| --- | --- | --- |
| Intake | September 2026 | September 2027 |
| International tuition | £44,905 | £49,395 for the first study year, 2027/28 |
| Course URL | Brunel homepage | Official Medicine MBBS page |
| UCAS code | Blank | A100 |
| Course overview | Describes an international-only course | Five-year full-time MBBS with clinical training for Home and international applicants |
| Entry requirements | Lists UCAT as required | Correct international UCAT/GAMSAT wording and link to the course requirements |
| Personal deposit quote | £5,000 legacy value | Blank pending the applicant's offer |

Brunel's published international deadline is 30 June 2027 via UCAS or the direct application route. Brunel may close direct applications earlier if places fill. The Home deadline is 15 October 2026. The public direct-application heading verifies the course identity. [Medicine MBBS](https://www.brunel.ac.uk/study/courses/medicine-mbbs)

The published MBBS deposit policy is £10,000 before an unconditional offer. Brunel sends the deadline following an offer. The personal deposit amount, deadline and balance are recorded as unknown in the preview. [Deposit policy](https://www.brunel.ac.uk/about/admissions/Deposits-and-tuition-fee-instalments)

The EU Undergraduate Bursary and Beaconhouse discount exclude MBBS. The international alumni award scope requires written confirmation because the course reference appears under Home funding and the Graduate Discount introduction describes postgraduate courses. Scholarship-page questions are included in the preview. [EU bursary](https://www.brunel.ac.uk/scholarships/eu-undergraduate-discount) · [Beaconhouse](https://www.brunel.ac.uk/scholarships/beaconhouse-school-discount) · [Graduate Discount](https://www.brunel.ac.uk/scholarships/brunel-graduate-discount)

The preview checks seven official sources against the pinned 9 November 2026 review. The fallback flag permits that evidence through 16 November 2026 for network failures or HTTP 403/429. Changed content, redirects and other HTTP failures block the affected preparation. The portal comparison reads its public heading and saves source status only.

Use the report to review the intake and course detail corrections before a separate import. The existing fee guard evidence retains its original 14 November expiry.
