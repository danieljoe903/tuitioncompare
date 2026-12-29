# University Tuition Compare — Scraping Progress Register





Updated: 9 December 2026 (Africa/Lagos)


Owner: Daniel Chukwuemeka


Scope: UK universities first, Ireland (IE; user label IR) afterward. International tuition, scholarship rules and deposit policies. EU fee rows are outside the agreed current scope.





## Evidence and counting rules





This register records the user's supplied command outputs and accepted decisions. It is not a fresh query of the live project database. Distinguish audited totals, running totals, source-reviewed rules and confirmed database applications. Unknown counts are **not yet audited**, never zero by assumption.





- Tuition counts refer to active course records with verified **annual international fees**, unless explicitly labelled programme/module pricing.


- Scholarship counts distinguish award rules from courses in their scope. A verified rule does not mean an individual student has been awarded a scholarship.


- Deposit counts refer to university/year policies, not the number of courses or applicants. A verified offer-letter policy can have no public numeric deposit amount.


- Deactivated records are retained and excluded from active-course totals; they are not newly verified fees.


- Preview-only commands do not establish that updates were applied.


- Keep source URLs, academic years, original data, audit/report filenames, pending reasons and eligibility conditions with every update.


- Do not turn absence from a catalogue into proof of discontinuation. Do not infer duplicates solely from similar titles.





## Country queue





| Country | Inventory | Universities worked on in current UK workflow | Not started in current workflow | Status |


|---|---:|---:|---:|---|


| UK | 146, confirmed by user database export | 19 reviewed/pending; 1 in progress | 126 | UK020 initial review is active; 19 prior universities remain reviewed or pending with cases |


| Ireland / IE (IR) | Not yet audited | No completed university reconciliation established | Not yet audited | Scheduled after UK; Trinity College Dublin has earlier preview work |





The 126 not-started UK universities are a pending queue, not a list of verified/unverified fees. The complete named inventory has not been supplied in the available material. Do not invent names or assume which school is next.







## User-confirmed university sequence — 14 December 2026

UK020 City St George’s remains the active university. Complete its remaining scraping and review; retain routes with unconfirmed evidence as pending. After UK020 scraping is finished, set up its automatic data-update scheduler. Then move to Irish universities. Do not begin UK021 or later UK universities in this phase unless Daniel changes this instruction. The 14 December live database listing has 188 records: 175 core courses and 13 research courses. The 200-row core CSV contains the same 175 distinct core IDs; IDs C_UK020_101–125 and C_UK020_201–225 are absent from both the database and CSV and remain pending. Source IDs C_UK020_52–75 have unresolved title collisions; grouped official route reviews now cover all 24 IDs, but the title/tuition assignments remain pending because official route pages cannot resolve duplicate source IDs; C_UK020_51 is a duplicate source row with the same title. The 13 research routes have now been reviewed as a group: two exact MRes route/fee matches are confirmed; general guidance says most postgraduate applications are rolling until full, registration has a general 21-day limit after official start, and deposit terms are in offer letters. No fixed course-specific application deadline was published for the three January routes reviewed on 14 December; general policy is rolling admissions and registration within 21 days after start. The LLM CAS cutoff is 4 January but is not an application/registration deadline. The current LLM title mappings, January 2027 intake, duration and 2026/27 fees are confirmed for C_UK020_152 and 154; C_UK020_167’s January intake, duration and 2026/27 fees are also confirmed. Conditional discounts are not personal awards. All three remain pending for applicant study mode/discount eligibility and offer-letter-specific deposit amounts. Details: `uk020_financial_match_C152_C154_C167_20261214.md`. See `data/universities/uk/city_st_georges/uk020_research_records_group_review_20261214.md` and the updated verification ledger.


## UK — Abertay University (UK001)





Status: partially reconciled; paused with unresolved records.





### Tuition





- Last supplied combined audit/workflow: 100 active courses; 83 verified annual international fees; 17 unresolved.


- Verified fee years: 70 for 2026/27 and 13 for 2025/26.


- These are the latest supplied Abertay coverage totals, not a newly executed audit.


- Unresolved groups: 2 TOPUP, 5 UG, 10 PG.





### Scholarships





- Two reported verified rules: undergraduate and postgraduate international awards (IDs 85 and 86 in supplied API outputs).


- Last supplied scope command: UG 37 courses, PG 24 courses — 61 scoped courses in total.


- Do not equate 61 scoped courses with 61 confirmed awards or scholarship payments.


- Number of other applicable awards verified/unverified: not yet audited.


- Remaining issues: course identity, verified fee basis, cohort year, course exclusions and unconfirmed student facts. Residence must not be substituted for nationality.


- Maximum/up-to awards must remain conditional estimates, not guaranteed deductions.





### Deposits





- One 2026/27 university policy source-reviewed in the supplied workflow.


- Rules: normally 50% of net tuition; Nigeria GBP 4,500; full-payment countries AF, BD, IR, PK; full payment for Indian states Gujarat, Haryana, Punjab and Telangana. Individual university overrides may apply.


- Applicability requires the relevant residence/region, visa and self-funding facts; do not apply one country's exception to everybody.


- Confirmed count of saved DepositPolicy rows: not yet audited from a supplied final database export.


- Applicant-specific confirmed numeric deposits: not tracked/audited.


- No currency conversion: UK deposits displayed in GBP.





### Abertay unresolved record IDs





C_ABE001_01; C_ABE001_02; C_UK001_62; C_UK001_65; C_UK001_66; C_UK001_67; C_UK001_68; C_UK001_72; C_UK001_76; C_UK001_77; C_UK001_78; C_UK001_80; C_UK001_81; C_UK001_82; C_UK001_83; C_UK001_86; C_UK001_90.





Reasons include unconfirmed top-up/UG identities, taught-course route/award differences, and research subject/award/intake mapping. Keep the original per-course audit reasons as authoritative. C_UK001_64 was deactivated as a reviewed duplicate of C_UK001_45; no guessed fee was assigned to it.





## UK — Aberystwyth University (UK002)





Status: partially reconciled; ready to pause after final audit. Not fully completed.





### Tuition





- Original inventory: 110 active courses.


- Creative Arts C_UK002_86 deactivated after official last-intake evidence (2024/25). Historic records retained.


- Running total after accepted Astrophysics replacement: **109 active courses; 88 verified annual fees; 21 without verified annual fees**.


- IMPORTANT: Astrophysics preview was shown; its application was instructed, but a final application output was not supplied in the visible record. Consequently 88/21 is a **running total requiring final database audit**. If not applied, the corresponding total remains 87/22.


- C_UK002_92 is part of the annual-fee-unavailable group, but now has reconciled route and source-reviewed conditional programme/module pricing. It is not simply an unscraped course.


- Latest confirmed Agrifood repeat: 21 October 2026, report agrifood-route-20261021T131530650706Z.json; proposed changes 0.


- Latest full 22-course pending export: Pasted text(20261021-010020).txt. All 22 annual source flags were false at that export; Astrophysics was handled afterward.





### Scholarship rules — reported saved scopes





| Rule category, 2027/28 | Rule status | Last reported scoped course count |


|---|---|---:|


| Humanities UG (includes reviewed top-up) | Verified, student eligibility required | 26 |


| Sciences UG | Review required; fee source discrepancy | 20 |


| Humanities taught PG | Verified, student eligibility required | 12 |


| Sciences taught PG | Verified, student eligibility required | 7 |


| MBA PG | Verified, student eligibility required | 4 |


| Humanities research PG — Welsh | Verified, student eligibility required | 1 |





- Reported configured set: **5 verified rule categories and 1 unverified/review-required category**, subject to final DB audit.


- Reported verified scope total: 50 course-rule memberships. This is not a fresh unique-course or student-award count.


- Undergraduate science discrepancy: tuition fee source GBP 23,255; scholarship table gross GBP 23,555. The advertised GBP 4,500 deduction is not automatically verified against the conflicting gross tuition. Astrophysics was not confirmed added to the science scope and remains pending.


- Global Citizens starts for new entrants from 2027/28. Do not transfer it to January 2027 / 2026/27 research cohorts.


- Jan 2027 research scholarship applicability remains pending unless another specific award is verified. This does not mean the university offers no possible funding.


- Biosciences/Parasite Control MRes award classification remains unconfirmed.


- Eligibility: international fee payer, new entrant, academic requirements met, offer received, course application by deadline, no disqualifying external funding. Other combinations require separately reviewed rules.


- Number of all unverified award records and unique courses without applicable verified scholarship rules: not yet audited. Do not subtract scope counts from course totals to invent this number.





### Deposits





- 2027/28 offer-letter policy application was confirmed in the supplied reconciliation workflow: **1 confirmed saved year-policy**.


- 2026/27 offer-letter policy was previewed/referenced by later calculations; final saved-row confirmation is not established by the supplied application logs. Requires audit.


- Public numeric deposit amount: not specified by the verified policy; this is not a scraping failure and is not GBP 0.


- Message: **Deposit amount is specified in your individual offer letter.**


- Distance-learning routes need their own payment/applicability review; do not automatically apply an on-campus pre-CAS policy.


- Individual offer-letter deposit amounts verified: not tracked/audited.





### Annual-fee-unavailable register (21 if Astrophysics applied)





| Course ID | Stored course / issue | Current reason / outcome |


|---|---|---|


| C_ABE002_RES_05 | MRes Media, Communication and Creative Practice | No confirmed exact current course/award match |


| C_ABE002_RES_07 | MSc (Research) Geography | Award mismatch; possible overlap with existing MPhil Geography record; duplicate not proven |


| C_UK002_07 | Criminology and Sociology | Joint-course international fee classification needs confirmation |


| C_UK002_14 | BVSc Veterinary Science | Joint RVC route; 2027/28 programme fee requires primary-source verification |


| C_UK002_27 | MSc Environmental Management | Current course/intake identity not established; historical evidence insufficient |


| C_UK002_28 | MSc Psychology (Conversion) | Online candidate differs from stored campus/duration route; replacement not accepted |


| C_UK002_29 | MA Digital Media Production | No confirmed exact current award/route match |


| C_UK002_36 | Adult Nursing | 2027 international applications held pending funding confirmation in inspected page; applicable fee unconfirmed |


| C_UK002_37 | Mental Health Nursing | Restriction for international applicants ordinarily resident outside UK; applicable fee unconfirmed |


| C_UK002_43 | Modern Languages (French and Spanish) | Separate route vs language combination within existing Modern Languages record unconfirmed |


| C_UK002_52 | MSc Business Psychology | No confirmed exact current course/award match |


| C_UK002_57 | Psychology and Marketing | Joint Psychology/Business international fee band unconfirmed |


| C_UK002_65 | One-year MSc Agrifood Innovation | One-year route unsupported by inspected routes; possible overlap needs confirmation |


| C_UK002_80 | BA History and Heritage | Official scheme found is one-year MA; BA-to-MA replacement and recruitment intake not established |


