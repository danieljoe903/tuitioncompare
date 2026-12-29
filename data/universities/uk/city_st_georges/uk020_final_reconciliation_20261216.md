# UK020 final reconciliation and scheduler handoff

**Reconciled:** 16 December 2026 (Africa/Lagos)  
**University:** City St George’s, University of London (UK020)  
**Status:** inventory and recorded import outcomes reconciled; pending and missing cases retained.

## Evidence basis and limitations

This report reconciles the source ledger, official-source reviews, successful import outputs supplied by Daniel, and the latest full database course listing supplied on 14 December 2026. This workspace has no connection to Daniel’s live database, so current database totals are not independently queried. The later batch 12 and 13 command output confirms those individual course updates; batch 12 also has a successful verification script, and batch 13’s repeat preflight confirmed the target course/fee/provenance already matched.

## Inventory and import totals

- Core source file: 200 rows representing **175 distinct course IDs**.
- Research source: **13 IDs**.
- Latest full user-provided database listing (14 December): **188 existing courses** — 175 core plus 13 research.
- Successful user-reported guarded imports across batches 1–11: **64 distinct course IDs** and **128 fee-row upserts**.
- Batch 12: **4 courses**, **6 verified Home/International fee rows**; the user also supplied a passing Django-shell post-import audit. Six exact legacy seed rows were removed and audit-logged.
- Batch 13: **C_UK020_192**, one Home tuition row. The user’s output confirms the already-applied values and matching provenance; two exact legacy EU/International seed rows were removed. The repeat `--apply` was a no-op.
- Total across the 13 reported batches: **69 course IDs** and **135 verified fee-row upserts**. This is an operation total, not a live count of currently stored tuition rows; guarded cleanup removed 8 legacy rows across batches 12 and 13.

No full database course listing newer than 14 December was supplied. Based on the 188-item inventory, the 69 imported records leave **119 existing records not imported**: 106 core IDs and all 13 research IDs. They retain their individual verified, pending, collision, or follow-up states in the ledger.

## Pending and missing scope

- **Missing-ID placeholders:** C_UK020_101–125 and C_UK020_201–225 (50 IDs) were absent from both the source export and the latest supplied database listing. Keep them pending; do not create course records from ID gaps. These 50 placeholders are separate from the 188 existing-course inventory.
- **Title/ID collisions:** C_UK020_52–75 (24 IDs) remain pending because official route pages do not determine which duplicate source record owns each tuition row. C_UK020_51 is an additional duplicate source row. Leave ambiguous title/fee assignments unimported.
- **C_UK020_177:** PhD/MPhil Journalism page still lists only 30 September 2026 and 2026/27 fees. No future 2027 intake/fee is confirmed.
- **C_UK020_185:** Global Health online lists September 2027, but applications are not open and all 2027/28 fees are TBC.
- **C_UK020_187:** Maritime Law LLM January 2027 route and 2026/27 fee/duration are confirmed; exact cohort application/registration cutoff and numeric deposit remain unpublished. The 4 January date is a CAS issuance cutoff, not an application/registration deadline.
- **C_UK020_192:** user-reported batch 13 check confirms BSc (Hons) Computer Science with Integrated Foundation Year (G40F), September 2027, four years FT, Home-only route, Home fee £10,050, scholarship deduction £0, net Home £10,050, and deposit NULL. International is N/A; no EU/International fee row remains. Its UCAS equal-consideration date is 13 January 2027 at 18:00 UK time, outside the project’s 10 January exclusion; this is not a final registration cutoff.
- Other pending and route-mismatch cases stay at the states recorded in the verification ledger, including the January deadline and course/title financial follow-ups.

## Deadline rule

Exclude any course whose **application or student-registration deadline** falls from 15 December 2026 through 10 January 2027 inclusive. Do not treat a scholarship deadline or CAS/visa cutoff as a course application/registration deadline. If the exact application/registration deadline is unknown, keep the record pending where the ledger requires confirmation.

## Scheduler handoff

Daniel’s instruction is to build the automatic update scheduler for all UK universities already scraped/reviewed, UK001–UK020, including records with open cases. Unresolved records should be watch-only until current official evidence is checked. The existing `scraper_scheduler` runner is TCD-specific and does not provide a UK-wide refresh. Proceed to design/review the UK-wide scheduler after this UK020 reconciliation, then continue to Ireland. Do not begin UK021 in this phase.

## Supporting project records

- `data/universities/uk/city_st_georges/uk020_course_verification_ledger_20261216.csv`
- `data/universities/uk/city_st_georges/uk020_pending_official_refresh_C177_C185_C187_C192_20261216.md`
- `data/universities/uk/city_st_georges/uk020_inventory_reconciliation_20261214.md`
