# Cardiff Met: review of the remaining 160 active fee cases

Reviewed 9 December 2026 (Africa/Lagos). This is a documentary reconciliation of the current 160 pending cases against the saved 168-course review, the 8 December post-import audit output, and the latest importer reconciliation. It does not alter course or tuition data.

## Current position

- Cardiff Met audit: 209 total course records, 208 active, one inactive; 48 verified fee receipts; 160 active fee reviews outstanding; zero undergraduate application checks queued.
- The eight records removed from the prior 168 pending set are the seven September 2027 UG routes and `C_UK018_93` (May 2027 MSc Advanced Computer Science). They now have fee receipts recorded.
- The remaining 160 IDs match the saved review exactly. The review found no additional course-specific fee proposal that is safe to import without resolving the route, fee basis, intake, or applicant scope first. No database changes were made.

## Remaining case groups

| Review group | Cases |
|---|---:|
| Degree apprenticeship / employer and fee scope must be confirmed | 2 |
| Delivery, campus or named pathway conflicts | 3 |
| International applicant restrictions remain | 2 |
| January 2027 application and conditions closed; another intake needs separate review | 17 |
| May 2027 MBA: exact route, duration and application binding pending | 2 |
| Research award, duration, supervisor and intake binding pending | 19 |
| September alternative requires explicit month-change approval | 2 |
| September 2027 option, duration or application binding pending | 17 |
| September MBA duration or placement option pending | 5 |
| Spring intake / exact route not established | 6 |
| Exact course title, award or pathway mapping not established | 85 |

The two May MBA cases are `C_UK018_192` (Business Analytics) and `C_UK018_193` (Project Management). A fresh official-source check on 9 December confirms both pathways are named on Cardiff Met’s MBA page and May is an available MBA-family intake, with a general 12–16 month duration. The 2026/27 and 2027/28 international tables list £19,500 for MBA; the 2026/27 table labels the course length as one year. The official sources do not state the exact duration or total fee for each May pathway, or confirm pathway-specific application capacity. Retain £19,500 as a general fee band only. Both cases stay pending with no import. See `data/universities/uk/cardiff_met/may-mba-review-20261209.md` for detail.

The other 158 cases retain their per-course findings and source URLs in the JSON report. Related catalogue titles, general fee bands, and nearby pathways are not treated as proof of the stored course identity. January 2027 application and conditions are marked closed; no automatic switch to another intake is made. Research routes remain pending until the exact award, supervisor, mode, duration and start are bound. Restricted applicant routes and apprenticeship conditions remain separate.

### Review of the 85 title/pathway cases — 9 December 2026

All 85 saved case findings were reconciled. Forty-eight have related course leads only; 37 still lack a confirmed exact catalogue match. Every stored record is a September 2026 start, now past. No future 2027 option binds the exact stored title/award/pathway and fee basis, so none is importable. All 85 remain pending, and Cardiff Met stays at 160 outstanding fee reviews. Their source findings are still within the saved review window through 14 December. No course/database writes. Per-course evidence and URLs: `data/universities/uk/cardiff_met/title-pathway-85-review-20261209.json`.

### Review of the 19 research-course cases — 9 December 2026

The 19 cases comprise 5 MRes, 8 MPhil and 6 PhD records. Current Cardiff Met pages document relevant school-level research award families, mode-specific duration ranges, proposal/supervision processes and a general international September 2027 MRes/Research calendar. They do not provide a named supervisor, case-specific future intake capacity or full-time/part-time mode for any stored record. Current MRes Sport and Health Sciences pages show named exit awards (including Biomedical Sciences and Public Health) that must not be confused with separately named MPhil/PhD routes. The current one-year MRes snapshots conflict with the published MRes duration range. No exact duration, fee, scholarship or deposit was imported; all 19 remain in the 160 pending active fee reviews.

Detailed per-course award/title, supervisor, duration and intake evidence: `data/universities/uk/cardiff_met/research-19-review-20261209.md` and `.json`.

## Tuition, scholarships and deposits

The current official fee tables list 2026/27 and 2027/28 international fee bands of £16,000 undergraduate, £17,600 postgraduate Masters, and £19,500 MBA. Those are fee-band observations and do not by themselves verify every course, route, study mode, or total course-fee basis.

For eligible full-time students from the selected EU countries, the official scholarship page lists annual reductions of £6,210 undergraduate, £6,600 postgraduate, and £6,500 MBA for 2026/27 and 2027/28. Eligibility and offer conditions still need checking for the exact student and course; the page says awards do not stack. No individual award or net tuition amount is confirmed for the 160 pending cases. Other 2026/27 scholarships (including up-to awards) are conditional and are not transferred to 2027/28.

The exact international deposit amount and deadline are specified in the applicant's offer letter. General calendar dates are not personal deposit quotes. Deposit amounts and deadlines therefore remain null where no course/applicant-specific evidence supports them. Scholarship eligibility questions remain for the Scholarship page.

## Sources and validity

Shared official fee, scholarship, deadline and deposit pages were rechecked on 9 December 2026. Course-specific catalogue review for the 158 ordinary cases was last captured 7 December; recheck after 14 December. Recheck the refreshed May MBA source set by 15 December before any importer work. No authenticated applicant portal was accessed.

- Fee tables: https://www.cardiffmet.ac.uk/support/fees-and-finance/tuition-fees/academic-year-202627/ and https://www.cardiffmet.ac.uk/support/fees-and-finance/tuition-fees/academic-year-202728/
- Scholarships: https://www.cardiffmet.ac.uk/international-students/fees-and-finance/international-scholarships/
- Application dates: https://www.cardiffmet.ac.uk/international-students/important-dates/
- Deposit guidance: https://www.cardiffmet.ac.uk/international-students/fees-and-finance/ and https://www.cardiffmet.ac.uk/support/fees-and-finance/payments/payment-deadlines/
- Full per-course case records: `data/universities/uk/cardiff_met/remaining160-review-20261209.json`
- User-run final audit: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\cardiff-met\audit-20261208T233031814895Z\reconciliation.json`


User intake rule: December-start routes are closed and should be excluded from collection. This does not prevent collecting details in December for future intakes.