| C_UK002_82 | BSc Geology | Exact current route unconfirmed; do not substitute Environmental Earth Science automatically |


| C_UK002_92 | MSc Agrifood Innovation (Distance Learning) | D67ND3, 3 years, January 2027 corrected; conditional module/programme prices saved; no fixed annual fee |


| C_UK002_93 | MSc Human Resource Management | Exact current master's route not established |


| C_UK002_94 | MSc Digital Marketing | Exact current master's route not established; undergraduate Digital Marketing is a different award |


| C_UK002_95 | MSc Bioengineering | Exact current route not established |


| C_UK002_96 | MSc Pharmaceutical Sciences | Exact current route not established |


| C_UK002_97 | PhD Politics | Possible overlap with International Politics PhD; separate identity/duplicate not established |





### Agrifood D67ND3 — completed correction





- Course C_UK002_92 retains its ID and three-year duration. January 2027; distance learning; intake months January, May, September.


- Scheme evidence: https://www.aber.ac.uk/en/study-schemes/2026-2027/schemes/scheme/?scheme=AB-D67ND3-MSC-202701


- Pricing source: https://ibersdl.org.uk/registration/fees


- 2026/27: 20-credit online module GBP 1,055; 60-credit MSc dissertation GBP 3,170; conditional upfront full-programme quote GBP 9,500.


- Full-programme quote conditions and changing module-year prices retained. Never divide by duration to fabricate an annual fee.


- 2027/28 TBC column observed: GBP 1,200/module, GBP 3,600/dissertation, GBP 10,800 upfront programme quote. These are not the confirmed 2026/27 prices.


- Fixed scraper selects year by column heading, preserves D67ND3, and excludes volatile route-evidence hashes from business-change comparison while retaining full evidence in reports.





### Confirmed recent applications





- Law C_UK002_25: accepted current-route replacement to LLM International Commercial Law M190, Sept 2027, GBP 22,115; repeat preview 0 changes.


- Law award: GBP 3,000 conditional; net GBP 19,115; PG Humanities scope extended to 12; application confirmed. Repeat verification after that application has not been supplied.


- Creative Arts C_UK002_86: unsupported later intake deactivated; no fee verified by that action.


- Welsh C_ABE002_RES_09: MPhil Welsh Q5562, 1 year, Sept 2027, GBP 20,270; conditional GBP 3,000 award, net GBP 17,270. Apply and unchanged repeat confirmed.


- Education C_UK002_68: PhD Education X3010, Jan 2027, GBP 19,070; Global Citizens not applicable to its cohort; other awards pending. Apply and unchanged repeat confirmed.


- Behaviour Change C_UK002_91: Sept 2027, GBP 23,820; conditional GBP 3,800 award, net GBP 20,020. Apply and unchanged repeat confirmed.


- Astrophysics C_UK002_83: replacement explicitly accepted; preview GBP 23,255 and F510, Sept 2027. Final application must be confirmed in audit before presenting its running count as audited.





## Ireland — earlier work, not completed reconciliation





### Trinity College Dublin





Earlier preview: 209 source fee rows for 2026/27 and 192 database courses; 35 exact-title candidates and 174 unmatched source rows. These are source-row matching counts, not 35 verified/applied tuition records. No complete verified tuition, scholarship or deposit count is established in this register. Ireland work follows the UK queue; confirm the full university inventory before assigning a pending-school total.





## Next steps and final PDF requirements





1. Before the next school, obtain a read-only final DB audit for both worked universities: active/inactive courses, fee basis/year/source verification, ScholarshipRule verification/scope, and DepositPolicy year/verification. Reconcile running totals with that audit.


2. Import the complete named UK inventory (146 universities) and Irish inventory into this register when available. Do not assume a next university from an ID alone.


3. Update this same register after each supplied apply and verification result. Record academic year, amount/basis, rule conditions, source/report reference and pending cause.


4. Keep work complete, partly complete, source-confirmed unavailable, not applicable and awaiting confirmation separate.


5. When scraping is finished, generate the requested downloadable PDF in two sections: UK and Ireland (IE/IR). Include per-university tuition counts, verified/pending scholarship-rule counts and scope, deposit policy status, nonannual pricing, exclusions, duplicates, closures, causes and follow-up actions.


6. Do not present estimates, maximum awards or individual offer-letter amounts as guaranteed charges/discounts. Frontend messaging and final coverage verification remain separate implementation tasks.





No final PDF has been generated yet. This is the maintained working register for that later report.





## Aberystwyth eligibility questions and answer mapping — preserve for frontend integration





These are the existing verified-rule inputs to reuse when the multi-university comparison form is designed. No new frontend implementation is claimed. Present applicable questions dynamically from the saved course/year/rule, rather than displaying every school's questions to every student.





| Profile key / source | Student question | Answer required for current Global Citizens rules |


|---|---|---|


| fee_status | Has the university assessed you as an international fee-paying student? | International; API filter international maps to rule INTL. Do not infer from nationality/residence alone. |


| new_entrant | Will you be a new student starting this programme? | Yes / true |


| academic_conditions_met | Have you met the programme's academic entry requirements? | Yes / true |


| offer_received | Have you received an offer for this programme? | Yes / true |


| applied_by_deadline | Did you submit the course application on or before 1 August 2027 for this 2027/28 rule? | Yes / true. This is the degree application deadline, not a separate scholarship application. |


| external_funding | Are you receiving an external scholarship, funding or bursary from outside Aberystwyth University? | No / false |


| course_id, level, academic_year, study_year | No student question: derive from the verified selected course and comparison year. | Course must be in the reviewed rule scope; year 2027/28; currently modelled study year 1. |


| study_mode and course exclusions | Derive from verified course metadata; clarify only where unknown. | Current Global Citizens rules exclude distance learning, overseas delivery, BVSc Veterinary Science and the two Nursing programmes. |





Answer semantics: Yes=true, No=false, Not sure/unanswered=unknown (omit fact or use an explicit unknown state). Never turn an unanswered question into false. A missing required fact blocks the deduction and produces an eligibility-review message. University confirmation, not a self-reported answer, establishes a student's actual award.





For 2027/28 configured first-year rules: Humanities UG GBP 3,000; Humanities taught PG GBP 3,000; Sciences taught PG GBP 3,800; MBA GBP 3,000; Welsh Humanities MPhil GBP 3,000. UG Sciences advertised GBP 4,500 remains blocked by the GBP 23,255 versus GBP 23,555 fee discrepancy. Do not deduct it merely because a student answers every question Yes.





Global Citizens does not apply to new January 2027 entrants (academic year 2026/27). Keep other awards pending unless their cohort-specific eligibility is verified. Housing benefits are not cash tuition deductions. Stacking needs its own verified combination rules.





Deposit UI: show the verified offer-letter-policy message where applicable. There is no general public numeric Aberystwyth deposit to calculate from nationality or residence. An amount typed by the student would be self-reported and needs a separate provenance label; that input flow has not been implemented. Distance-learning payment requirements remain separately reviewed.





Testing checklist for later integration: eligible verified course; one unanswered fact; external funding=true; no offer; wrong cohort; out-of-scope course; distance-learning course; UG science discrepancy; top-up course routed to the UG award set; no double deduction of stored legacy discounts; offer-letter deposit shown without a fabricated numeric amount.





## Next-school handoff





Continue in UK university-ID order after excluding UK001, UK002, UK003 and UK004, unless Daniel selects another university. Identify the next school from the live DB rather than assuming its name. Collect its university details, all course identities/routes/intakes, international tuition/source rows, scholarships/rules and deposit policies in one read-only export. Include the named UK inventory so the remaining 143 can be tracked individually. Use larger reviewed batches and preserve university-specific question/answer mappings in this register.








## UK — Anglia Ruskin University (UK003): handoff on 22 October 2026





Status: reviewed in part; ready for final database audit and a pause while awaiting university confirmation. This does not mean all fees, scholarships or deposits are verified.





### Evidence and provisional totals





Daniel confirmed applying Computing scholarship/deposit reconciliation and the 15-course unavailable-fee review command. Their final database audit has not yet been supplied. Running coverage: **115 active courses; 98 verified international fees; 15 unresolved international fees; 2 separately restricted courses**. Fees include annual, first-year and full-course bases; do not label all 98 annual. Final audit may supersede these figures.





- Latest supplied Computing scholarship preview: lower UG scope 47 courses; higher UG scope 43; 2027/28 GBP 4,000 deposit scope 89. Subsequent application confirmed by Daniel; a fresh scope audit remains required.


- Previously reported PG scope: 3 MBA courses and 33 ARU-graduate courses. Scope memberships may overlap and must not be summed as unique scholarship recipients.


- Earlier reported 2026/27 GBP 4,000 deposit scope: 2 January 2027 UG courses. Audit saved policies and scope separately by year.


- Last successful supplied API tests: Games Programming, 8 synthetic scenarios. Both UG tiers, missing/negative eligibility, missing tier, APCL, missing visa and sponsored-payment review passed. These tests do not verify awards for real students.


- Politics and Computing deductions were configured after source/rule review. No successful API test for those specific courses has yet been supplied.





### Conditional calculation examples





| Course | Cohort | Gross GBP | Lower award / net GBP | Higher award / net GBP | Deposit |


|---|---|---:|---|---|---|


| Computer Games Programming C_UK003_65 | 2027/28 | 18,825 | 2,000 / 16,825 | 4,000 / 14,825 | 4,000 subject to payment eligibility |


| Politics and International Relations C_UK003_81 | 2027/28 | 18,825 | 2,000 / 16,825 | 4,000 / 14,825 | 4,000 subject to payment eligibility |


| Computing, Peterborough C_UK003_64 | 2027/28 | 19,750 | 2,000 / 17,750 | 4,000 / 15,750 | 4,000 subject to payment eligibility |





Awards are alternatives, not additive. Gross tuition and legacy numeric discount fields are preserved; comparison calculations use verified saved rules. Unknown required answers block deduction. Scholarships do not reduce the fixed deposit.





### Scholarship/deposit outstanding cases





- January 2027 / 2026/27 UG courses C_UK003_12 and C_UK003_61: scholarship applicability pending; cohort-specific deposit scope previously saved.


- Seven January 2027 / 2026/27 MPhil records: C_ARU003_RES_01, C_ARU003_RES_02, C_ARU003_RES_04, C_ARU003_RES_05, C_ARU003_RES_06, C_ARU003_RES_07, C_ARU003_RES_08. International research scholarship and deposit applicability remain unconfirmed; the taught-course GBP 4,000 policy must not be assigned automatically. The GBP 400 Alumni Scholarship's UK/eligible EU restrictions do not verify an INTL deduction.


- Music Therapy bursary: 2027 applicability pending; no separate bursary deduction verified.


- London MPH: fee and scholarship/deposit applicability pending. Other reviewed London courses have conditional GBP 1,000 first-class UK degree entry or GBP 2,000 London alumni rules; do not stack automatically. The London 50% Master's Scholarship Programme excludes international applicants.


