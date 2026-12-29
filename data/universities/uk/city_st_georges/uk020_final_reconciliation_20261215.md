# UK020 final inventory and import reconciliation

Reconciled: 15 December 2026 (Africa/Lagos)  
University: City St George’s, University of London  
Scope: source inventory, saved verification ledger, eleven guarded import batches, pending cases, and scheduler handoff. This reconciles saved project evidence and user-provided terminal output; this workspace did not connect to the live database.

## Inventory and database evidence

| Item | Reconciled result |
|---|---:|
| Core source rows in `data/courses.csv` | 200 |
| Distinct core IDs in source | 175 |
| Research rows/IDs in `data/courses_mres.csv` | 13 / 13 |
| Unique records in the 14 Dec verification ledger CSV | 188 (175 core + 13 research) |
| Latest user-provided live database listing (14 Dec) | 188 (175 core + 13 research) |
| IDs in eleven applied guarded import batches | 64 unique course IDs, 128 Home/International tuition rows |
| Core source IDs not in those batches | 116 |

The 200 core CSV rows contain 25 duplicate rows across IDs 51–75. `C_UK020_51` repeats the same Actuarial Management title and is represented by one imported record. The remaining 24 shared IDs (`C_UK020_52–75`) map to conflicting titles and remain pending. The distinct core ID set in the saved ledger matches the 14 December user-provided database listing; however, this workspace has not queried the database independently today.

The JSON ledger preserves raw source rows: 213 entries (200 core source rows plus 13 research rows), so it should not be read as 213 distinct database courses.

## Applied import batches

The saved batch CSVs contain 11 applied guarded batches and 64 course rows representing 64 unique course IDs. Their tuition files contain 128 Home/International rows. The batch IDs have no overlap; batch 10 added C_UK020_89 and C_UK020_91.

The user supplied successful `--apply` output for each batch. This supports a **user-reported import count of 64 courses and 128 tuition rows**. Batch 8 also has a user-provided Django shell check confirming its five course records and ten tuition records. These are not an independent live database verification. The ledger import status reflects the supplied apply outputs; batch 8 retains its stronger post-import-audited label. Batches 10 and 11 are recorded as user-reported applied, not independently verified.

## Pending scope

- Keep all 24 conflicting IDs `C_UK020_52–75` pending until primary-key/title and tuition mapping are resolved.
- Keep `C_UK020_101–125` and `C_UK020_201–225` pending. They are absent from the available course CSV and live listing; do not create substitute titles or fee records.
- The other 111 source core IDs not in the eleven applied batches have not been imported in those batches. Their per-record review states remain in the verification ledger; do not treat them all as equally import-ready.
- Keep all 13 research records pending for import changes; they have a separate review report and are not included in the saved guarded batches.
- Keep `C_UK020_152`, `C_UK020_154`, and `C_UK020_167` pending until the January application/registration cutoff is confirmed, along with their individual study-mode, award, and deposit questions.
- Keep `C_UK020_177`, `C_UK020_185`, `C_UK020_187`, and `C_UK020_192` pending for unresolved intake, tuition-year, award, route-fee or deposit facts in the 176–200 follow-up.
- Preserve the exclusion: do not import a route with an application or registration deadline from **15 December 2026 through 10 January 2027 inclusive**. Record CAS, scholarship and payment dates separately.

The 50 missing IDs are tracking placeholders, not confirmed courses. They are outside the 188-record inventory totals.

**Financial follow-up C_UK020_76–83:** six exact route matches now have 2027/28 fees and September 2027 entry recorded; C_UK020_80–81 remain pending title/code reconciliation. No imports were performed in this follow-up. See `uk020_financial_followup_C76_C83_20261215.md`.

## Automatic update scheduler handoff

