# Cardiff University (UK019): initial baseline review

**Opened:** 9 December 2026  
**State:** Baseline started; official catalogue reconciliation pending  
**Database changes:** None

## What is already in the project snapshot

| Source file | Rows | Initial observation |
|---|---:|---|
| `data/courses.csv` | 200 | 69 UG, 131 PG; stored mostly as 2026 entry |
| `data/courses_mres.csv` | 18 | Separate research inventory; all records stored as MRes level and 2026 September entry |
| `data/tuition_fees.csv` | 400 | 200 course IDs, with EU and INTL rows; dates are primarily 2026 |
| `data/tuition_mres.csv` | 36 | Research fee rows are for 2026 only |
| `data/scholarships.csv` | 2 | Two seeded scholarship rows; both links have duplicated domain prefixes |

The current research CSV has 18 rows; the legacy file has 17, with 17 overlapping IDs. Two titles differ (`C_CAR019_RES_01`, `C_CAR019_RES_03`), and the `course_url` field differs on all 17 overlaps because the current file stores only the university homepage while the legacy file stores course-specific paths. The current file also stores all research rows at MRes level even where titles say MPhil or MSc by Research. These are data-quality warnings; neither file should be treated as authoritative without checking current Cardiff University pages.

## Official catalogue and policy starting points

- The official undergraduate course search shows **243 results** for the selectable 2027/28 catalogue; the project snapshot has 69 UG rows.
- The official postgraduate taught index describes **over 200 programmes**; the project snapshot has 131 PG rows. These are catalogue-level counts, not exact database-ID mappings, but they show the snapshot needs completeness reconciliation.
- Cardiff University says fees depend on the exact course, duration and level, and international fees appear on each course page. A current course page says 2027/28 fees are still awaiting confirmation.
- The 2027/28 postgraduate deposit schedule varies by programme and applicant domicile. It lists £3,000 for most taught PG routes, with specific exceptions; the offer letter confirms the applicant’s required deposit.
- The current 2027 international scholarship policies list different schemes and award bands. They do not support carrying forward the old flat £2,000 UG / £5,000 PG seed values.

Official sources: [Undergraduate course search](https://www.cardiff.ac.uk/study/undergraduate/courses/search), [Postgraduate taught index](https://www.cardiff.ac.uk/study/postgraduate/taught/courses), [international tuition fees](https://www.cardiff.ac.uk/study/international/funding-and-fees/tuition-fees), [international scholarships](https://www.cardiff.ac.uk/study/international/funding-and-fees/international-scholarships), [2027 scholarship terms](https://www.cardiff.ac.uk/documents/3010744-vice-chancellors-international-scholarship-terms-and-conditions-for-september-2027-entry), [2027/28 deposit guidance](https://www.cardiff.ac.uk/study/postgraduate/tuition-fees/deposits-for-cardiff-university-programmes).

## First work batch

Reconcile the official undergraduate, postgraduate taught and research catalogues against the stored UK019 IDs. Mark exact identity, award, future intake, mode/duration and current route status. Then review exact course fees, scholarship scope/net deduction and deposit policy. Keep past 2026 starts out of future intake collection unless the university confirms a live route; do not import a general fee or scholarship band as an individual course value.