- Top-up GBP 1,000 advanced-entry rule: requires confirmed course applicability, entry year, award and funding conditions. APCL adjustments need separate assessment.


- The exact number of unique active courses covered by eligible rules, and every remaining award/deposit gap, must be calculated from the current DB. Missing scope does not prove that a university has no funding or deposit requirement.





### Fifteen unresolved tuition records





| Course ID | Reason |


|---|---|


| C_UK003_18 | Current Writtle BSc Veterinary Nursing route unconfirmed; college qualifications are different awards |


| C_UK003_22 | MSc Data Science identity unconfirmed; possible overlap with verified C_UK003_76 conversion route, not a proven duplicate |


| C_UK003_26 | London MPH 2027/28 international fee explicitly to be confirmed; GBP 19,500 belongs to 2026/27 |


| C_UK003_41 | Historical Marine Biology evidence does not establish a current intake/fee |


| C_UK003_43 | Former Ecology course URL redirects to a subject listing; no verified current route/fee |


| C_UK003_46 | Nursing Mental Health international fee and applicability unconfirmed; UK fee not substituted |


| C_UK003_52 | GBP 9,450 total distance-learning fee appears under UK presentation; international applicability unconfirmed; campus pre-CAS policy not applicable |


| C_UK003_56 | Horticulture capture has three-year part-time route without intake year and 2025/26 UK pricing; current international route/fee unconfirmed |


| C_UK003_66 | Music Performance course URL redirects to a subject listing |


| C_UK003_82 | BA International Relations identity unconfirmed; possible overlap with C_UK003_81 combined route, not a proven duplicate |


| C_UK003_87 | Accelerated blended Early Childhood Studies: applicable international fee/route unconfirmed |


| C_UK003_88 | Blended Social Work: international application/status eligibility and fee unconfirmed; not a blanket nationality exclusion |


| C_UK003_89 | Nursing Children international fee/applicability unconfirmed |


| C_UK003_94 | BA 3D Animation route corrected; applicable international fee unconfirmed |


| C_UK003_104 | January 2027 Global Public Health intake needs 2026/27 fees; published GBP 18,825 is labelled 2027/28 |





### Separately restricted courses





- C_ARU003_RES_03, MRes Life Sciences: captured page states UK students only.


- C_UK003_44, MBChB Medicine: home fee status required at application. Do not infer this from nationality/residence alone.





No courses were deactivated solely because of missing search results, redirects, or similar titles. Original records and audits retained.





### ARU eligibility questions for later frontend integration





| Saved key | Question / meaning | Current rule requirement |


|---|---|---|


| new_entrant | First time joining ARU? | true for Year 1 UG |


| full_time | Full-time study? | true for reviewed standard UG rules |


| entry_year | Which course year are you entering? | 1 for lower/higher; advanced-entry rules use their separate scope |


| apcl | Accredited Prior Certified Learning credit? | false for standard imported deductions; pro-rata assessment otherwise |


| registration_conditions_met | All ARU registration conditions met? | true |


| aru_funding_eligibility_confirmed | Funding/sponsorship/federal loan arrangement eligible? | true |


| aru_ug_award_confirmed | ARU confirmed the UG award? | true |


| aru_ug_award_tier | Which first-year award has ARU confirmed? | lower or higher, never default |


| aru_graduate | ARU graduate? | true for ARU-graduate PG rule |


| aru_pg_entry_requirements_exceeded | ARU confirmed qualifications exceed scholarship entry requirements? | true for relevant PG rules |


| aru_pg_eligibility_confirmed | ARU confirmed PG scholarship eligibility? | true; up-to award remains a labelled maximum estimate |


| aru_london_alumni | Completed a degree at ARU London? | true for the narrow London alumni rule |


| uk_first_class_degree | First-class honours degree from UK university? | true for London entry rule |


| aru_london_award_confirmed | ARU London confirmed the award for this route/intake? | true |


| requires_student_visa | Student visa needed? | true for fixed pre-CAS estimate |


| full_fee_paying | Full-fee-paying international student under ARU payment arrangements? | true |


| sponsored | Sponsor providing sponsorship letter? | false for standard numeric deposit estimate; separate assessment otherwise |





Derive course ID, currency, level, route kind, year and study year from verified selection. Additional advanced-entry keys remain in saved rule JSON and must be retained by final audit. Missing facts stay unknown. A synthetic passing scenario is not university confirmation of an individual's award.





### Handoff evidence





Latest supplied course evidence: remaining-17-evidence-20261022T152141639880Z and four-unidentified-20261022T161108375171Z. Duplicate-pair export confirmed four records and no missing IDs. Politics application and zero-change preview supplied. Games/Health application and zero-change reconciliation supplied. Computing reconciliation application and remaining-15 review application confirmed by Daniel in conversation; final audit requested next.





Next university: select from live UK inventory, excluding UK001/UK002/UK003, in university-ID order. Its identity is not assumed here. Final audit/export must identify it and preserve the complete inventory for named queue tracking.








## ARU final supplied database audit — 22 October 2026





This audit supersedes the provisional ARU totals above. Audit generated: 2026-10-22T22:56:17.354198+00:00. No database changes made by audit. Source: Pasted text(20261022-225751).txt.





| Measure | Audited count |


|---|---:|


| total course records | 115 |


| active courses | 115 |


| inactive courses | 0 |


| verified international fees | 98 |


| pending international fees | 15 |


| restricted international comparisons | 2 |


| scholarship rule records | 7 |


| verified scholarship rule records | 7 |


| unverified scholarship rule records | 0 |


| verified fee courses with conditional award scope | 89 |


| verified fee courses without conditional award scope | 9 |


| deposit policy records | 2 |


| verified deposit policy records | 2 |


| verified fee courses with deposit scope | 86 |


| verified fee courses without deposit scope | 12 |





Verified fees by basis: {"annual_tuition": 94, "full_time_course_fee": 3, "first_year_tuition": 1}. By year: {"2027/28": 89, "2026/27": 9}.





Scholarship scope gaps: seven MPhil courses (RES_01, RES_02, RES_04–RES_08) and January 2027 Law C_UK003_12 / Construction Management C_UK003_61. No individual award is established by a scoped rule.





**Deposit audit follow-up:** strict course-kind matching reports 86 covered verified-fee courses and 12 gaps. Seven are unresolved MPhil research deposits. The other five — C_UK003_01, C_UK003_05, C_UK003_31, C_UK003_36, C_UK003_95 — already occur in the 2027/28 policy course_ids list, but fail the audit course-kind membership check. Earlier source evidence uses legacy `undergraduate` for at least three of these, whereas the policy accepts `undergraduate_taught`. These five are schema/coverage discrepancies requiring current per-source confirmation and correction or alias handling, not proven missing university deposit rules. Do not relabel audited coverage as 91 until the correction and repeat audit are supplied. Runtime deposit calculation for these five also needs verification.





Saved deposit policy scopes: 2026/27 = 2 IDs; 2027/28 = 89 IDs; these scope membership counts differ from validated unique coverage.





## Arden University (UK004) — historical initial handoff





Identified from the supplied database export, not guessed. Source: Pasted text (2)(3).txt. Website: https://arden.ac.uk/. Database inventory: 73 courses (43 UG, 29 PG, 1 TOPUP); 146 tuition rows; 0 tuition source rows; 1 stored scholarship with 0 calculation rules; 0 deposit policy rows. These are stored inventories, not verified current source coverage. All stored intakes September 2026.





Data-quality flags: C_UK004_13 Agriculture and C_UK004_14 Veterinary Nursing are assigned Writtle Campus (Chelmsford), requiring university/campus identity review. Many other rows combine several campuses. Separate UK international campus, online and Berlin offerings; do not copy fees or regional awards across them. Stored GBP 500 deposit and GBP 3,000 regional scholarship are not verified policies.





Official starting sources reviewed: https://arden.ac.uk/international-students/find-a-course ; https://arden.ac.uk/international-students/fees-for-international-students ; https://arden.ac.uk/international-students/scholarships-funding ; https://arden.ac.uk/studying-with-us/fees-and-funding/all-scholarships ; https://arden.ac.uk/terms-and-conditions . Central introductory offer pages contain differing prices/cohort conditions, so programme/campus/intake and terms must be reconciled before import. Central international fee page says deposit amount advised during application; no universal numeric deposit inferred. Source discovery begun; no Arden DB updates applied.





## Named UK inventory from ARU handoff audit





146 inventory entries supplied. Four universities reviewed with outstanding cases; the remaining queue is retained below.





| ID | University | Workflow status |


|---|---|---|


| UK001 | Abertay University | Reviewed with outstanding cases |
| UK002 | Aberystwyth University | Reviewed with outstanding cases |
| UK003 | Anglia Ruskin University | Reviewed with outstanding cases |
| UK004 | Arden University | Reviewed with outstanding cases |
| UK005 | Arts University Bournemouth | Reviewed with outstanding cases |
| UK006 | Arts University Plymouth | Reviewed with outstanding cases |
| UK007 | Aston University | Reviewed with outstanding cases |
| UK008 | Bangor University | Reviewed with outstanding cases |
| UK009 | Bath Spa University | Reviewed with outstanding cases |
| UK010 | BIMM University | Reviewed with outstanding cases |
| UK011 | Birkbeck, University of London | Reviewed with outstanding cases |
| UK012 | Birmingham City University | Reviewed with outstanding cases |
| UK013 | Birmingham Newman University | Reviewed with outstanding cases |
| UK014 | Bournemouth University | Reviewed with outstanding cases |
| UK015 | Brunel University London | Reviewed with outstanding cases |
| UK016 | Buckinghamshire New University | Reviewed with outstanding cases |
| UK017 | Canterbury Christ Church University | Reviewed with outstanding cases |
| UK018 | Cardiff Metropolitan University | Reviewed with outstanding cases — 48 verified, 160 pending |
| UK019 | Cardiff University | Pending — outstanding cases; return after future intake/registration confirmation |
| UK020 | City St George's, University of London | Initial review in progress; deadline first pass complete for 33 January records, all held pending intake/fee review |


| UK021 | Coventry University | Not started |


| UK022 | Cranfield University | Not started |


| UK023 | De Montfort University | Not started |


| UK024 | Edge Hill University | Not started |


| UK025 | Edinburgh Napier University | Not started |


| UK026 | Falmouth University | Not started |


| UK027 | Glasgow Caledonian University | Not started |


| UK028 | Goldsmiths University of London | Not started |


| UK029 | Harper Adams University | Not started |


| UK030 | Hartpury University | Not started |


| UK031 | Health Sciences University | Not started |


| UK032 | Heriot-Watt University | Not started |


| UK033 | Keele University | Not started |


| UK034 | King's College London | Not started |


| UK035 | Kingston University | Not started |


| UK036 | Lancaster University | Not started |


| UK037 | Leeds Arts University | Not started |


| UK038 | Leeds Beckett University | Not started |


