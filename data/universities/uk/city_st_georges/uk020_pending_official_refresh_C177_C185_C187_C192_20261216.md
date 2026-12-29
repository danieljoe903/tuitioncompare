# UK020 pending routes and saved batch 13 check

Reviewed 16 December 2026 (Africa/Lagos). Official university pages were rechecked. C_UK020_192 was checked through the user's reported Django importer preflight, which confirmed its saved target values and that the batch is already applied. No live database connection from this workspace was used.

## Current disposition

| Course ID | Current evidence | Deadline and financial status | Decision |
|---|---|---|---|
| C_UK020_177 | PhD/MPhil Journalism page lists only 30 September 2026, which is past. It says applications are accepted throughout the year. Duration is 2–4 years FT / 3–7 years PT. Its published fees are for 2026/27 only: Home at the UKRI rate; International £19,600 FT / £9,800 PT annually. | No 2027 intake or 2027/28 fees. No individual funding award or numeric deposit confirmed. Year-round application language does not establish a future cohort. | **Pending.** Wait for a confirmed future intake and applicable fee year. |
| C_UK020_185 | Global Health (online) MSc/PGDip/PGCert route is September 2027. The 2027/28 page says applications are not currently open. Fees for all three award levels and both Home/International categories are TBC. MSc is 36 months PT; PGDip 24 months; PGCert 12 months. | Eligible self-funded legacy alumni can qualify for a conditional 20% loyalty discount, but no applicant award is confirmed. The £2,010 talent award is tied to September 2026 entry, not this cohort. Cannot calculate net fee while gross fee is TBC. Numeric deposit and route-specific registration deadline are unpublished. | **Pending.** Wait for 2027/28 fees and applications opening; do not import a fee estimate. |
| C_UK020_187 | Maritime Law LLM January 2027 (2026/27) is confirmed. Duration 1 year FT / 2 years PT. 2026/27 fees: in-person and UK-based online FT Home £15,990 / International £23,570; PT per year Home £8,000 / International £11,790. Overseas online Home is N/A; International FT £23,570 / PT £11,790. | General postgraduate applications are rolling for most courses, but no exact Maritime Law January application or registration closing date is stated. The 4 January 2027 cutoff is for CAS issuance, not application/registration. The £5,000 LLM scholarship deadline was 16 November 2026 and has passed. No personal scholarship award or numeric deposit is confirmed; offer-letter deposit applies. | **Pending.** Confirm the exact January cohort application/registration close, applicant study mode, and offer deposit/award facts before import. |
| C_UK020_192 | User's batch 13 dry-run reported the saved course and Home fee provenance match: BSc (Hons) Computer Science with Integrated Foundation Year (G40F), September 2027, 4 Years FT; Home £10,050; scholarship £0; net Home £10,050; deposit NULL. | The official route is currently Home-student-only, so International is N/A. The repeat `--apply` reported “already applied” and made no further write. UCAS equal-consideration is 13 January 2027, outside the 10 January cutoff; it is not a final closing or registration date. | **Imported per user-reported command output.** The batch’s repeat check confirmed no EU/International rows remain. |

## Deadline screen

The project exclusion covers application/registration deadlines from 15 December 2026 through 10 January 2027 inclusive. No exact course application/registration deadline in that range was confirmed for these three pending courses. For C_UK020_187, the 4 January CAS issuance date is a visa-processing cutoff and is not treated as an application or registration deadline. The scholarship deadline of 16 November is a separate, past scholarship deadline.

## Sources checked

- [PhD/MPhil Journalism](https://www.citystgeorges.ac.uk/prospective-students/courses/research/journalism) — listed intake, ongoing applications, duration and 2026/27 fee scope.
- [Global Health (online) 2027/28](https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/global-health-online/2027) — September 2027, not-open status, TBC fees, durations and conditional alumni discount.
- [Global Health Talent Scholarship](https://www.citystgeorges.ac.uk/prospective-students/finance/funding/school-of-health-and-medical-sciences-global-health-talent-scholarship) — 2026 entry award scope.
- [Maritime Law LLM](https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/maritime-law-llm) — January 2027, duration and 2026/27 mode-specific fees.
- [Postgraduate application guidance](https://www.citystgeorges.ac.uk/prospective-students/apply/how-to-apply/postgraduate) — most PGT applications rolling; offer letter supplies the deposit and its deadline.
- [Student visa/CAS guidance](https://www.citystgeorges.ac.uk/prospective-students/apply/visas/student-visa) — 4 January 2027 is the January LLM CAS issuance cutoff.
- [City Law School Scholarship for Academic Excellence](https://www.citystgeorges.ac.uk/prospective-students/finance/funding/law-school-scholarship-for-academic-excellence) — £5,000 LLM scholarship and 16 November 2026 deadline for January intake.

No database changes were made during this official-source refresh. The database state for C_UK020_192 is recorded from the command output supplied by the user.
