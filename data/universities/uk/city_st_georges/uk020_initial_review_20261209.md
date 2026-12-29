# City St George’s, University of London (UK020): initial review

**Review opened:** 9 December 2026  
**Status:** Initial inventory and 33-route deadline first pass complete; broader course/fee review remains in progress  
**Database changes:** None

## Snapshot inventory

| Project data | Rows | First observation |
|---|---:|---|
| `data/courses.csv` | 200 | 160 September 2026, 7 October 2026 and 33 January 2027 records; every stored 2026 start is now past. |
| `data/courses_mres.csv` | 13 | Separate MRes/research inventory; all stored for September 2026. |
| `data/tuition_fees.csv` | 400 | Two fee rows per core course; seed values are not verified for the currently advertised route/year. |
| `data/tuition_mres.csv` | 26 | Two fee rows per research course; seed values are not verified. |

The core course URL field is the university homepage on all records, so it does not establish exact route identity. The separate research file mixes legacy City, Bayes and St George’s domains; each research route needs current post-merger course/supervisor confirmation. Seed scholarship and deposit figures are unverified and must not be carried forward.

## January 2027 deadline review

The first-pass deadline review covers **all 33 stored January 2027 core records**. The import exclusion window is **9 December 2026 through 10 January 2027 inclusive**. Application, student registration, CAS issuance and scholarship dates are tracked separately. City says most postgraduate applications are rolling and close when full; registration invitations normally go to firmly accepted unconditional offer holders 4–6 weeks before course start. Neither policy gives a fixed application or registration cutoff for an individual record.

Three January LLM routes are confirmed: Master of Laws (`C_UK020_148`), Maritime Law (`C_UK020_187`) and Public International Law and Human Rights (`C_UK020_197`, title differs from the stored title). Each has a **4 January 2027 CAS issuance cutoff**, inside the user's window, but no course-application or student-registration cutoff was located. Keep these January international routes on hold pending exact Admissions confirmation.

Across all 33 records, the review found **zero confirmed course application deadlines and zero confirmed student-registration deadlines inside the window**. The UCAS application date for Occupational Therapy/Physiotherapy is 13 January, after the window; the online Global MBA final application date is 17 January, also after it, but its stored January start is wrong and its August registration instalment date has passed. Standalone Genomic Medicine module application cutoffs are inferred as 13 December and 27 December 2026 for January modules; neither cutoff applies to the stored full MSc route. Other rows are September/August/October cohorts, have title or route mismatches, or lack current exact-route evidence. Keep all 33 records out of import while identity, current intake and fee year are reviewed.

The detailed row ledger and reasons are in `uk020_january_routes_deadline_review_20261209.md`, `.json` and `uk020_january_routes_first_pass_20261209.csv`. No database changes or imports were made.

## First-pass route findings

All 33 January records remain review-only. The detailed deadline ledger distinguishes current intake, application dates, registration timing, CAS cutoffs and unresolved route identity for each row. Notable mismatches include: Bayes standard MSc routes publishing September 2027 (with separate October cohorts/January progression cases for charity courses, a February online Global MBA cohort, and September/February online Global Finance intakes); Occupational Therapy and Physiotherapy publishing August 2027; and confirmed January LLM routes whose CAS cutoff falls inside the exclusion window. Heart Failure, in-person Global Health, several legacy course titles and research awards still require exact current-route confirmation. No January route is authorized for import.

## Priority route second pass

The second pass checked three confirmed January LLM entries and the general Advanced Clinical Practice route. The LLM pages confirm January 2027 entries but do not publish fixed application or registration cutoffs; City’s general policy is rolling admissions, with closure when full. All three LLMs have a 4 January CAS issuance cutoff, which remains separate from course application and registration. Advanced Clinical Practice is listed for January 2027, but its page currently says applications are not open; the stored one-year Musculoskeletal record also conflicts with the general three-year part-time programme. Its apprenticeship pathway requires at least 8 weeks of processing, so a January start is at late-processing risk from 9 December. See `uk020_january_routes_priority_cases_deep_review_20261209.md` and `.json`.

The follow-up disposition review corrects the online Global Finance route to February 2027, confirms October 2027 new-entry cohorts for the charity routes, and records separate 13 Dec and 27 Dec standalone Genomic Medicine module cutoffs. See `uk020_january_routes_followup_disposition_review_20261209.md`.

## Next work

Continue with the remaining City St George’s records and confirm exact 2027/28 course identity, fee basis, scholarship, deposit and application/registration conditions using current official evidence. Do not import unverified seed fees, scholarship deductions, net tuition or deposits.

### Official source starting points

- [Apply to City St George’s](https://www.citystgeorges.ac.uk/prospective-students/apply)
- [Student visa and January 2027 CAS deadlines](https://www.citystgeorges.ac.uk/prospective-students/apply/visas/student-visa)
- [Bayes MSc application FAQ](https://www.bayes.citystgeorges.ac.uk/study/masters/apply/faq)
- [Occupational Therapy MSc](https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/occupational-therapy-pre-registration)
- [Physiotherapy MSc](https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/physiotherapy)
- [Advanced Mechanical Engineering MSc](https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/advanced-mechanical-engineering)
- [City course updates](https://connect.citystgeorges.ac.uk/city/international/news)
- [LLM Maritime Law](https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/maritime-law-llm)
- [Public International Law and Human Rights LLM](https://www.citystgeorges.ac.uk/prospective-students/courses/postgraduate/public-international-law-and-human-rights)