| UK039 | Leeds Trinity University | Not started |


| UK040 | Bishop Grosseteste University | Not started |


| UK041 | Liverpool Hope University | Not started |


| UK042 | Liverpool John Moores University | Not started |


| UK043 | Liverpool School of Tropical Medicine | Not started |


| UK044 | London Business School | Not started |


| UK045 | London Metropolitan University | Not started |


| UK046 | London South Bank University | Not started |


| UK047 | Manchester Metropolitan University | Not started |


| UK048 | Middlesex University | Not started |


| UK049 | Newcastle University | Not started |


| UK050 | Northeastern University London | Not started |


| UK051 | Norwich University of the Arts | Not started |


| UK052 | Nottingham Trent University | Not started |


| UK053 | Oxford Brookes University | Not started |


| UK054 | Queen Margaret University | Not started |


| UK055 | Queen Mary University of London | Not started |


| UK056 | Queen's University Belfast | Not started |


| UK057 | Ravensbourne University London | Not started |


| UK058 | Regent's University London | Not started |


| UK059 | Roehampton University | Not started |


| UK060 | Royal Agricultural University | Not started |


| UK061 | Royal Veterinary College, University of London | Not started |


| UK062 | Sheffield Hallam University | Not started |


| UK063 | SOAS, University of London | Not started |


| UK064 | Southampton Solent University | Not started |


| UK065 | St Mary's University College | Not started |


| UK066 | St Mary's University | Not started |


| UK067 | Stranmillis University College | Not started |


| UK068 | Swansea University | Not started |


| UK069 | Teesside University | Not started |


| UK070 | Robert Gordon University | Not started |


| UK071 | The University of Buckingham | Not started |


| UK072 | The University of Law | Not started |


| UK073 | The University of Northampton | Not started |


| UK074 | The University of Salford | Not started |


| UK075 | The University of Sheffield | Not started |


| UK076 | The University of West London | Not started |


| UK077 | The University of Winchester | Not started |


| UK078 | The University of Worcester | Not started |


| UK079 | University College Birmingham | Not started |


| UK080 | University College London | Not started |


| UK081 | University for the Creative Arts | Not started |


| UK082 | University of Aberdeen | Not started |


| UK083 | University of Bath | Not started |


| UK084 | University of Bedfordshire | Not started |


| UK085 | University of Birmingham | Not started |


| UK086 | University of Bradford | Not started |


| UK087 | University of Brighton International College | Not started |


| UK088 | University of Brighton | Not started |


| UK089 | University of Bristol | Not started |


| UK090 | University of Cambridge | Not started |


| UK091 | University of Chester | Not started |


| UK092 | Chicago Booth School of Business | Not started |


| UK093 | University of Chichester | Not started |


| UK094 | University of Cumbria | Not started |


| UK095 | University of Derby | Not started |


| UK096 | University of Dundee | Not started |


| UK097 | Durham University | Not started |


| UK098 | University of East Anglia | Not started |


| UK099 | University of East London | Not started |


| UK100 | University of Edinburgh | Not started |


| UK101 | University of Essex | Not started |


| UK102 | University of Exeter | Not started |


| UK103 | University of Glasgow | Not started |


| UK104 | University of Gloucestershire | Not started |


| UK105 | University Academy 92 | Not started |


| UK106 | University of Greenwich | Not started |


| UK107 | University of Hertfordshire | Not started |


| UK108 | University of Huddersfield | Not started |


| UK109 | University of Hull | Not started |


| UK110 | University of Kent | Not started |


| UK111 | University of Lancashire | Not started |


| UK112 | University of Leeds | Not started |


| UK113 | University of Leicester | Not started |


| UK114 | University of Lincoln | Not started |


| UK115 | University of Liverpool | Not started |


| UK116 | University of London | Not started |


| UK117 | University of Manchester | Not started |


| UK118 | Northumbria University | Not started |


| UK119 | University of Nottingham | Not started |


| UK120 | University of Oxford | Not started |


| UK121 | University of Plymouth | Not started |


| UK122 | University of Portsmouth | Not started |


| UK123 | University of Reading | Not started |


| UK124 | University of South Wales | Not started |


| UK125 | University of Southampton | Not started |


| UK126 | University of St Andrews | Not started |


| UK127 | University of St Mark & St John | Not started |


| UK128 | Staffordshire University | Not started |


| UK129 | University of Stirling | Not started |


| UK130 | University of Strathclyde | Not started |


| UK131 | University of Suffolk | Not started |


| UK132 | University of Sunderland | Not started |


| UK133 | University of Surrey | Not started |


| UK134 | University of Sussex | Not started |


| UK135 | University of the Arts London | Not started |


| UK136 | University of the Highlands and Islands | Not started |


| UK137 | University of the West of England | Not started |


| UK138 | University of the West of Scotland | Not started |


| UK139 | Ulster University | Not started |


| UK140 | University of Wales Trinity St David | Not started |


| UK141 | University of Warwick | Not started |


| UK142 | University of Westminster | Not started |


| UK143 | University of Wolverhampton | Not started |


| UK144 | University of York | Not started |


| UK145 | Wrexham University | Not started |


| UK146 | York St John University | Not started |








## ARU deposit correction and final supplied audit — 23 October 2026





This update supersedes the earlier 86-covered / 12-gap deposit figures, while preserving the earlier audit narrative above as history. Source: Daniel's supplied final audit and successful calculation checks.





- Five course-kind corrections were applied: C_UK003_01, C_UK003_05, C_UK003_31, C_UK003_36, C_UK003_95; `undergraduate` became `undergraduate_taught`. Repeat preview: zero changes.


- Final supplied totals: 115 active courses; 98 verified international fees; 15 pending; 2 restricted. Seven scholarship rules, all verified; 89 verified-fee courses with conditional award scope and 9 without. Two verified deposit policies; **91 verified-fee courses with deposit scope and 7 without**.


- Verified fee bases: 94 annual; 3 full-time course fees; 1 first-year fee. Cohorts: 89 in 2027/28 and 9 in 2026/27.


- All 20 supplied synthetic calculation scenarios passed for those five corrected course-kind records. These test eligibility guards and calculations, not real student awards.


- Audit: `logs/scraping-progress/aru-handoff-20261023T001020216835Z/aru-final-audit.json`.


- The seven remaining deposit cases are research MPhil cases; no taught-course numeric policy is inferred for them.





<!-- university-audit:UK004:start -->


## UK — Arden University (UK004): latest saved-metadata audit





Generated: 2026-10-23T19:13:36.572274+00:00





Status: reviewed with outstanding cases. This command queried Arden only; earlier university entries retain their original provenance and caveats.





| Measure | Audited count |


|---|---:|


| total course records | 73 |


| active courses | 72 |


| inactive courses | 1 |


| verified international fees | 53 |


| pending international fees | 19 |


| scholarship records | 20 |


| scholarship rule records | 19 |


| verified scholarship rule records | 19 |


| unverified scholarship rule records | 0 |


| verified fee courses with conditional award scope | 39 |


| verified fee courses without conditional award scope | 14 |


| deposit policy records | 1 |


| verified deposit policy records | 1 |


| verified fee courses with individually advised deposit scope | 14 |


| verified fee online courses campus deposit policy not applicable | 39 |


| verified fee courses with pending campus deposit scope | 0 |


| verified numeric deposit amounts | 0 |





Fee bases: {"annual_tuition": 14, "per_level": 23, "total_programme_fee": 16}





Fee years: {"2026/27": 53}





### Outstanding tuition/mapping cases





| Course | Cause / next action |


|---|---|


| C_UK004_13 — BSc (Hons) Agriculture | ARU advertises the matching BSc Agriculture at Writtle. The Arden assignment appears incorrect; no course transfer or fee substitution is approved. Confirm awarding institution and exact award. Do not move the record to ARU or import ARU fees automatically. |


| C_UK004_14 — BSc (Hons) Veterinary Nursing | ARU Writtle advertises veterinary-nursing college/apprenticeship provision. This does not verify the stored BSc qualification or Arden ownership. Confirm awarding institution and exact award. Do not move the record to ARU or import ARU fees automatically. |


| C_UK004_29 — BA (Hons) Business Management with Foundation Year | Saved Nigeria and Ghana fee responses explicitly state that course fees are not available yet. Retain an unavailable international-fee message. Do not substitute a home, non-foundation or unrelated programme fee. |


| C_UK004_30 — LLB (Hons) Law with Foundation Year | Saved Nigeria and Ghana fee responses explicitly state that course fees are not available yet. Retain an unavailable international-fee message. Do not substitute a home, non-foundation or unrelated programme fee. |


| C_UK004_31 — BA (Hons) Criminology and Psychology with Foundation Year | Saved Nigeria and Ghana fee responses explicitly state that course fees are not available yet. Retain an unavailable international-fee message. Do not substitute a home, non-foundation or unrelated programme fee. |


| C_UK004_39 — MSc Data Analytics and Project Management | Historical official award evidence exists; two current URL probes returned 404. Do not silently replace it with already mapped MSc Project Management. Obtain current exact course/intake evidence. Historical awards and 404 responses do not prove closure. |


| C_UK004_47 — BA (Hons) Human Resource Management and Psychology | Exact online route and GBP 5,500 per level are captured; no advertised intake appears in the saved application options. Keep the schedule as evidence only. A confirmed intake is needed before a current comparison or scholarship deduction. |


| C_UK004_48 — BSc (Hons) Health and Care Management with Foundation Year | Saved Nigeria and Ghana fee responses explicitly state that course fees are not available yet. Retain an unavailable international-fee message. Do not substitute a home, non-foundation or unrelated programme fee. |


| C_UK004_51 — MSc IT Security Management | The old IT Security Management URL redirects to current MSc Cyber Security, already C_UK004_18. Redirects do not prove award equivalence; retain the existing canonical fee/award scope. Review as a possible retirement/replacement; preserve history and the existing canonical course. No retirement applied by this audit. |


| C_UK004_52 — MSc Global Supply Chain Management | The current advertised title is MSc Supply Chain Management and Logistics, already C_UK004_25. No exact Global Supply Chain title/intake was established. Review as a possible retirement/replacement; preserve history and the existing canonical course. No retirement applied by this audit. |


| C_UK004_54 — MA Education | No exact current MA Education intake, mode and price established. A subject label, PG Cert or staff teaching qualification cannot verify this MA. Obtain current exact course/intake evidence. Historical awards and 404 responses do not prove closure. |


| C_UK004_55 — MSc Data Analytics and Information Systems Management | Official Berlin alumni accounts confirm the historical award. They do not establish a current UK intake or price. Both guessed direct URLs returned 404. Obtain current exact course/intake evidence. Historical awards and 404 responses do not prove closure. |


| C_UK004_57 — BSc (Hons) Accounting and Finance with Foundation Year | Saved Nigeria and Ghana fee responses explicitly state that course fees are not available yet. Retain an unavailable international-fee message. Do not substitute a home, non-foundation or unrelated programme fee. |


