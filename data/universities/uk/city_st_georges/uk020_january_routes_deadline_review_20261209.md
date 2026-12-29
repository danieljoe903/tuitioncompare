# UK020 January 2027 routes: deadline verification (first pass)

**Review date:** 9 December 2026  
**Window rule:** hold any verified course application or registration deadline from 9 December 2026 through 10 January 2027 inclusive.  
**Status:** first-pass verification completed for all 33 stored January records; unresolved route cases retained.  
**Database changes/imports:** none.

## Deadline rules used

City says most postgraduate courses have no fixed application deadline and operate on rolling admissions, closing when full. Registration invitations are typically sent to students with a firmly accepted unconditional offer 4–6 weeks before course start. That is not a fixed registration deadline. CAS issuance cutoffs and scholarship deadlines are recorded separately from application and registration deadlines.

Official sources: [Postgraduate application process](https://www.citystgeorges.ac.uk/prospective-students/apply/how-to-apply/postgraduate), [registration FAQ](https://studenthub.citystgeorges.ac.uk/new-students/registration-and-enrolment/registration-and-re-registration/frequently-asked-questions-about-registration), [January 2027 CAS dates](https://www.citystgeorges.ac.uk/prospective-students/apply/visas/student-visa).

## Results

| Finding | Records | Deadline decision |
|---|---|---|
| January 2027 LLM entry confirmed | C_UK020_148, C_UK020_187, C_UK020_197 | CAS cutoff 4 Jan 2027 is inside the window. No fixed course application or registration cutoff was located; hold these international January routes pending Admissions confirmation. |
| January 2027 general Advanced Clinical Practice entry confirmed, but stored specialization/duration mismatches | C_UK020_196 | The apprenticeship route needs at least 8 weeks processing. No fixed deadline or start-day registration date was located; the saved “Musculoskeletal”, one-year route is not the published general three-year part-time route. |
| Application date outside the window, but stored intake is wrong and registration payment date is past | C_UK020_133 | Global MBA online starts 24 Feb 2027; final application deadline 17 Jan 2027 (after cutoff); the listed first instalment to complete registration was due Aug 2026 (past). Do not import the saved January route. |
| Future or different cohort, not January 2027 | C_UK020_60, 69, 70, 126, 127, 128, 130, 131, 143–150, 164, 165 | Current pages show August/September 2027 for the applicable routes. For MSc Occupational Therapy and Physiotherapy, the UCAS equal-consideration deadline is 13 Jan 2027, after the Jan 10 cutoff. |
| Alternative or unresolved exact route | C_UK020_75, 129, 132, 163, 183–186, 198–200 | No current exact January entry/registration date confirmed; see row-level notes. Keep each held. |

There are **zero confirmed course application deadlines** and **zero confirmed student registration deadlines** inside the 9 Dec–10 Jan window among the saved January records. Three confirmed January LLM routes have a **CAS issuance cutoff of 4 Jan**, which is inside the window but is not an application or registration cutoff. Two standalone Genomic Medicine modules have one-month application cutoffs inside the window: 13 Dec 2026 for the 13 Jan KCL module and 27 Dec 2026 for the 27 Jan City module. These dates are inferred from the official one-month-before rule and apply only to standalone modules—not the stored MSc January record.

The 13 Jan UCAS deadline for MSc Physiotherapy and the likely UCAS equal-consideration date for MSc Occupational Therapy are outside the user's window. Registration for those August 2027 courses is expected much later; City says registration invitations are normally sent 4–6 weeks before course start.

## Full row ledger

The attached CSV and JSON include, for each of the 33 rows: current route/intake finding, course application deadline, registration timing, CAS cutoff, decision against the user’s date window, official URL and reason. All 33 remain `database_import_authorized=false`.

**Next:** resolve the outstanding route identities with official course owners, then verify exact application closure, registration deadline and current fee cohort before any import.