Daniel confirmed that the future scheduler must cover **all UK universities already scraped/reviewed**, not just UK020. The current progress register identifies UK001–UK019 as reviewed, pending or paused with outstanding cases, and UK020 as active. After UK020 review is complete, plan the UK scheduler scope for **UK001–UK020**, carrying each university’s verified source URLs, fee years, scholarship/deposit conditions, deadlines and pending status. Pending records should be monitored but not automatically overwritten or promoted to verified without source-change review.

The existing `scraper_scheduler/config.json` and `run_scraper.py` are currently a single-target Trinity College Dublin fee-scraper runner. They are not yet a multi-university UK refresh scheduler. Do not run that TCD-specific configuration as the UK scheduler. Complete UK020 first, then build and review a UK-wide scheduler for the previously scraped universities before beginning Irish university work. Do not start UK021 in this phase.

## Evidence files

- `uk020_course_verification_ledger_20261214.csv` and `.json`
- `uk020_missing_ids_pending_20261214.csv`
- `uk020_research_records_group_review_20261214.md`
- `uk020_group_review_C176_C200_20261214.md`
- `uk020_financial_match_C152_C154_C167_20261214.md`
- Saved batches under `import_batch_20261210/`, `import_batch_20261212*`, and `import_batch_20261214_batch6–batch8/`
- User-provided database listing pasted on 14 December; no fresh live query was possible in this workspace.

## 15 December financial follow-up: C_UK020_84–100
Nine records (84–88, 90, 92, 93, 99) now have official September 2027 route and 2027/28 Home/International fee matches. Baseline net remains gross because no individual tuition award is confirmed. Conditional eligible-alumni discounts are recorded as scenarios only; the Paramedic Science NHS grant and Diagnostic Radiography NHS Learning Support Fund are not tuition deductions. C_UK020_93 remains pending professional approval. C_UK020_89 and C_UK020_91 are now user-reported imported in batch 10. C_UK020_94 remains pending professional approval; C_UK020_95–98 and 100 remain pending exact route/title confirmation. Details: `uk020_financial_followup_C84_C100_20261215.md`.

## Batch 9 prepared: C_UK020_84–88, 90, 92, 99
A guarded importer and Explorer-friendly package are prepared for eight matched September 2027 routes with verified 2027/28 fees. The batch changes no database until run with `--apply`; its first command is a dry run. C_UK020_93 and the eight title/route cases remained pending at batch 9. Package: `UK020_import_batch9_20261215_explorer_upload.zip`.

## Batch 9 applied (user-reported)
The user supplied successful command output showing `import_uk020_verified_batch9 --apply` imported eight UK020 course records and sixteen Home/International tuition rows. The subsequent no-flag run was a dry run only. At the time, aggregate user-reported totals were 57 course records and 114 tuition rows across nine guarded batches. The live database was not independently queried.

## 15 December route-resolution follow-up: C_UK020_089–100
Current official 2027/28 pages resolve C_UK020_89 as the BSc Mathematics with Data Science route and C_UK020_91 as BMid Midwifery; each has route, fee and intake data matched. C_UK020_94 maps to Therapeutic Radiography with 2027/28 fees, but remains pending because professional approval is pending. C_UK020_95, 96, 97, 98 and 100 remain without an exact confirmed route. The January dates found for 89 (13 January equal consideration) and 91/94 (31 January course page) are later than the 10 January cutoff. The user reports batch 10 imported 89 and 91, and the repeat dry run passed; 94 remains pending professional approval. Detailed review: `uk020_route_resolution_C89_C100_20261215.md`.


## Batch 10 applied (user-reported)

The user supplied successful `python manage.py import_uk020_verified_batch10 --apply` output for C_UK020_89 and C_UK020_91: 2 course records and 4 Home/International tuition rows imported. A subsequent no-flag dry run passed for both records. This is recorded as user-reported, not independently confirmed against the live database. Aggregate user-reported totals across eleven batches are now 64 course records and 128 tuition rows. The two routes carry 2027/28 fees, £0 scholarship deductions, and NULL deposits where no fixed amount was verified.


## Batch 11 prepared: C_UK020_126–128, 130–131