| C_UK004_58 — BA (Hons) Business Management (Marketing) with Foundation Year | Exact Marketing foundation pathway found in Berlin. Do not assign Berlin fees or scholarship conditions to the stored UK route. Retain UK comparison as unavailable. Berlin provision cannot establish UK location, tuition or award rules. |


| C_UK004_59 — BA (Hons) Business Management (HRM) with Foundation Year | Exact HRM foundation pathway found in Berlin. Do not assign Berlin fees or scholarship conditions to the stored UK route. Retain UK comparison as unavailable. Berlin provision cannot establish UK location, tuition or award rules. |


| C_UK004_60 — BA (Hons) Business Management (Tourism) with Foundation Year | Exact Tourism foundation pathway found in Berlin. Do not assign Berlin fees or scholarship conditions to the stored UK route. Retain UK comparison as unavailable. Berlin provision cannot establish UK location, tuition or award rules. |


| C_UK004_61 — Foundation Degree Business and Innovation (FdA) | Saved Nigeria and Ghana fee responses explicitly state that course fees are not available yet. Retain an unavailable international-fee message. Do not substitute a home, non-foundation or unrelated programme fee. This FdA/FdSc is a foundation degree, not a foundation year attached to a BA/BSc honours degree. |


| C_UK004_62 — Foundation Degree Computing and Digital Futures (FdSc) | Saved Nigeria and Ghana fee responses explicitly state that course fees are not available yet. Retain an unavailable international-fee message. Do not substitute a home, non-foundation or unrelated programme fee. This FdA/FdSc is a foundation degree, not a foundation year attached to a BA/BSc honours degree. |


| C_UK004_63 — Foundation Degree Health and Care Management (FdSc) | Saved Nigeria and Ghana fee responses explicitly state that course fees are not available yet. Retain an unavailable international-fee message. Do not substitute a home, non-foundation or unrelated programme fee. This FdA/FdSc is a foundation degree, not a foundation year attached to a BA/BSc honours degree. |





### Verified-fee courses with scholarship applicability pending





| Course | Saved review |


|---|---|


| C_UK004_04 — BSc (Hons) Computing | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_07 — BA (Hons) Criminology and Psychology | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_08 — BSc (Hons) Digital Marketing | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_11 — BSc (Hons) Project Management | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_12 — BA (Hons) Criminology with Law | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_15 — BA (Hons) Graphic Design | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_32 — BA (Hons) Criminology with Cybercrime | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_33 — BSc (Hons) Policing and Criminal Investigation | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_34 — BSc (Hons) International Hospitality and Tourism Management | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_43 — BSc (Hons) Psychology with Counselling and Mental Health | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_44 — BA (Hons) Business Management and Law | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_45 — BA (Hons) Business Management and Computing | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |


| C_UK004_46 — BA (Hons) Criminology | Criminology is absent from the collected Global Tiers eligible-programme list. No deduction from that offer is approved. Other awards remain unconfirmed. |


| C_UK004_56 — BSc (Hons) Forensic and Criminal Investigation | No route-specific scholarship amount is confirmed; this does not establish that no scholarship exists. |





### Calculation rules, questions and deposit treatment





Verified awards calculate net tuition when required facts are confirmed. Alumni and Global Tiers do not stack; the greatest eligible offer wins. Missing required answers block that award. Full rule conditions and eligibility questions remain in the JSON audit/database snapshot.





Online Alumni facts: arden_alumni_qualifying_degree, arden_alumni_within_five_years, arden_alumni_official_results_received, arden_alumni_advisor_informed, arden_alumni_offer_granted. Common offer, partner, account/status and exclusion checks remain required. Global Tiers country/intake/price guards are preserved.





The verified campus deposit policy advises the individual amount during application; no universal numeric amount is verified. The campus policy does not apply to the reviewed online routes; online payment requirements remain separately unverified.





Manchester top-up early-bird combination remains pending the published arithmetic discrepancy. The LLM has a conditional Alumni deduction; its separate Global Tiers price group remains unconfirmed.





### Audit limitations





- Scope coverage is conditional and does not confirm a real student award.


- Per-level schedules and derived programme totals are not annual tuition.


- A verified individually-advised deposit policy is not a verified numeric deposit.


- Online campus-policy exclusion does not mean no payment is required.


- Missing scholarship scope does not establish that no funding exists.


- Existing numeric discount/deposit fields are reported, not accepted as verified evidence.


- This audit checks saved metadata consistency; it does not refresh websites or rerun API tests.





Expected-count differences: {}








<!-- university-audit:UK004:end -->





<!-- university-audit:UK005:final:start -->


## UK — Arts University Bournemouth (UK005): final review pass / saved-data audit





Generated: 2026-10-24T19:49:48.131279+00:00





Status: reviewed with outstanding cases. This supersedes the earlier first-30 AUB working totals; it does not mark all fees or applicant awards confirmed. Earlier university sections retain their own provenance.





| Measure | Audited value |


|---|---:|


| total course records | 50 |


| active courses | 50 |


| inactive courses | 0 |


| verified international fees | 44 |


| pending international fees | 6 |


| verified fee bases | {"annual_tuition": 40, "total_programme_fee": 4} |


| verified fee years | {"2027/28": 44} |


| scholarship rule records | 7 |


| verified scholarship rule records | 7 |


| unverified scholarship rule records | 0 |


| verified fee courses with conditional award scope | 44 |


| verified fee courses without conditional award scope | 0 |


| verified fee courses with actual amount award scope | 32 |


| verified fee courses with early payment waiver scope | 39 |


| verified fee courses with fixed online progression scope | 4 |


| foundation year zero competitive scholarship pending | 8 |


| deposit policy records | 1 |


| verified deposit policy records | 1 |


| verified fee courses with numeric payment available | 4 |


| verified fee courses without verified numeric payment | 40 |


| verified fee courses with confirmed numeric campus cas deposit | 0 |





### Six route/intake cases and any new fee gaps





| Course | Current reason | Next action |


|---|---|---|


| C_UK005_04 — BA (Hons) Business of Games | The old official URL redirects to Games Art and Design, already mapped separately. Historical specification is not a current exact recruiting intake. Redirect is not proof of equivalence or closure. | Obtain AUB confirmation of exact current award, intake, route code and applicable international fee; retain unavailable comparison meanwhile. |


| C_UK005_27 — BA (Hons) Ceramics | A UCAS catalogue candidate lists September 2027, but exact detailed route capture could not be verified; AUB direct URL redirects to its course index. A subject filter/shared application text is insufficient. | Obtain AUB confirmation of exact current award, intake, route code and applicable international fee; retain unavailable comparison meanwhile. |


| C_UK005_28 — BA (Hons) Creative Events Management | Historical award evidence exists; no exact current intake established. Arts, Media and Creative Industries Management is a different advertised award, not an accepted automatic replacement. | Obtain AUB confirmation of exact current award, intake, route code and applicable international fee; retain unavailable comparison meanwhile. |


| C_UK005_30 — BA (Hons) Performance Design and Film Costume | Historical programme evidence does not verify September 2027 recruitment. Costume and Costume for Film must not be substituted without a reviewed replacement. | Obtain AUB confirmation of exact current award, intake, route code and applicable international fee; retain unavailable comparison meanwhile. |


| C_UK005_31 — BA (Hons) Visual Effects (VFX) for Film and Television | Historical undergraduate award does not verify a current intake. The advertised MA Visual Effects is a different award level. | Obtain AUB confirmation of exact current award, intake, route code and applicable international fee; retain unavailable comparison meanwhile. |


| C_UK005_32 — BA (Hons) Future Media Production | The official URL redirects to Film Production, already separately mapped. Earlier launch notice was subject to validation. No separate current exact intake established; redirect is not proof of duplicate or closure. | Obtain AUB confirmation of exact current award, intake, route code and applicable international fee; retain unavailable comparison meanwhile. |





### Scholarships, payment requirements and comparison behaviour





- Competitive campus awards: actual AUB-granted amount required, up to GBP 5,000 UG / GBP 3,000 PG. Never deduct the maximum automatically. AUB official award correspondence and saved personal facts determine an individual deduction.


- Four reviewed online MAs: GBP 9,975 programme total; conditional GBP 1,995 progression bursary gives GBP 7,980. Never display the total as an annual fee.


- Fixed early-payment waiver: GBP 1,500 against reviewed annual campus tuition, net GBP 18,450 from GBP 19,950, only after confirmed full annual payment by 1 August 2027 and no other AUB award. No application or award-letter amount is required for this payment waiver. Future/unconfirmed payments do not qualify.


- The eight integrated Foundation Year 0 fees are verified. Competitive Year 0 scholarship applicability remains unconfirmed; the separately verified early-payment waiver is conditional. Foundation Diploma awards must not be substituted.


- MArch early-payment waiver scope remains unconfirmed because the published PG deadline names MA courses. This does not remove its competitive actual-amount award scope.


- Campus deposit requirements remain unconfirmed for 2027/28. The collected policy is labelled 2026/27 with its next review in February 2027. Keep the confirmation message, not a guessed numeric deposit or zero.


- Four online routes publish GBP 500 acceptance payment, included in GBP 9,975 tuition. It is not a campus pre-CAS deposit or an extra GBP 500 charge.


- No real student award or payment was confirmed by synthetic tests. No count of applicant-confirmed awards is inferred from rule coverage.


- Comparison form: no scholarship eligibility questions; blank residence retains matching results. Show verified full tuition, applicable saved deduction/net, payment amount or confirmation message and a link/message directing users to the scholarship page. Questions and actual competitive grant amounts belong on the scholarship page.


- Scholarship-page UI/persistence remains a separate frontend implementation task. Saved-answer adapter contracts exist; this audit does not build that page.


- Durations/intakes, replacement history and validation caveats remain in per-course sources. An annual price is not a programme total. C_UK005_39 remains subject to validation; unverified PG durations are not silently certified.





Audit file: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\aub-handoff-20261024T194948131279Z\aub-final-audit.json`





Source references: `data/universities/uk/aub/final_review_reference.json` and the saved per-course/rule evidence.





Supplied synthetic test results: first30 810; remaining13 57; online/foundation 88; foundation/Dance 26; early-payment adapter 585. They are separate runs with overlapping guards, not counts of students or independent awards.





Next UK university (live inventory): UK006. Ireland follows the UK workflow. The combined UK/Ireland PDF remains deferred until scraping is finished.


<!-- university-audit:UK005:final:end -->



<!-- university-audit:UK006:final:start -->

## UK — Arts University Plymouth (UK006): final saved-data audit



Generated: 2026-10-25T00:42:04.469177+00:00



Status: reviewed with outstanding cases. Applicant awards are conditional.

Six UK universities have now had a review pass; this is not a claim that all outstanding cases are resolved.



| Measure | Audited value |

|---|---:|

| total course records | 26 |

| active courses | 25 |

| inactive courses | 1 |

| verified international fees | 23 |

| pending international fees | 2 |

| verified annual fee courses | 23 |

| verified fee courses with conditional alumni scope | 7 |

| verified fee courses without supported deduction scope | 16 |

| scholarship rule records | 2 |

| verified scholarship rule records | 1 |

| unverified scholarship rule records | 1 |

| ended published competitive award cycles | 3 |

| deposit policy records | 1 |

| verified deposit policy records | 1 |

| verified fee courses with conditional deposit scope | 23 |



### Outstanding follow-up



- Graphic Design Top-up (C_AUP006_01): exact current route/intake and applicable fee require confirmation.

- MA Drawing (C_UK006_18): separate current recruiting route/intake and applicable fee require confirmation.

- Three published competitive award cycles: Has ended (deadline 25 February 2026). September 2027 availability remains unconfirmed. Recheck official terms when updated; do not infer permanent cancellation or carry the old deadline forward.

- MA Painting (C_UK006_24) is historical/inactive. Its documented transition links to the existing MA Fine Art (C_UK006_17), avoiding duplicate current results.

- Seven reviewed MAs have a conditional 15% Alumni deduction: GBP 18,000 less GBP 2,700 = GBP 15,300 only with saved university confirmation for the applicant/intake. No individual award is inferred from rule coverage.

- Deposit policy covers 23 verified routes: GBP 2,000 before CAS where a Student visa is required, included in tuition; remaining balance due in full at enrolment. Unknown visa status shows guidance, not a confirmed amount or zero.

- The UCA-linked legacy award remains blocked because it belongs to another university; it is not reclassified as an expired AUP award.

- Comparison form has no scholarship questions. Preserve results with blank residence. Eligibility and award confirmation belong on the scholarship page; comparison notes direct applicants there.

- User supplied result: 212 synthetic comparison API scenarios passed. These are test scenarios, not applicant grants or payments.



Audit file: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\aup-handoff-20261025T004204469177Z\aup-final-audit.json`



Next UK university: UK007.

<!-- university-audit:UK006:final:end -->

<!-- university-audit:UK007:final:start -->
## UK — Aston University (UK007): final saved-data audit

Generated: 2026-10-26T01:04:57.431394+00:00

Status: reviewed with outstanding cases.

| Measure | Audited value |
|---|---:|
| total course records | 55 |
| active courses | 55 |
| inactive courses | 0 |
| verified international fees | 48 |
| pending international fees | 7 |
| verified fee bases | {'annual_tuition': 25, 'first_year_tuition': 22, 'full_time_course_fee': 1} |
| verified fee years | {'2027/28': 28, '2026/27': 20} |
| scholarship rule records | 8 |
| verified scholarship rule records | 8 |
| unverified scholarship rule records | 0 |
| canonical supported rules | 8 |
| verified fee courses with conditional award scope | 42 |
| verified fee courses without supported award scope | 6 |
| mba course records with scholarship terms pending | 2 |
| deposit policy records | 2 |
| verified deposit policy records | 2 |
| verified fee courses with conditional deposit scope | 48 |
| courses with published conditional numeric acceptance deposit | 2 |
| confirmed applicant awards inferred from audit | 0 |

### Unconfirmed routes — reasons retained

- C_AST007_RES_01 — MRes Business and Management: The available MRes course link redirects to a taught MSc. This does not confirm the current MRes intake or its international tuition fee. Follow-up: Confirm the exact recruiting MRes route, entry date, duration and international fee. Do not substitute the taught MSc.
- C_AST007_RES_02 — MSc by Research — Health Sciences: General research-degree guidance does not establish the exact Health Sciences research route, entry date and applicable international fee. Follow-up: Confirm the specific research registration/project, intake, full-time duration, fee year and any bench fees.
- C_AST007_RES_03 — MSc by Research — Engineering & Physical Sciences: Research guidance supports MSc by Research projects, but does not confirm this exact stored route, intake and applicable international tuition. Follow-up: Confirm the exact research registration/project and intake before assigning a departmental annual research fee.
- C_AST007_RES_04 — MPhil — Languages and Social Sciences: Research regulations recognise MPhil awards, but an exact current Languages and Social Sciences route, intake and applicable international fee have not been established. Follow-up: Confirm the precise MPhil registration, recruiting intake, duration and applicable fee. Do not infer a PhD replacement.
- C_UK007_36 — BSc Business and Politics: The supporting Aston course table describes 2021 entry. The tested current course URL returned 404; neither establishes September 2027 recruitment or tuition. Follow-up: Confirm whether this exact degree is recruiting, discontinued or officially replaced; do not duplicate Business and International Relations.
- C_UK007_37 — BSc Business and Sociology: The supporting Aston course table describes 2021 entry. The tested current course URL returned 404; neither establishes September 2027 recruitment or tuition. Follow-up: Confirm the exact current award and recruiting intake or an explicit official replacement. A 404 alone does not prove closure.
- C_UK007_47 — MSc Data Science and Artificial Intelligence: Aston mentions this award on supporting pages, but its course link redirects to authentication. A current public recruiting intake and applicable international fee remain unconfirmed. Follow-up: Obtain a current public course/intake and fee source. Do not automatically replace it with Data Science or Applied Artificial Intelligence.

### Scholarship and deposit follow-up

- MBA January 2027 and September 2027: MBA scholarships are advertised for 2026/27, but the linked terms apply to 2025/26 only. The applicable award and conditions need Aston confirmation for your exact intake. No MBA scholarship is deducted yet. Visit the scholarship page with your award letter.
- Top-up has a conditional GBP 3,000 single Community payment. Exact Top-up entry/non-partner confirmation required; Cadbury applicability was not inferred.
- MPH has conditional September Community GBP 5,500; MPH is excluded from Cadbury.
- Advanced Computer Science has conditional January Community GBP 4,000 or confirmed Cadbury GBP 10,000; never stacked.
- Medicine, Optometry, Pharmacy, Audiology and both MBA course records are excluded from the reviewed Community/Cadbury schemes. This does not prove that no other scholarship exists.
- Deposit amounts remain offer-letter specific. Both MBA course pages publish GBP 5,000 at acceptance, included in tuition; exact offer and waiver confirmation are required for a numeric calculation.
- Comparison has no scholarship questions; blank residence retains results. Confirmation questions belong on the scholarship page.
- User-reported validation: 960 synthetic award/deposit API scenarios passed across 48 fee routes; this is not confirmation of any real award or payment.
- Refresh scheduling is still separate work; this audit does not install an automatic refresh.