Five Bayes September 2027 routes have current 2027/28 Home/International fees, 12-month full-time duration, and £2,000 full-time deposit confirmed. Applications are rolling and the registration requirement is at least five days before September induction, outside the 10 January cutoff. Conditional scholarships remain unawarded; batch values use £0 deductions and gross net tuition. A guarded importer and one Explorer-friendly ZIP were prepared; the user subsequently reported successful `--apply` and repeat dry-run output for all five courses and ten tuition rows. C_UK020_129 remains pending; C_UK020_132–133 remain separate February 2027 online routes for further fee/deadline reconciliation.


## Batch 11 applied (user-reported)

User supplied successful `python manage.py import_uk020_verified_batch11 --apply` output for C_UK020_126, 127, 128, 130 and 131: 5 course records and 10 Home/International tuition rows imported. The following no-flag run passed as a dry run. Aggregate user-reported count is 64 course records and 128 tuition rows across eleven batches. Live database was not independently queried.


## Online February routes reviewed: C_UK020_132–133

Official route, intake, full-course tuition, deposits, conditional award rules and application dates were checked. Application deadlines are 29 January (Global Finance online) and 17 January (Global MBA Online), both after the 10 January cutoff. Both remain pending: fee model does not distinguish whole-course from annual pricing; Global Finance registration day is not confirmed; the Global MBA payment schedule has August and December 2026 installments requiring clarification. No import or DB changes. See `uk020_online_routes_followup_C132_C133_20261215.md`.


## 15 December group reconciliation: C_UK020_134–142

Four September 2027 routes have confirmed route and financial data. Batch 12 handles 136 and 142 with paired Home/International fees and 134/139 as Home-only without inventing International amounts. The current 142 page says applications are not open yet; recheck when executing. Adult Nursing UCAS deadline is 13 January 2027, outside the 10 January exclusion date. Deposits are offer-specific/unknown, no individual awards are confirmed, and baseline net equals gross. C_UK020_135, 137, 138, 140 and 141 remain pending/mismatched. Full review: `uk020_group_reconciliation_C134_C142_20261215.md`; updated ledger snapshot: `uk020_course_verification_ledger_20261215.csv`.


## Batch 12 prepared (not applied)

Prepared one guarded batch for C_UK020_134, 136, 139 and 142: four September 2027 course rows and six official Home/International tuition rows. It supports Home-only fees, records 2027/28 fee provenance, stores £0 scholarship deduction and NULL deposit, and has guarded cleanup for exact legacy EU/unpriced-International seed rows with audit records. The files are in the correct City St George’s university folder; only the thin Django command adapter is in the global management command discovery folder. ZIP: `import_batch_20261215_batch12/UK020_import_batch12_20261215_explorer_upload.zip`. No live DB access or import was performed. Use the provided dry run first; inspect its planned legacy fee removals before `--apply`.

## 16 December pending-case follow-up: C_UK020_135, 137, 138, 140 and 141

All five records remain out of import. C_UK020_135 matches a 15-credit short module rather than an MSc and its short-course application deadline is 20 December 2026, inside the 15 Dec–10 Jan exclusion window. C_UK020_137 is undergoing redevelopment and is not open for applications. C_UK020_138 is a PGCert/MSc award mismatch; the separate Professional Practice route is suspended for 2027/28. C_UK020_140 (Applied Biomedical Science MSc) is listed as suspended until further notice; scholarship dates are logged separately and do not establish a course application deadline. C_UK020_141 (Applied Nutrition) has confirmed 2027/28 fees, duration and Sep 2027/Jan 2028 starts, but remains pending because the precise Jan 2027 application/registration cutoff is unpublished; its 20 Dec 2026 CAS deadline is not treated as the course deadline. No database changes or import package were made. See `uk020_pending_followup_C135_C141_20261216.md` and the updated `uk020_course_verification_ledger_20261216.csv`.

## Batch 12 applied and post-import verified (user-reported)

The user supplied successful `import_uk020_verified_batch12 --apply` output for C_UK020_134, 136, 139 and 142: 4 course records and 6 verified Home/International tuition rows imported, with 6 guarded legacy rows removed and audited. The user then ran `app/scraping/uk/city_st_georges/commands/verify_uk020_batch12.py`; all four course checks passed and the audit reported 6 expected removal entries. This raises the user-reported UK020 total across 12 applied batches from 64 to **68 course IDs and 136 tuition rows**. It remains user-reported evidence rather than an independent live query from this workspace.

## 16 December pending-case follow-up: C_UK020_177, 185, 187 and 192

All four remain pending and unauthorized for import. C_UK020_177’s official PhD/MPhil Journalism page still lists only the past 30 September 2026 intake; no 2027 start or 2027/28 fee is published. C_UK020_185 has a confirmed September 2027 Global Health online route and duration, but 2027/28 Home/International fees are TBC and applications are not open. C_UK020_187 has January 2027 Maritime Law tuition and duration verified; the 4 January date is CAS issuance only, scholarship deadline 16 November has passed, and exact course application/registration closure and deposit remain unconfirmed. C_UK020_192 maps to the four-year integrated-foundation BSc G40F; the Home fee is confirmed but International fee scope for this route remains unconfirmed, and UCAS equal consideration is 13 January (after the 10 January cutoff). No database changes or import package were made. See `uk020_pending_followup_C177_C185_C187_C192_20261216.md` and the updated `uk020_course_verification_ledger_20261216.csv`.

## 16 December verification refinement: C_UK020_192 and follow-up questions

An additional official-source check resolved C_UK020_192’s fee scope: the Computer Science Foundation 2027/28 page says the G40F route is currently available only to Home students. The route’s 2027/28 Home fee is £10,050; International is not applicable to this route. The programme specification confirms the integrated BSc award. The UCAS equal-consideration date is 13 January 2027 at 18:00 UK time, after the 10 January exclusion. A numeric deposit is not published and should remain NULL. The route is now a candidate for a guarded import batch; it has not been imported or authorized.

No new public evidence resolved future 2027 Journalism intake/fees (177), Global Health 2027/28 fees/opening (185), or Maritime Law January course application/registration cutoff and deposit (187). Exact university questions are prepared in `uk020_remaining_questions_followup_20261216.md`; no messages have been sent. Updated ledger remains `uk020_course_verification_ledger_20261216.csv`.


## Batch 13 applied and repeat-run guard corrected (user-reported, 16 December 2026)

The user supplied successful `import_uk020_verified_batch13 --apply` output for C_UK020_192: one Home tuition row at £10,050 for 2027/28, £0 confirmed scholarship deduction, £10,050 net Home fee, NULL deposit, and removal of the exact seeded EU and International legacy rows. The route is Home-student-only; International is N/A. A subsequent dry run failed because the importer treated its own saved Home tuition provenance as external. The updated importer accepts only the exact provenance generated by this batch and reports “already applied” without further writes when the saved data matches. This workspace has not independently queried the user's database.


## 16 December official-source refresh: C_UK020_177, 185, 187 and 192

The official pages were refreshed for the three unresolved cases. C_UK020_177 remains pending because the Journalism research page still lists only the past September 2026 intake and 2026/27 fees. C_UK020_185 remains pending because all 2027/28 fees are TBC and applications are not open. C_UK020_187 remains pending because the exact January application/registration close, mode-specific applicant facts, and numeric offer deposit are not published; the 4 January date is a CAS issuance cutoff, not an application deadline. No confirmed application/registration deadline in the 15 Dec–10 Jan exclusion window was found for those three. The user-provided batch 13 preflight for C_UK020_192 confirms the saved September 2027 four-year route and Home fee/provenance; the batch reports already applied with no re-import required. No database mutation was made during this review. Detailed evidence: `uk020_pending_official_refresh_C177_C185_C187_C192_20261216.md`.