Audit file: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\aston-handoff-20261026T010457431394Z\aston-final-audit.json`

Next UK university: UK008.
<!-- university-audit:UK007:final:end -->

<!-- university-audit:UK008:final:start -->
## UK — Bangor University (UK008): final saved-data audit

Generated: 2026-10-29T01:01:23.096797+01:00

Status: **reviewed with outstanding cases**. Public-source review paused; unresolved cases are retained for confirmation.

| Measure | Audited value |
|---|---:|
| total course records | 80 |
| active courses | 79 |
| inactive courses | 1 |
| verified international fees | 21 |
| international restricted courses | 1 |
| outstanding active fee reviews | 57 |
| pending by category | {'confirmed_2027_route_fee_pending': 1, 'fee_band_and_intake_pending': 1, 'identity_mapping_pending': 13, 'language_intake_fee_pending': 1, 'mode_intake_fee_pending': 4, 'research_award_mode_start_fee_pending': 12, 'route_intake_fee_review': 4, 'undergraduate_2027_fee_pending': 19, 'undergraduate_route_intake_pending': 2} |
| verified fee years | {'2026/27': 21} |
| verified fee bases | {'annual_tuition': 21} |
| verified fee courses with conditional award scope | 21 |
| verified fee courses without conditional award scope | 0 |
| verified fee courses with offer letter deposit scope | 21 |
| verified fee courses with duration followup | 3 |
| confirmed applicant awards inferred | 0 |

### Validation and scope

- User-reported regression: 147 synthetic API scenarios passed across 21 verified courses. This audit does not verify real applicant awards or rerun those scenarios.
- Verified fees: 2026/27 annual international tuition. All 21 have conditional actual offer-letter award scope and offer-letter-specific deposit scope.
- Scholarships require saved eligibility facts and the exact confirmed award amount. Published maxima are not automatic deductions. Eligibility questions/messages are retained for later scholarship-page integration; net tuition belongs on compare_tuition.
- Three verified courses retain duration follow-ups: C_UK008_45, C_UK008_46 and C_UK008_49.
- MA Social Work C_UK008_69 remains international-restricted. C_UK008_56 remains a retired duplicate; canonical ABA C_UK008_16 stays active and pending.
- Four September 2027 undergraduate detail corrections used explicitly labelled, pinned UCAS captures after HTTP403; detail verification did not approve 2027/28 fees.
- The 13 identity cases have no approved current mapping; Genomics MSc and Translation Studies MA have historical exact-award evidence only.
- Missing evidence does not establish closure, duplicate identity or scholarship ineligibility. Reopen a case when its missing course/intake/mode/fee evidence or institutional confirmation becomes available.

### All outstanding active fee reviews — reasons retained

- **C_BAN008_01 — BA (Hons) Business and Management (Top-up)** [identity_mapping_pending]: Separate Business and Management Top-up award not established by a standard degree plus general advanced-entry guidance. Confirm exact route and international fee; original export lacked an INTL tuition row. International tuition row count: 0.
- **C_BAN008_RES_01 — MRes Psychology** [research_award_mode_start_fee_pending]: MRes Psychology: exact recruiting award/route not established by a broad Psychology research page. No fixed new intake or fee year selected; no scholarship amount inferred.
- **C_BAN008_RES_02 — MRes Marine Biology** [research_award_mode_start_fee_pending]: MRes Marine Biology: related Ocean Sciences MScRes is a different title/award; no automatic substitution. No fixed new intake or fee year selected; no scholarship amount inferred.
- **C_BAN008_RES_03 — MRes Education** [research_award_mode_start_fee_pending]: MRes Education: MPhil/PhD evidence does not establish exact MRes route. No fixed new intake or fee year selected; no scholarship amount inferred.
- **C_BAN008_RES_04 — MRes Social Policy** [research_award_mode_start_fee_pending]: MRes Social Policy: related broader MARes is not proof of this exact MRes award. No fixed new intake or fee year selected; no scholarship amount inferred.
- **C_BAN008_RES_05 — MRes Sport and Exercise Science** [research_award_mode_start_fee_pending]: MRes Sport and Exercise Science: confirm exact mode/start and whether published research fee band covers this MRes; retain individual duration evidence. No fixed new intake or fee year selected; no scholarship amount inferred.
- **C_BAN008_RES_06 — MPhil (Research) Business** [research_award_mode_start_fee_pending]: Business MPhil: subject page supports MPhil study but exact programme mapping, route, agreed start and mode remain unconfirmed. Retain typical two-year full-time/three-year part-time guidance. No fixed new intake or fee year selected; no scholarship amount inferred.
- **C_BAN008_RES_07 — MScRes Biological Sciences** [research_award_mode_start_fee_pending]: MScRes Biological Sciences accepted award/title and URL correction audited. Stored MRES grouping unchanged; exact mode, start and research fee applicability remain pending. No fixed new intake or fee year selected; no scholarship amount inferred.
- **C_BAN008_RES_08 — MRes Music** [research_award_mode_start_fee_pending]: MRes Music: MARes versus MMusRes award scope unresolved; no automatic replacement. No fixed new intake or fee year selected; no scholarship amount inferred.
- **C_BAN008_RES_09 — MRes Welsh / Cymraeg** [research_award_mode_start_fee_pending]: MRes Welsh/Cymraeg: exact MRes award not established by MPhil/PhD evidence. No fixed new intake or fee year selected; no scholarship amount inferred.
- **C_UK008_01 — BSc (Hons) Accounting and Finance** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_02 — BSc (Hons) Business Management** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_03 — BSc (Hons) Computer Science** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_04 — LLB (Hons) Law** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_05 — BSc (Hons) Psychology** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_06 — BSc (Hons) Marine Biology** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_07 — BSc (Hons) Zoology with Herpetology** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_08 — BSc (Hons) Environmental Science** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_09 — BSc (Hons) Marketing** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_10 — BA (Hons) Criminology and Criminal Justice** [undergraduate_route_intake_pending]: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.
- **C_UK008_11 — BA (Hons) English Literature** [undergraduate_2027_fee_pending]: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending. Course details only; fee verification remains pending.
- **C_UK008_12 — BA (Hons) History** [undergraduate_2027_fee_pending]: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending. Course details only; fee verification remains pending.
- **C_UK008_14 — MBA International Business** [route_intake_fee_review]: Separate stored September MBA record: verify exact course/intake and applicable fee. Do not copy the reviewed January MBA record or retire it as a duplicate without evidence.
- **C_UK008_15 — MSc Data Science** [identity_mapping_pending]: Stored MSc Data Science is not automatically the already-reviewed MSc Advanced Data Science. Confirm exact award/route and current intake.
- **C_UK008_16 — MSc Applied Behaviour Analysis** [route_intake_fee_review]: Active canonical Applied Behaviour Analysis course. Duplicate C_UK008_56 retired; canonical current recruiting intake, mode-specific duration and applicable international fee remain unverified.
- **C_UK008_17 — MSc Environmental Forestry** [mode_intake_fee_pending]: Campus Environmental Forestry URL corrected and audited. Confirm current intake, mode and international fee; do not use the separate distance-learning price.
- **C_UK008_19 — Master of Public Health (MPH)** [identity_mapping_pending]: Exact Master of Public Health (MPH) award not established. MSc Public Health and Health Promotion is a different award and not an automatic replacement.
- **C_UK008_20 — MA Education Studies** [mode_intake_fee_pending]: Education Studies full-time URL corrected. Confirm intended 12-month route and current intake/fee; keep the 15-month placement route and its fee separate.
- **C_UK008_21 — MA Creative Writing** [language_intake_fee_pending]: Separate English and Welsh MA Creative Writing routes exist. Confirm teaching language and upcoming recruiting intake; reviewed headings show 2026 entry. No 2027 fee inferred.
- **C_UK008_22 — MSc Marine Biology** [route_intake_fee_review]: Exact Marine Biology MSc URL corrected and audited. Old September 2026 heading does not confirm an upcoming intake or applicable fee.
- **C_UK008_28 — BSc (Hons) Business Management (with Foundation Year)** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_29 — BSc (Hons) Computer Science (with Foundation Year)** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_30 — BSc (Hons) Marine Biology & Oceanography** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_31 — BSc (Hons) Zoology with Animal Behaviour** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_32 — BSc (Hons) Sport and Exercise Science** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_33 — BSc (Hons) Healthcare Science** [identity_mapping_pending]: Generic Healthcare Science record does not identify a confirmed specialist award/route. Confirm speciality and recruiting intake before assigning fees.
- **C_UK008_34 — BSc (Hons) Physical Geography** [identity_mapping_pending]: Physical Geography and combined Physical Geography/Oceanography are different titles. No replacement accepted; exact stored award/current route remains pending.
- **C_UK008_35 — BSc (Hons) Forestry** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; fee verification remains pending.
- **C_UK008_42 — MSc Clinical and Health Psychology** [route_intake_fee_review]: Clinical and Health Psychology exact MSc found; course advertises September 2026. Confirm upcoming intake and chosen mode before assigning its fee.
- **C_UK008_43 — MSc Cognitive Neuroscience** [identity_mapping_pending]: Exact MSc Cognitive Neuroscience route/intake not established. Do not replace automatically with related neuroscience awards.
- **C_UK008_44 — MSc Environmental Management** [identity_mapping_pending]: Stored MSc Environmental Management differs from Environmental and Business Management MSc and Environmental Management MBA. Exact award/accepted replacement remains pending.
- **C_UK008_47 — LLM International Criminal Law and Human Rights** [identity_mapping_pending]: International Criminal Law and Human Rights record remains active. Shared candidate with C_UK008_18 does not prove duplicate identity; no retirement approved.
- **C_UK008_51 — BA (Hons) Linguistics** [identity_mapping_pending]: Stored BA Linguistics differs from related combined awards. Exact award and forthcoming intake require confirmation.
- **C_UK008_52 — BMus (Hons) Music** [mode_intake_fee_pending]: Exact BMus Music W302 URL/code corrected, not BA Music W300. Confirm current intake and mode-specific duration/fee.
- **C_UK008_53 — BA (Hons) Drama, Theatre and Performance** [undergraduate_route_intake_pending]: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.
- **C_UK008_54 — BA (Hons) Politics** [undergraduate_2027_fee_pending]: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending. Course details only; fee verification remains pending.
- **C_UK008_55 — BA (Hons) Sociology** [undergraduate_2027_fee_pending]: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending. Course details only; fee verification remains pending.
- **C_UK008_57 — MSc Medical Molecular Biology with Genetics** [confirmed_2027_route_fee_pending]: MSc Medical Molecular Biology with Genetics: official September 2027 one-year full-time route supported. GBP 26,000 including GBP 5,000 bench fee belongs to September 2026 only. Obtain 2027/28 fee; do not add bench fee twice.
- **C_UK008_58 — MSc Genomics and Precision Medicine** [identity_mapping_pending]: Former Genomics and Precision Medicine URL returned broader Medical Sciences page. Confirm exact current recruiting route, mode, duration and intake. A redirect or historical fee table proves neither closure nor availability.
- **C_UK008_59 — MA Music Education** [mode_intake_fee_pending]: Exact Music Education MA shows September 2026; GBP 22,500 relates to 2026/27. Confirm next recruiting intake and mode-specific duration/fee.
- **C_UK008_60 — MA Translation Studies** [identity_mapping_pending]: Translation Studies has historical course/fee evidence, but exact forthcoming taught route/intake not established. Redirect or capture failure is not closure proof; do not substitute a research award.
- **C_UK008_61 — MA Philosophy and Religion** [identity_mapping_pending]: Exact Philosophy and Religion MA recruiting route not established. Related PhD evidence does not confirm this taught award.
- **C_UK008_63 — PhD Agriculture** [research_award_mode_start_fee_pending]: Agriculture PhD exact URL corrected and audited. Preserve published duration range and full/part-time wording; exact start/mode and fee-band applicability still pending.
- **C_UK008_64 — PhD Ocean Sciences** [research_award_mode_start_fee_pending]: Exact PhD URL supported. Variable start/mode and duration evidence retained; no new fixed start, duration or verified fee selected. Course details only; fee verification remains pending.
- **C_UK008_65 — PhD Law** [research_award_mode_start_fee_pending]: Exact PhD URL supported. Variable start/mode and duration evidence retained; no new fixed start, duration or verified fee selected. Course details only; fee verification remains pending.
- **C_UK008_68 — PGCE Primary (with QTS)** [identity_mapping_pending]: PGCE Primary with QTS generic stored record: confirm English versus Welsh route, exact code and upcoming intake. Preserve saved dedicated PGCE follow-up for final handoff.
- **C_UK008_70 — MSc Nanotechnology and Microfabrication** [fee_band_and_intake_pending]: January 2027 recruitment and one-year full-time route supported. Subject fee-band conflict remains unresolved; no fee or scholarship/deposit scope proposed. Course details only; fee verification remains pending.

Audit file: `review/bangor-final-audit-prepared.json`

Per-course historical reasons, source discrepancies, identity questions and saved audit follow-ups are retained in the audit JSON.
Next UK university: UK009 Bath Spa University.
<!-- university-audit:UK008:final:end -->

<!-- university-audit:UK018:research-19:start -->
## Cardiff Metropolitan University (UK018) — research-course follow-up, 9 December 2026

The 19 research-course cases were reviewed for exact award/title, supervisor, published duration and future intake evidence. Cardiff Met publishes school-level MPhil/PhD families and MRes family pages, but several stored titles do not match an exact current named route. No named supervisor, course-specific 2027 intake capacity, or case-specific fee import is supported. Published award duration ranges are recorded by full/part-time mode; the records do not confirm study mode. All 19 remain pending within the 160 active fee reviews; no database changes were made.

The general international calendar lists a 20 September 2027 MRes and Research start with 1 June application, 9 July conditions and 16 July deposit deadlines. Research applicant guidance also describes school-dependent intake points and says not all research courses are available on every date. Treat the 2027 date as calendar evidence only until each school confirms the exact route and capacity.

Per-course review: `data/universities/uk/cardiff_met/research-19-review-20261209.md` and `.json`.
<!-- university-audit:UK018:research-19:end -->

<!-- university-audit:UK018:final-audit:start -->
## Cardiff Metropolitan University (UK018) — final audit, 9 December 2026

**Final status: reviewed with outstanding cases.** The user-provided audit summary reconciles to 209 records, 208 active, one inactive, 48 verified fee receipts, 160 outstanding active fee reviews, and zero undergraduate application checks queued. The active records reconcile exactly: 208 = 48 + 160. The 160 saved case reasons sum correctly across 11 groups. No database or fee writes were made. The full audit JSON reported on the user's Windows machine was not available here; these counts are reconciled from the supplied console output and saved documentary reviews.

Per-course evidence remains in `data/universities/uk/cardiff_met/remaining160-review-20261209.json`; the 19 research records are detailed in `data/universities/uk/cardiff_met/research-19-review-20261209.json`.
<!-- university-audit:UK018:final-audit:end -->

<!-- university-audit:UK019:baseline-start -->
## Cardiff University (UK019) — pending; return after intake confirmation, 9 December 2026

The project snapshot has 200 core course rows (69 UG, 131 PG, including PhD, MRes and professional doctorate titles), 18 separate research rows, 400 main tuition rows and 36 research tuition rows. The legacy and current research CSVs disagree on two titles. All 174 core records stored with September/October 2026 starts need a future-intake check before they can be considered for import. No 2027/28 intake or registration date is assumed from a past start date. No course, fee, scholarship or deposit writes were made.

The January screen covered 26 saved core records: 21 are not listed on Cardiff’s current January catalogue, two have title/route mismatches, two have route/duration mismatches, and C_UK019_50 is an exact route with conflicting start dates (14 January on the course page versus 25 January on the index). The seven separately prepared January routes (C_UK019_201–207) are excluded for now under the user's close-deadline decision and must remain preview-only. Do not run the importer. The 18 separate research records also have past 2026 starts and need exact future intake, supervisor, mode and fee confirmation.

### Pending cases to resolve when Cardiff confirms future intake/registration

- Confirm the next available intake and application/registration dates for the 174 core records stored with September/October 2026 starts and the 18 research records. Reconcile each saved course identity and award to the current official route.
- Recheck the January records if a later January cohort is published. Do not carry the 2027 January routes or their deadlines forward to a future cycle. The seven new January 2027 routes remain excluded; C_UK019_50 remains held until Cardiff resolves its start-date conflict.
- Verify course-specific 2027/28 tuition, fee basis and applicable residency category. The 400 core and 36 research fee rows are seed data; none has been mapped as verified current course tuition for a future intake.
- Confirm scholarship eligibility and any actual deduction separately. No course-specific deduction or net tuition has been verified. Do not use the seeded flat scholarship amounts as awards.
- Review deposit applicability by course, domicile and offer letter. The published PGT policy does not establish an applicant-specific amount or deadline for every route, and it does not apply automatically to research records.
- Resolve the two title differences between the legacy/current research CSVs, MPhil/MRes/MSc Research Methods classifications, and the combined Archaeology and Conservation / Social Science Research Methods cases.

Official starting points: [undergraduate course search](https://www.cardiff.ac.uk/study/undergraduate/courses/search), [postgraduate taught course index](https://www.cardiff.ac.uk/study/postgraduate/taught/courses), [January 2027 courses](https://www.cardiff.ac.uk/study/postgraduate/taught/postgraduate-january-start-courses), and [2027/28 postgraduate deposit guidance](https://www.cardiff.ac.uk/study/postgraduate/tuition-fees/deposits-for-cardiff-university-programmes).

Per-course baseline and January evidence: `data/universities/uk/cardiff_university/uk019_218_review_batch1_20261209.md` and `.json`; prepared-but-excluded January preview: `data/universities/uk/cardiff_university/january7_route_records_2026_27.json`. No database changes were made.

**Disposition:** pending with outstanding cases; revisit Cardiff University after its future intake and registration dates are confirmed. **Next university:** UK020 City St George's, University of London.
<!-- university-audit:UK019:baseline-end -->



<!-- university-audit:UK020:initial-review:start -->
## UK — City St George’s, University of London (UK020): initial review in progress; 33-route deadline first pass complete, 9 December 2026

The initial snapshot contains 200 core records, 13 research records, 400 core seed-fee rows and 26 research seed-fee rows. Of the core rows, 160 start in September 2026, 7 in October 2026 and 33 in January 2027. The stored 2026 starts are past. All 33 January records remain held from import pending exact route, intake, fee and case review.

The deadline review screened every January record against the user’s **9 December 2026–10 January 2027 inclusive** exclusion window. It found zero confirmed course application deadlines and zero confirmed student-registration deadlines inside that window. Three confirmed January LLM routes (`C_UK020_148`, `C_UK020_187`, `C_UK020_197`) have a 4 January 2027 CAS issuance cutoff, which is a separate visa-document deadline and does not establish an application or registration cutoff. Two separate Genomic Medicine module deadlines are inferred as 13 and 27 December from the one-month-before policy; neither applies to the saved full MSc record.

Other dated findings: MSc Occupational Therapy and MSc Physiotherapy publish August 2027 starts, with a UCAS date of 13 January (outside the window); online Global MBA has a final application date of 17 January (outside the window), while its stored January start is wrong and the listed August 2026 registration instalment is past. Most postgraduate application deadlines are rolling/capacity-based; registration invitations are normally issued 4–6 weeks before course start, not as a fixed deadline. Remaining unmatched or changed routes stay pending.

Follow-up disposition for the other records: Global Finance Online (`C_UK020_132`) is February 2027 with rolling applications and registration at least five days before induction (exact induction date not stated); Charity Marketing and NGO Management (`C_UK020_75`, `C_UK020_129`) are October 2027 new-entry courses; the Genomic Medicine MSc (`C_UK020_164`) is September 2027, while two separate standalone modules have inferred application cutoffs 13 and 27 December 2026. Medical Ethics and Clinical Neuroscience Practice show September 2027; Heart Failure is closed/redeveloping; Global Health, Law Conversion and several legacy course titles remain unconfirmed or mismatched. See `uk020_january_routes_followup_disposition_review_20261209.md`. Second pass on four priority cases: the Master of Laws, Maritime Law LLM and Public International Law and Human Rights LLM have January 2027 entries and a 4 January CAS issuance cutoff, but no fixed course application or registration cutoff was found; CAS is a separate visa deadline. Advanced Clinical Practice is listed for January but its page currently says applications are not open; its apprenticeship pathway requires at least 8 weeks, and the stored Musculoskeletal/one-year description does not match the general 3-year part-time course. All remain unauthorized for import. No database writes/imports, fee updates, scholarship deductions or deposit values were applied. Seed values remain unverified. Cardiff UK019 remains pending with outstanding cases; UK020 is the active university.

Details: `data/universities/uk/city_st_georges/uk020_initial_review_20261209.md`, `uk020_initial_review_20261209.json`, `uk020_january_routes_deadline_review_20261209.md`, `uk020_january_routes_deadline_review_20261209.json`, and `uk020_january_routes_first_pass_20261209.csv`.

Follow-up as of 14 December 2026: source/database inventory reconciliation found 175 core IDs plus 13 research IDs in the live listing; missing IDs C_UK020_101–125 and C_UK020_201–225 remain pending. Route pages for the 24 duplicate IDs C_UK020_52–75 have been reviewed in groups, but duplicate ID/tuition ownership remains unresolved. For the two exact MRes route/fee matches, general City guidance says most postgraduate applications are rolling until full, registration is required within 21 days after the official start date, and the offer letter gives deposit amount and acceptance deadlines. Exact course cutoff/start day/deposit remain unconfirmed; no import was made. See `data/universities/uk/city_st_georges/uk020_inventory_reconciliation_20261214.md`, `uk020_research_records_group_review_20261214.md`, and `uk020_collision_review_C52_C55_20261214.md`.

Financial follow-up on 15 December 2026 for C_UK020_177, 185, 187 and 192: Journalism PhD 2026/27 fees are verified but its next intake is not; online Global Health has September 2027 entry with 2027/28 tuition TBC and applications not open; Maritime Law January 2027 fees/duration are verified for 2026/27, with conditional awards and deposit still unresolved; Computer Science integrated-foundation route is confirmed but international fee applicability remains pending. No application or registration deadline through 10 January was confirmed for these four; CAS 4 January is separate. All four remain pending; no database changes/imports. Details are in `data/universities/uk/city_st_georges/uk020_group_review_C176_C200_20261214.md` and the updated ledger.
<!-- university-audit:UK020:initial-review:end -->

## UK020 final reconciliation and scheduler handoff — 15 December 2026

The UK020 source inventory and saved import batches are reconciled to the latest user-reported batch output. The core source has 200 rows / 175 distinct IDs; the separate research source has 13 IDs. The latest user-provided live database listing (14 December) reported 175 core + 13 research records. Eleven applied batches represent 64 distinct course IDs and 128 Home/International tuition rows. Batch 11 has user-reported successful apply and repeat dry run. The user supplied successful `--apply` output for each; batch 8 also has a post-import Django-shell audit. Batch 10 has a successful apply and repeat dry run reported by the user. This workspace did not independently query the live database. Keep the other 111 source core IDs and all 13 research records in their recorded review states; 24 IDs C_UK020_52–75 remain collision-pending, and C_UK020_101–125 / 201–225 remain absent-ID placeholders. Preserve the 15 December 2026–10 January 2027 application/registration deadline exclusion. Full reconciliation: `data/universities/uk/city_st_georges/uk020_final_reconciliation_20261215.md`. User-reported total after batch 11: 64 courses / 128 tuition rows. Batch 10 and batch 11 both have user-reported successful apply output and passing repeat dry runs. Batch 11 imported C_UK020_126–128, 130 and 131 (5 courses, 10 fee rows). Live database not independently queried. C_UK020_94 remains pending professional approval; C_UK020_95–98 and 100 remain pending route/title confirmation.

**Scheduler scope confirmed by Daniel:** after UK020 review is complete, the automatic update scheduler should cover all UK universities already scraped/reviewed, UK001–UK020, including universities and records with outstanding cases. Unresolved records must remain watch-only until source evidence is checked. The current `scraper_scheduler` runner is TCD-specific, not a UK-wide scheduler. Finish UK020, then build and review the UK-wide refresh workflow; only afterward proceed to Ireland. Do not start UK021 in this phase.


### UK020 batch 11 financial review — 15 December 2026

C_UK020_126, 127, 128, 130 and 131 now have matched September 2027 routes, 2027/28 fees, 12-month full-time duration and £2,000 deposits. Bayes admissions are rolling, with registration at least five days before the September induction; these requirements are outside the 10 January cutoff. Conditional scholarships remain scenarios only, with no personal award confirmed; baseline net equals gross. Batch 11 is user-reported applied (5 courses, 10 fee rows), and the repeat dry run passed. Keep C_UK020_129 pending and review C_UK020_132–133 separately as February 2027 online routes. See `data/universities/uk/city_st_georges/uk020_financial_followup_C126_C131_20261215.md`.


Batch 11 status update, 15 December 2026: user supplied successful `import_uk020_verified_batch11 --apply` output for C_UK020_126, 127, 128, 130, 131, plus a passing post-import dry run. These records are marked user-reported imported. Aggregate UK020 batch total is 64 course records / 128 tuition rows across eleven batches; live database not independently queried.


### UK020 online-route follow-up: C_UK020_132–133 — 15 December 2026

Official pages confirm Global Finance online MSc February 2027 (24 months, £18,500 whole-course price, £1,000 deposit, apply by 29 January) and Global MBA Online February 2027 (24 months, £29,000 whole-course price, £3,000 deposit, final application deadline 17 January). Both deadlines are outside 10 January. Scholarship rules are conditional; no personal award is confirmed, so net stays gross. Both remain pending because the tuition model does not distinguish whole-course from annual pricing; Global Finance’s exact registration date is not published, and the Global MBA page lists August/December 2026 payments needing admissions clarification. No import. Report: `data/universities/uk/city_st_georges/uk020_online_routes_followup_C132_C133_20261215.md`.
