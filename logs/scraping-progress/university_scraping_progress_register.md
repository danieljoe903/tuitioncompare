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




| UK | 146, confirmed by user database export | 19 | 127 | 18 prior universities and Cardiff University have been reviewed or marked pending with documented cases; see university entries below |




| Ireland / IE (IR) | Not yet audited | No completed university reconciliation established | Not yet audited | Scheduled after UK; Trinity College Dublin has earlier preview work |









The 130 UK universities are a pending queue, not a list of verified/unverified fees. The complete named inventory has not been supplied in the available material. Do not invent names or assume which school is next.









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
| UK020 | City St George's, University of London | Initial review in progress; January routes held for exact route/deadline checks |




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



Generated: 2026-10-29T00:03:44.978249+00:00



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

- **C_UK008_01 — BSc (Hons) Accounting and Finance** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_02 — BSc (Hons) Business Management** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_03 — BSc (Hons) Computer Science** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_04 — LLB (Hons) Law** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_05 — BSc (Hons) Psychology** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_06 — BSc (Hons) Marine Biology** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_07 — BSc (Hons) Zoology with Herpetology** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_08 — BSc (Hons) Environmental Science** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_09 — BSc (Hons) Marketing** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_10 — BA (Hons) Criminology and Criminal Justice** [undergraduate_route_intake_pending]: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.

- **C_UK008_11 — BA (Hons) English Literature** [undergraduate_2027_fee_pending]: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_12 — BA (Hons) History** [undergraduate_2027_fee_pending]: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_14 — MBA International Business** [route_intake_fee_review]: Separate stored September MBA record: verify exact course/intake and applicable fee. Do not copy the reviewed January MBA record or retire it as a duplicate without evidence.

- **C_UK008_15 — MSc Data Science** [identity_mapping_pending]: Stored MSc Data Science is not automatically the already-reviewed MSc Advanced Data Science. Confirm exact award/route and current intake.

- **C_UK008_16 — MSc Applied Behaviour Analysis** [route_intake_fee_review]: Active canonical Applied Behaviour Analysis course. Duplicate C_UK008_56 retired; canonical current recruiting intake, mode-specific duration and applicable international fee remain unverified.

- **C_UK008_17 — MSc Environmental Forestry** [mode_intake_fee_pending]: Campus Environmental Forestry URL corrected and audited. Confirm current intake, mode and international fee; do not use the separate distance-learning price.

- **C_UK008_19 — Master of Public Health (MPH)** [identity_mapping_pending]: Exact Master of Public Health (MPH) award not established. MSc Public Health and Health Promotion is a different award and not an automatic replacement.

- **C_UK008_20 — MA Education Studies** [mode_intake_fee_pending]: Education Studies full-time URL corrected. Confirm intended 12-month route and current intake/fee; keep the 15-month placement route and its fee separate.

- **C_UK008_21 — MA Creative Writing** [language_intake_fee_pending]: Separate English and Welsh MA Creative Writing routes exist. Confirm teaching language and upcoming recruiting intake; reviewed headings show 2026 entry. No 2027 fee inferred.

- **C_UK008_22 — MSc Marine Biology** [route_intake_fee_review]: Exact Marine Biology MSc URL corrected and audited. Old September 2026 heading does not confirm an upcoming intake or applicable fee.

- **C_UK008_28 — BSc (Hons) Business Management (with Foundation Year)** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_29 — BSc (Hons) Computer Science (with Foundation Year)** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_30 — BSc (Hons) Marine Biology & Oceanography** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_31 — BSc (Hons) Zoology with Animal Behaviour** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_32 — BSc (Hons) Sport and Exercise Science** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_33 — BSc (Hons) Healthcare Science** [identity_mapping_pending]: Generic Healthcare Science record does not identify a confirmed specialist award/route. Confirm speciality and recruiting intake before assigning fees.

- **C_UK008_34 — BSc (Hons) Physical Geography** [identity_mapping_pending]: Physical Geography and combined Physical Geography/Oceanography are different titles. No replacement accepted; exact stored award/current route remains pending.

- **C_UK008_35 — BSc (Hons) Forestry** [undergraduate_2027_fee_pending]: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_42 — MSc Clinical and Health Psychology** [route_intake_fee_review]: Clinical and Health Psychology exact MSc found; course advertises September 2026. Confirm upcoming intake and chosen mode before assigning its fee.

- **C_UK008_43 — MSc Cognitive Neuroscience** [identity_mapping_pending]: Exact MSc Cognitive Neuroscience route/intake not established. Do not replace automatically with related neuroscience awards.

- **C_UK008_44 — MSc Environmental Management** [identity_mapping_pending]: Stored MSc Environmental Management differs from Environmental and Business Management MSc and Environmental Management MBA. Exact award/accepted replacement remains pending.

- **C_UK008_47 — LLM International Criminal Law and Human Rights** [identity_mapping_pending]: International Criminal Law and Human Rights record remains active. Shared candidate with C_UK008_18 does not prove duplicate identity; no retirement approved.

- **C_UK008_51 — BA (Hons) Linguistics** [identity_mapping_pending]: Stored BA Linguistics differs from related combined awards. Exact award and forthcoming intake require confirmation.

- **C_UK008_52 — BMus (Hons) Music** [mode_intake_fee_pending]: Exact BMus Music W302 URL/code corrected, not BA Music W300. Confirm current intake and mode-specific duration/fee.

- **C_UK008_53 — BA (Hons) Drama, Theatre and Performance** [undergraduate_route_intake_pending]: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.

- **C_UK008_54 — BA (Hons) Politics** [undergraduate_2027_fee_pending]: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_55 — BA (Hons) Sociology** [undergraduate_2027_fee_pending]: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_57 — MSc Medical Molecular Biology with Genetics** [confirmed_2027_route_fee_pending]: MSc Medical Molecular Biology with Genetics: official September 2027 one-year full-time route supported. GBP 26,000 including GBP 5,000 bench fee belongs to September 2026 only. Obtain 2027/28 fee; do not add bench fee twice.

- **C_UK008_58 — MSc Genomics and Precision Medicine** [identity_mapping_pending]: Former Genomics and Precision Medicine URL returned broader Medical Sciences page. Confirm exact current recruiting route, mode, duration and intake. A redirect or historical fee table proves neither closure nor availability.

- **C_UK008_59 — MA Music Education** [mode_intake_fee_pending]: Exact Music Education MA shows September 2026; GBP 22,500 relates to 2026/27. Confirm next recruiting intake and mode-specific duration/fee.

- **C_UK008_60 — MA Translation Studies** [identity_mapping_pending]: Translation Studies has historical course/fee evidence, but exact forthcoming taught route/intake not established. Redirect or capture failure is not closure proof; do not substitute a research award.

- **C_UK008_61 — MA Philosophy and Religion** [identity_mapping_pending]: Exact Philosophy and Religion MA recruiting route not established. Related PhD evidence does not confirm this taught award.

- **C_UK008_63 — PhD Agriculture** [research_award_mode_start_fee_pending]: Agriculture PhD exact URL corrected and audited. Preserve published duration range and full/part-time wording; exact start/mode and fee-band applicability still pending.

- **C_UK008_64 — PhD Ocean Sciences** [research_award_mode_start_fee_pending]: Exact PhD URL supported. Variable start/mode and duration evidence retained; no new fixed start, duration or verified fee selected. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_65 — PhD Law** [research_award_mode_start_fee_pending]: Exact PhD URL supported. Variable start/mode and duration evidence retained; no new fixed start, duration or verified fee selected. Course details only; no verified fee, scholarship deduction or deposit amount added.

- **C_UK008_68 — PGCE Primary (with QTS)** [identity_mapping_pending]: PGCE Primary with QTS generic stored record: confirm English versus Welsh route, exact code and upcoming intake. Preserve saved dedicated PGCE follow-up for final handoff.

- **C_UK008_70 — MSc Nanotechnology and Microfabrication** [fee_band_and_intake_pending]: January 2027 recruitment and one-year full-time route supported. Subject fee-band conflict remains unresolved; no fee or scholarship/deposit scope proposed. Course details only; no verified fee, scholarship deduction or deposit amount added.



Audit file: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\bangor-handoff-20261029T000344978249Z\bangor-final-audit.json`



Per-course historical reasons, source discrepancies, identity questions and saved audit follow-ups are retained in the audit JSON.

Next UK university: UK009 Bath Spa University.

<!-- university-audit:UK008:final:end -->

<!-- university-audit:UK009:final:start -->
## UK — Bath Spa University (UK009): final saved-data audit

Generated: 2026-10-30T01:07:58.895531+00:00

Status: **reviewed with outstanding cases**. All 45 unresolved fee reviews remain open with specific evidence gaps.

| Measure | Audited value |
|---|---:|
| total course records | 108 |
| active courses | 108 |
| verified international fees | 63 |
| outstanding active fee reviews | 45 |
| inactive courses | 0 |
| verified fee years | {"2027/28": 62, "2026/27": 1} |
| verified fee bases | {"annual_tuition": 63} |
| known closed september 2027 intake records | 3 |
| confirmed applicant awards inferred | 0 |
| reviewed conditional scholarship rules | 3 |
| verified fee courses with reviewed scholarship scope | 57 |
| verified fee courses with individual deposit information all years | 57 |
| verified study modes | {"full_time": 61, "part_time": 2} |
| verified intake years | {"2027": 63} |
| reviewed conditional iro rules | 2 |
| verified fee courses with conditional iro scope | 56 |
| verified fee courses without reviewed iro scope | 7 |
| verified fee courses with individual deposit information | 57 |
| numeric deposit quotes inferred | 0 |
| verified fee courses with individual deposit information 2027 28 | 56 |

### Validation and evidence limits

675 synthetic API scenarios were rerun by this audit command. No real applicant award or offer letter is independently verified. This is a saved-data audit; university sources are not re-fetched. Product Design TT18 used an explicitly recorded reviewed UCAS capture after HTTP403; its capture date/hash and live failure remain in fee provenance. The capture fallback expires after 14 days; this is separate from a future source refresh or scheduler policy.

### Frontend and funding requirements

- Scholarship eligibility questions, saved answers and confirmation messages belong on the scholarship page. No eligibility questions on compare_tuition.
- Compare_tuition displays verified gross tuition, the confirmed applicable tuition deduction, net tuition, and verified deposit information or confirmation guidance. Unknown amounts remain unknown, not zero.
- Net tuition subtracts only a confirmed matching tuition award for the exact course, intake, mode, currency and comparison period. No automatic GBP 2,000 deduction, stacking or later-year recurrence is inferred.
- Deposits are credited against tuition; they are not extra fees or a second scholarship/net deduction.
- The published GBP 3,000 minimum, potentially rising to full tuition, is general information, not every applicant’s required deposit or a verified September 2027 deadline.
- For PGCE Primary X100 and online Educational Leadership retain: **“Scholarship applicability awaiting confirmation.”** and **“Confirm deposit amount and deadline with Bath Spa.”**
- X100 cannot sponsor visas; an existing right to study in the UK is required. This does not exclude every Non-UK applicant.
- Online, part-time, low-residency and London routes retain their separate reviewed funding scopes. No campus rule is inherited merely from the university name.
- Scheduler implementation remains deferred until the UK university reviews are complete.

### Outstanding fee reviews

| Blocker | Courses |
|---|---:|
| Research award/mode/intake/fee mapping | 10 |
| Exact identity, route, provider or intake confirmation | 28 |
| Current exact course source unavailable | 3 |
| September 2027 intake closed | 3 |
| Published mode/fee conflict | 1 |

### All 45 outstanding cases — reasons and next action

- **C_BAS009_RES_01 — Master of Philosophy (MPhil) in Fine Art**: MPhil research admissions are supervisor-led with March/October starts; the subject label Fine Art does not establish an exact independently awarded course, full/part-time route, subject fee band, minimum/maximum duration or confirmed intake. Generic MPhil fees cannot validate the stored September start and two-year duration. Next action: Retain fee review; obtain award/subject, supervisor, mode, start and fee confirmation.
- **C_BAS009_RES_02 — Master of Philosophy (MPhil) in Humanities**: MPhil research admissions are supervisor-led with March/October starts; the subject label Humanities does not establish an exact independently awarded course, full/part-time route, subject fee band, minimum/maximum duration or confirmed intake. Generic MPhil fees cannot validate the stored September start and two-year duration. Next action: Retain fee review; obtain award/subject, supervisor, mode, start and fee confirmation.
- **C_BAS009_RES_03 — Master of Philosophy (MPhil) in Music**: MPhil research admissions are supervisor-led with March/October starts; the subject label Music does not establish an exact independently awarded course, full/part-time route, subject fee band, minimum/maximum duration or confirmed intake. Generic MPhil fees cannot validate the stored September start and two-year duration. Next action: Retain fee review; obtain award/subject, supervisor, mode, start and fee confirmation.
- **C_BAS009_RES_04 — Master of Philosophy (MPhil) in Education**: MPhil research admissions are supervisor-led with March/October starts; the subject label Education does not establish an exact independently awarded course, full/part-time route, subject fee band, minimum/maximum duration or confirmed intake. Generic MPhil fees cannot validate the stored September start and two-year duration. Next action: Retain fee review; obtain award/subject, supervisor, mode, start and fee confirmation.
- **C_BAS009_RES_05 — Master of Philosophy (MPhil) in Psychology**: MPhil research admissions are supervisor-led with March/October starts; the subject label Psychology does not establish an exact independently awarded course, full/part-time route, subject fee band, minimum/maximum duration or confirmed intake. Generic MPhil fees cannot validate the stored September start and two-year duration. Next action: Retain fee review; obtain award/subject, supervisor, mode, start and fee confirmation.
- **C_BAS009_RES_06 — Master of Philosophy (MPhil) in Biology**: MPhil research admissions are supervisor-led with March/October starts; the subject label Biology does not establish an exact independently awarded course, full/part-time route, subject fee band, minimum/maximum duration or confirmed intake. Generic MPhil fees cannot validate the stored September start and two-year duration. Next action: Retain fee review; obtain award/subject, supervisor, mode, start and fee confirmation.
- **C_BAS009_RES_07 — Master of Philosophy (MPhil) in Business and Management**: MPhil research admissions are supervisor-led with March/October starts; the subject label Business and Management does not establish an exact independently awarded course, full/part-time route, subject fee band, minimum/maximum duration or confirmed intake. Generic MPhil fees cannot validate the stored September start and two-year duration. Next action: Retain fee review; obtain award/subject, supervisor, mode, start and fee confirmation.
- **C_BSU009_01 — BA (Hons) Business and Management (Top-up)**: Two stored Business and Management top-up records may overlap, but exact delivery partner/campus, award code, intake and international fee are not established. Current London/ESL listings are not proof of duplicate identity; ESL says it is not accepting new BSU students. No automatic merge or retirement. Next action: Retain both records pending provider and canonical-route confirmation.
- **C_UK009_02 — BSc (Hons) Accounting and Finance**: BSc Accounting and Finance is not established by the current catalogue. The MSc programme/prospectus is a different qualification; no UG fee inherited. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_06 — BA (Hons) Marketing and Brand Management**: Current Brand Marketing and Management is an MA; Fashion Marketing and Management is a different BA. Neither proves the stored BA Marketing and Brand Management. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_100 — CertHE Business and Management**: Exact CertHE Business Management is published at BSU London Hackney for one year full time; its chbm-ldn application connector currently exposes no dated course option. Do not use a BA fee or assume September 2027. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_18 — MSc Accounting and Finance**: MSc Accounting and Finance appears in the 2026/27 prospectus and older new-course listings. Current new-course HTML provides no live course link establishing a 2027 intake and exact fee; historical existence does not establish closure or current fee. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_24 — MA Fashion Management**: MA Fashion Management appears in older prospectus/programme documents, but no current exact course page, dated application option and fee have been established. Historical programme structure is not a 2027 fee quote. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_25 — MA Design (Communication Design)**: Current route awards MA Visual Communication, not stored MA Design (Communication Design). A related subject and older design URL do not establish exact renamed-course equivalence. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_26 — BA (Hons) Business and Management (Top-Up)**: Two stored Business and Management top-up records may overlap, but exact delivery partner/campus, award code, intake and international fee are not established. Current London/ESL listings are not proof of duplicate identity; ESL says it is not accepting new BSU students. No automatic merge or retirement. Next action: Retain both records pending provider and canonical-route confirmation.
- **C_UK009_27 — BA (Hons) Business and Management with Foundation Year**: Business Management foundation routes exist at different London/partner providers. The record does not identify exact delivery provider, campus, foundation structure, intake and international fee. ESL says it is not currently accepting new students; this cannot close other BSU routes. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_28 — BSc (Hons) Health and Social Care Management with Foundation Year**: Foundation Health and Social Care Management is listed through London/partner delivery. The Hackney three-year BSc page does not establish this foundation route/provider/intake or its fee. ESL acceptance restriction is provider-specific. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_29 — BSc (Hons) Computer Science with Integrated Foundation Year**: Official undergraduate prospectus notice closes Integrated Foundation Year Computer Science to new September 2027 applications. Retain history; do not use standard three-year Computer Science fee or deactivate all years. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_30 — BA (Hons) Fine Art with Foundation Year**: Official notice closes Integrated Foundation Year Art and Design to new September 2027 applications. The Fine Art foundation route cannot inherit standard BA fee/intake. Other intakes and record status remain unconfirmed. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_38 — BSc (Hons) Forensic Psychology**: MSc Investigative Forensic Psychology is postgraduate and BSc Psychology is generic; neither establishes stored BSc Forensic Psychology. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_39 — BA (Hons) Education (Early Childhood Studies)**: Current BA Early Childhood Studies and generic BA Education are separate published awards. Exact equivalence to BA Education (Early Childhood Studies) requires confirmation, not a subject similarity match. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_43 — MSc Psychology (Conversion)**: The course URL now redirects to Explore Psychology; its index.php variant returns 404. Search retains older MSc Psychology (Conversion) fees/details, but no current exact source plus dated application option can be validated. Do not import cached facts as current verification. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_48 — MA Music Performance**: Current BA Music (Performance) is undergraduate. It does not establish stored MA Music (Performance); generic MA Music cannot be assumed to be this named pathway. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_52 — BA (Hons) Politics, Philosophy and Economics**: Separate Politics, Philosophy/Ethics and Economics subjects do not establish a current single BA Politics, Philosophy and Economics award, its intake or fee. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_55 — MA Global Heritage Management**: Published MA Heritage Management lacks the stored Global designation. Exact historical rename/pathway equivalence has not been established; no automatic fee transfer. C_UK009_47 already holds the verified MA Heritage Management route; do not rename this record into that route or retire it without confirming whether Global denotes a separate course or an erroneous duplicate. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_63 — BA (Hons) Product and Furniture Design**: Current BA Product Design is a different displayed award from BA Product and Furniture Design. Its current connector lists foundation/placement options only, so neither exact rename nor standard three-year dated intake is established. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_64 — BA (Hons) Textile Design**: BA Fashion Textiles exists, but it is not sufficient evidence of the stored standalone BA Textile Design award. Confirm exact route or historical replacement. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_68 — BA (Hons) Drama (Musical Theatre)**: Current BA Musical Theatre does not by itself establish the stored BA Drama (Musical Theatre) pathway. Confirm route equivalence and exact award before importing. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_73 — BA (Hons) English Literature and History**: No exact current BA English Literature and History award was established. Separate subject pages and other combined awards do not establish this combination, intake or fee. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_77 — MA Nature and Travel Writing**: Course facts say two years part time/low residency, but fee table labels an International full time amount and connector includes an unqualified date. Resolve this mode/fee inconsistency; do not halve a full-time amount or claim full-time duration. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_80 — Professional Doctorate in Education (EdD)**: EdD admissions are cohort-based, with a new cohort every two years. Confirm exact award, study mode, cohort start, duration and international fee basis; generic annual PhD/MPhil table is insufficient. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_81 — BA (Hons) Education (Special Educational Needs)**: Psychology, Education and Special Educational Needs is a joint BSc route, not proof of the stored BA Education (Special Educational Needs). Confirm exact qualification/pathway. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_82 — BSc (Hons) Educational Psychology**: BSc Psychology and a combined Psychology/Education/SEN degree do not establish the stored standalone BSc Educational Psychology award. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_83 — BA (Hons) Early Years Initial Teacher Training (EYITT)**: Early Years Initial Teacher Training/Teacher Status is a professional training route and cannot be assumed to be the stored BA Early Years (EYITT). Establish exact qualification, applicant eligibility, delivery, intake and fee. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_84 — BSc (Hons) Biology and Education**: Published award is BA/BSc (Hons) Biology and Education. The BSc branch for this exact record must be identified through pathway/code confirmation before fee and intake are assigned. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_86 — BA (Hons) Dance**: Official undergraduate notice says BA Dance is closed to new September 2027 applications. A surviving course page and application connector do not override this closure; no all-years retirement inferred. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_87 — BA (Hons) Philosophy and Ethics**: Page explicitly calls Philosophy and Ethics a BA/BSc Combined Award. It does not establish a standalone BA pathway without its second subject, code and exact fee/intake. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_90 — BA (Hons) Business and Management (International Business)**: Published BA International Business does not prove equivalence to stored BA Business Management (International Business). Confirm pathway/rename before applying the course fee. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_91 — BSc (Hons) Creative Computing (Gaming)**: Published BSc Creative Computing is generic; gaming content does not establish a separately awarded Gaming pathway with its own intake/duration. C_UK009_67 already holds verified generic BSc Creative Computing. Confirm a distinct Gaming award/pathway or duplicate identity before any fee transfer. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_94 — BA (Hons) Education Secondary and English Literature**: BA Education and English Literature is published, but its generic combined award does not establish the Secondary designation or any teacher-training/QTS route in the stored record. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_95 — MBA Leadership (Jan Start)**: MBA Leadership at Newton Park currently exposes September 2027, not the stored January start. London MBA February 2027 is a different campus/course and cannot verify January Leadership. Existing C_UK009_16 already holds the verified MBA Leadership route; replacing the January label with its September intake could create a duplicate. Confirm intended distinct intake before changing or retiring this record. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_96 — MBA Cybersecurity**: Published Cyber Security is MSc and Cybersecurity and Emerging Technologies is LLM; neither is evidence of an MBA Cybersecurity award. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_97 — Postgraduate Certificate in Education (SENCO)**: Published award is PGCert Professional Education (SENCO), 16 months part time, distance learning. It is not a PGCE teacher-training award; confirm intended qualification and international part-time fee scope. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_98 — PhD Creative Writing**: PhD Creative Writing exists with 24–60 month limits, but standard, low-residency and distance routes have distinct fees/starts. Generic PHD March option does not establish this exact research route, supervision, duration and international fee band. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.
- **C_UK009_99 — PhD Creative Computing**: Creative Computing low-residency research fees appear centrally, but exact PhD award/mode, supervision, dated admission option and duration are not established for this record. Do not substitute generic research fee. Next action: Retain exact reason for final audit; do not display unverified legacy fee, deduction or deposit.

Three September 2027 closures are intake-specific. No all-years retirement or duplicate merge is inferred. Missing route evidence is not proof that every fee is unpublished or that a scholarship is unavailable.

Full per-course details, saved scholarship rules/questions, source provenance and audit follow-ups are retained in the JSON audit and database snapshot.

Audit file: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\bath-spa-handoff-20261030T010758895531Z\bath-spa-final-audit.json`

Next UK university: UK010 BIMM University.
<!-- university-audit:UK009:final:end -->

<!-- university-audit:UK010:final:start -->
## UK — BIMM University (UK010): final saved-data audit

Generated: 2026-10-31T12:25:03.437619+00:00

Status: **reviewed with outstanding cases**. All 43 unresolved fee/intake reviews retain reasons and next actions.

| Measure | Audited count |
|---|---:|
| total course records | 102 |
| active courses | 100 |
| verified international fees | 55 |
| eligible for current comparison | 22 |
| verified intake unavailable or needs recheck | 33 |
| outstanding active fee reviews | 43 |
| international restricted courses | 2 |
| retired duplicate courses | 2 |

### Evidence and availability

This is a saved-data final audit. University websites were not re-fetched. All 55 fee guards passed; 358 plus 82 real-endpoint calls using synthetic scenarios were rerun. Test dates are fixed to 31 October 2026 for reproducibility; effective availability in this report uses the actual Lagos date. No real applicant award, offer-letter deposit or visa entitlement is independently verified.

The 55 verified scopes comprise 33 for 2026/27 and 22 for 2027/28. At the 31 October assessment, 22 qualified for current comparison and 33 historical scopes had current quotes suppressed. Later expiry or scope changes must reduce availability until rechecked, without erasing historical evidence.

The source observations include explicit reviewed-page fallbacks after HTTP failures. Their method, dates and hashes remain in tuition provenance. A passed fee guard is not a fresh source check.

### Funding and product requirements

- Scholarship eligibility questions and saved answers belong on the scholarship page. No eligibility questions are added to comparison.
- Net tuition subtracts only a confirmed, applicable tuition award matching course, intake, mode, currency and comparison period. Unknown applicability is not proof that no scholarship exists.
- Deposits are credited toward tuition, not added as a separate fee or subtracted as another scholarship. Unknown deposit requirements remain unknown.
- W410 retains provisional GBP23,950 annual tuition for year one only; no second-year fee or two-year total is inferred. Scholarship/deposit applicability remains awaiting confirmation.
- Berlin Documentary retains EUR20,500 for the whole one-year full-time September 2027 programme. Conditional EUR1,000 alumni rules are saved; no applicant award is assumed. Deposit applicability/amount/deadline remain unconfirmed.
- Course-country routing keeps Berlin in Germany and Dublin in Ireland, separate from the university’s UK address.
- Berlin CertHE’s visa condition is not a blanket prohibition on international applicants. No nationality-based visa inference is made.
- 53→46 and 52→50 retirements are retained. Online 62/99 remain active unresolved records; no additional retirement or transfer is inferred.
- Professional registration messages distinguish closed cycles, past intakes and unconfirmed availability.
- Scheduler implementation remains deferred until UK university reviews are complete. Reopen only from fresh official intake evidence and verify matching fees, duration and funding; never roll a year forward with assumed terms.

### Follow-ups

Recheck the linked CAO 2027 route on or after 5 November 2026 and separately establish the applicable international window. That opening date does not activate any fee. Original availability assessments require refresh after their recorded 13/14 November dates.

### Outstanding groups

| Reason group | Courses |
|---|---:|
| identity campus or delivery unconfirmed | 29 |
| january intake unconfirmed | 2 |
| fee year confirmation pending | 1 |
| past 2026 scope next intake unconfirmed | 4 |
| 2027 eligibility scope confirmation pending | 1 |
| cao opening future non eu window unconfirmed | 3 |
| dated current application window unconfirmed | 3 |

### All 43 outstanding cases

- **C_BIM010_01 — BA (Hons) Creative Music Production (Top-up)**: Partner progression and named Level 6 top-ups exist, but exact equivalence to these four stored titles and an open dated cohort are unestablished. Do not substitute a full three-year degree or create the missing INTL fee row. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_BIM010_02 — BA (Hons) Music Business (Top-up)**: Partner progression and named Level 6 top-ups exist, but exact equivalence to these four stored titles and an open dated cohort are unestablished. Do not substitute a full three-year degree or create the missing INTL fee row. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_100 — MA Popular Music Practice (Jan Start)**: September admissions material does not establish either stored January-start option. Keep the month-specific records unresolved rather than relabelling them. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_15 — BA (Hons) Animation**: Neither exact London Animation award has an established dated current intake. BA Animation redirects to a general catalogue; the attempted CertHE URL was inaccessible. Historical applicant packs are not current cohort proof. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_21 — MA Learning and Teaching in the Creative Industries**: The named Learning & Teaching course is at Brighton/Bristol. No unambiguous stored London offer is established. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_22 — BA (Hons) Musical Theatre**: The stored course/campus pairs do not match current delivery lists. Existing records already cover related routes; do not arbitrarily swap fields or introduce duplicates. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_23 — BA (Hons) Music (Top-Up)**: Partner progression and named Level 6 top-ups exist, but exact equivalence to these four stored titles and an open dated cohort are unestablished. Do not substitute a full three-year degree or create the missing INTL fee row. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_24 — BA (Hons) Music Production (Top-Up)**: Partner progression and named Level 6 top-ups exist, but exact equivalence to these four stored titles and an open dated cohort are unestablished. Do not substitute a full three-year degree or create the missing INTL fee row. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_25 — BA (Hons) Filmmaking (Top-Up)**: Dated 2027 top-up options exist at four other campuses. The stored London offer remains unmatched; selecting a replacement campus is a separate identity decision. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_26 — CertHE Music**: The published CertHE Music award has named pathways. The generic stored record does not establish which exact course/cohort should be selected; related Music Production is already represented elsewhere. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_28 — CertHE Animation**: Neither exact London Animation award has an established dated current intake. BA Animation redirects to a general catalogue; the attempted CertHE URL was inaccessible. Historical applicant packs are not current cohort proof. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_30 — BA (Hons) Musical Theatre and Dance**: The stored course/campus pairs do not match current delivery lists. Existing records already cover related routes; do not arbitrarily swap fields or introduce duplicates. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_41 — BA (Hons) Digital Film Practice (Visual Effects)**: The guide retains BDVF, but its VFX link redirects to integrated BDPP and the current UCAS route is integrated Digital Film Practice. Exact standalone VFX cohort remains unconfirmed. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_46 — MA Choreography**: Official catalogue identifies the September 2027 route, but the international fee table is undated and includes 2026 discount/payment terms. No exact primary-source 2027 fee binding was established in this review. Next action: Obtain school confirmation for the exact September 2027 fee year.
- **C_UK010_47 — BA (Hons) Music (Berlin)**: The four exact Berlin music scopes previously had historical 2026 evidence. Current admissions wording still dates 2026; no new dated open intake was established. Do not roll prices or funding into 2027. Next action: Recheck a newly dated Berlin admissions notice and matching course option; assess fees only after the intake gate passes.
- **C_UK010_48 — BA (Hons) Music Production (Berlin)**: The four exact Berlin music scopes previously had historical 2026 evidence. Current admissions wording still dates 2026; no new dated open intake was established. Do not roll prices or funding into 2027. Next action: Recheck a newly dated Berlin admissions notice and matching course option; assess fees only after the intake gate passes.
- **C_UK010_49 — BA (Hons) Music (Dublin)**: Generic BA Music is not proven identical to a specific TU961 pathway. Preserve the existing title and legacy currency pending exact identity evidence. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_51 — BA (Hons) Contemporary Dance (Brighton)**: Contemporary Dance and Theatre Production modules, diplomas and related courses do not establish the three exact stored BA awards at their campuses. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_59 — BA (Hons) Electronic Music Production (Brighton)**: Current Music Production courses and partner Level 5/6 Electronic Music Production progression do not establish a newly open standalone full-degree intake for these exact stored titles. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_60 — BA (Hons) Electronic Music Production (Bristol)**: Current Music Production courses and partner Level 5/6 Electronic Music Production progression do not establish a newly open standalone full-degree intake for these exact stored titles. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_61 — BA (Hons) Electronic Music Production (Manchester)**: Current Music Production courses and partner Level 5/6 Electronic Music Production progression do not establish a newly open standalone full-degree intake for these exact stored titles. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_62 — BMus (Hons) Popular Music Performance (Vocals) (Online)**: Campus degree listings and online short courses do not establish these exact distance-learning honours degrees. Records 62/99 remain active unresolved duplicate candidates; no retirement is authorised by this assessment. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_63 — BA (Hons) Music Business (Online)**: Campus degree listings and online short courses do not establish these exact distance-learning honours degrees. Records 62/99 remain active unresolved duplicate candidates; no retirement is authorised by this assessment. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_64 — BA (Hons) Songwriting (Online)**: Campus degree listings and online short courses do not establish these exact distance-learning honours degrees. Records 62/99 remain active unresolved duplicate candidates; no retirement is authorised by this assessment. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_65 — BA (Hons) Music Production (Online)**: Campus degree listings and online short courses do not establish these exact distance-learning honours degrees. Records 62/99 remain active unresolved duplicate candidates; no retirement is authorised by this assessment. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_74 — MA Music and Creative Industries Management (Manchester)**: The related generic business MA advertises 2027 applications, but the four stored management titles/specialisms are not established as the exact same award and school. Do not treat a field of interest as a confirmed named programme. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_75 — MA Music and Creative Industries Management (Brighton)**: The related generic business MA advertises 2027 applications, but the four stored management titles/specialisms are not established as the exact same award and school. Do not treat a field of interest as a confirmed named programme. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_82 — MA Business for the Creative Industries (Performing Arts)**: The related generic business MA advertises 2027 applications, but the four stored management titles/specialisms are not established as the exact same award and school. Do not treat a field of interest as a confirmed named programme. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_83 — MA Business for the Creative Industries (Video Games)**: The related generic business MA advertises 2027 applications, but the four stored management titles/specialisms are not established as the exact same award and school. Do not treat a field of interest as a confirmed named programme. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_84 — BA (Hons) Contemporary Dance (Birmingham)**: Contemporary Dance and Theatre Production modules, diplomas and related courses do not establish the three exact stored BA awards at their campuses. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_85 — BA (Hons) Theatre Production**: Contemporary Dance and Theatre Production modules, diplomas and related courses do not establish the three exact stored BA awards at their campuses. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_86 — CertHE Screen and Film (Berlin)**: The MetFilm page advertises a dated 2027 Berlin price, while the German course page retains a September 2026 launch note and a visa restriction. Confirm applicability of the eligibility rule to the exact 2027 offer before approving a generally available international quote. Next action: Obtain school confirmation of the exact September 2027 visa eligibility scope before activating an international quote.
- **C_UK010_89 — BMus (Hons) Popular Music Performance (Guitar) (Berlin)**: The four exact Berlin music scopes previously had historical 2026 evidence. Current admissions wording still dates 2026; no new dated open intake was established. Do not roll prices or funding into 2027. Next action: Recheck a newly dated Berlin admissions notice and matching course option; assess fees only after the intake gate passes.
- **C_UK010_90 — BA (Hons) Music Business Events and Media (Berlin)**: The four exact Berlin music scopes previously had historical 2026 evidence. Current admissions wording still dates 2026; no new dated open intake was established. Do not roll prices or funding into 2027. Next action: Recheck a newly dated Berlin admissions notice and matching course option; assess fees only after the intake gate passes.
- **C_UK010_91 — BA (Hons) Commercial Modern Music (Songwriting) (Dublin)**: The linked CAO 2027 route opens on 5 November 2026 at noon, after this assessment. This is Irish/EU-route evidence; a separate current non-EU application window remains unconfirmed. The applied four-year detail corrections remain valid. Next action: Recheck CAO/TU961 on or after 5 November and separately confirm the applicable international route. Opening date alone must not activate fees.
- **C_UK010_92 — BA (Hons) Commercial Modern Music (Performance) (Dublin)**: The linked CAO 2027 route opens on 5 November 2026 at noon, after this assessment. This is Irish/EU-route evidence; a separate current non-EU application window remains unconfirmed. The applied four-year detail corrections remain valid. Next action: Recheck CAO/TU961 on or after 5 November and separately confirm the applicable international route. Opening date alone must not activate fees.
- **C_UK010_93 — BA (Hons) Commercial Modern Music (Production) (Dublin)**: The linked CAO 2027 route opens on 5 November 2026 at noon, after this assessment. This is Irish/EU-route evidence; a separate current non-EU application window remains unconfirmed. The applied four-year detail corrections remain valid. Next action: Recheck CAO/TU961 on or after 5 November and separately confirm the applicable international route. Opening date alone must not activate fees.
- **C_UK010_94 — Foundation Diploma in Professional Musicianship (Dublin)**: Diploma pages establish part-time study and the MA offers both modes. Undated Apply links and annual November wording do not establish an already open dated 2027 intake for these records. Next action: Obtain a dated exact diploma/MA admissions window and select the correct mode/pathway before evaluating fee/funding terms.
- **C_UK010_95 — Foundation Diploma in Music and Audio Production (Dublin)**: Diploma pages establish part-time study and the MA offers both modes. Undated Apply links and annual November wording do not establish an already open dated 2027 intake for these records. Next action: Obtain a dated exact diploma/MA admissions window and select the correct mode/pathway before evaluating fee/funding terms.
- **C_UK010_96 — MA Popular Music Practice (Dublin)**: Diploma pages establish part-time study and the MA offers both modes. Undated Apply links and annual November wording do not establish an already open dated 2027 intake for these records. Next action: Obtain a dated exact diploma/MA admissions window and select the correct mode/pathway before evaluating fee/funding terms.
- **C_UK010_97 — MA Creative Music Production (Berlin)**: Production is a specialism of MA Popular Music Practice. No official equivalence to the stored MA Creative Music Production award, or dated open offer for that exact award, was established. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_98 — BA (Hons) Musical Theatre (Brighton - Jan Start)**: September admissions material does not establish either stored January-start option. Keep the month-specific records unresolved rather than relabelling them. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.
- **C_UK010_99 — BMus (Hons) Popular Music Performance (Vocals) (Online)**: Campus degree listings and online short courses do not establish these exact distance-learning honours degrees. Records 62/99 remain active unresolved duplicate candidates; no retirement is authorised by this assessment. Next action: Obtain official confirmation of the exact award, campus, delivery mode and current open intake before fee/funding review.

Full scope, source URL, scholarship questions, audit receipts, restrictions and retirement provenance are preserved in the JSON audit and database snapshot.

Audit file: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\bimm-handoff-20261031T122503437619Z\bimm-final-audit.json`

Next UK university from the current database: UK011 Birkbeck, University of London.
<!-- university-audit:UK010:final:end -->

<!-- university-audit:UK011:final:start -->
## UK — Birkbeck, University of London (UK011): final saved-data audit

Generated: 2026-11-02T16:03:44.187148+00:00

Status: **reviewed with outstanding cases**. All 32 active pending records retain reasons and required evidence.

| Measure | Audited count |
|---|---:|
| total course records | 108 |
| active courses | 106 |
| inactive courses | 2 |
| verified international fees | 74 |
| eligible for current comparison | 72 |
| verified needs individual confirmation or recheck | 2 |
| outstanding active fee reviews | 32 |
| retired duplicate courses | 2 |

### Evidence, availability and validation

74 scoped fee receipts are retained; this does not mean all 74 applicants/intakes are unconditionally open. Effective comparison counts use the current Lagos date, exact mode/delivery selection and no applicant confirmation session. January quotes require the confirmed deadline category. Online and part-time selection guards remain active.

The handoff re-ran 292 actual comparison-view calls using test scenarios, eight captured-evidence tests and the CSV preflight regression. Fee regression dates are per receipt; the effective comparison checks use the actual run date. No real applicant award or offer-letter deposit is independently verified.

This is a saved-data audit. Websites were not fetched by this command and no fee receipt was renewed. The remaining32 documentary assessment is dated 2 November 2026; 56 official HTTP captures and one labelled public-web summary are preserved, including the two recorded direct HTTP access failures. Missing pages and absent search matches are not permanent-closure findings.

### Outstanding groups

| Group | Courses |
|---|---:|
| identity qualification or partner scope unresolved | 21 |
| programme suspended | 1 |
| research route fee and scope pending | 6 |
| january exact route unconfirmed | 4 |

### All 32 outstanding cases

- **C_BBK011_RES_01 — MRes Social Research**: Current programme/specification is MSc Social Research (TMSSOCRS_C). An MRes is a different award; this cannot be presented as a documented rename. Confirm whether the stored record intended the taught MSc or a particular MRes pathway before changing level/award. Required evidence: Obtain an official original programme code or written confirmation of intended award; then separately approve qualification/mode/delivery correction.
- **C_BBK011_RES_04 — MPhil Psychology**: The current subject route advertises four years full-time. The 2026 research regulations recognise MPhil, normally initial MPhil registration, a two-year minimum and four-year maximum research registration. A minimum is not a published standalone two-year Psychology intake or fee scope. Obtain school confirmation of the intended MPhil route/duration. Required evidence: Obtain school confirmation of a separately admitting terminal MPhil route, exact intake, published duration and international fee.
- **C_BBK011_RES_05 — MPhil Computer Science**: The current research subject exists, but its advertised route is four years full-time. The generic two-year minimum in current regulations does not establish a separate two-year terminal MPhil intake. Do not confuse MPhil with MRes or retire it into a PhD. Required evidence: Obtain school confirmation of a separately admitting terminal MPhil route, exact intake, published duration and international fee.
- **C_BBK011_RES_06 — MRes Criminology**: The current MRes has programme code TMRSOCCM_C and a specific social-research/criminology curriculum. The stored shorter MRes Criminology label lacks an original official programme code/URL establishing this pathway. Confirm mapping before adopting its title, intake or fee. Required evidence: Obtain a documented continuity statement, archived programme code mapping or official confirmation linking this stored pathway to the current award.
- **C_BBK011_RES_07 — MRes Applied Linguistics and Communication**: The current MRes has programme code TMRSOCAL_C. Applied Linguistics and Communication is separately an MA. Confirm that the stored MRes intends the social-research pathway; do not take the MA fee or infer a historical rename. Required evidence: Obtain a documented continuity statement, archived programme code mapping or official confirmation linking this stored pathway to the current award.
- **C_BIR011_01 — BA (Hons) Business Management (Top-up)**: Current Business Management is BSc, three years full-time, October 2027 (N130), with other explicitly listed routes. No matching one-year September BA top-up was established. Preserve the missing tuition row; do not create a legacy quote. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_24 — MSc Applied Data Science**: The current exact subject is a one-year part-time online PG Cert, not an MSc. This is a material qualification, mode and delivery change; it must not be silently treated as a renamed MSc. Required evidence: Obtain an official original programme code or written confirmation of intended award; then separately approve qualification/mode/delivery correction.
- **C_UK011_47 — LLM International Economic Law**: Current LLM Law offerings do not establish an exact International Economic Law admissions route. Historical/indexed material cannot establish October 2027 availability. The old PDF URL could not be validated as a PDF in this capture; do not reuse an old fee or merge LLM pathways. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_52 — MSc Management with Sport Management**: Current MSc Sport Management has a programme specification/code TMSSPORM_C, but no official redirect or explicit continuity statement was established for the stored Management with Sport Management title. Distinguish Sport Management and Marketing and Business of Football pathways; confirm intended mapping. Required evidence: Obtain a documented continuity statement, archived programme code mapping or official confirmation linking this stored pathway to the current award.
- **C_UK011_53 — MSc International Accounting**: Current Accounting and Finance is a separate title with an existing verified course ID. International accounting topics/modules do not establish this specialised MSc. No merge or inherited fee is proposed. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_55 — MSc Computer Science (Online)**: Birkbeck explicitly links to the University of London online programme. Official duration is 2–5 years, not a fixed campus two-year route. April 2027 applications opened 21 October 2026 and close 17 March 2027; registration deadline 22 March. October 2027 applications open 28 April 2027, close 8 September, registration deadline 27 September. The stored October 2026 is past; next autumn is not open on 1 November. Do not roll to April or import a campus fee; awarding/admin, residence-based fee band and duration scope need separate handling. Required evidence: Keep held. Separately establish University of London online awarding/admin identity, 2–5 year duration, residence fee band and intended intake. April is a separate candidate; do not roll the stored autumn record forward automatically.
- **C_UK011_56 — MSc Finance and Financial Architecture**: The official current finance catalogue/specification list did not establish this combined programme. MSc Finance and MSc Finance and Economics are distinct existing/current offerings; a finance-topic match is insufficient. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_61 — MA World Cinema**: An official Birkbeck CILAVS archive records the MA World Cinema launch in 2011. This was a real historical programme, not merely a module label. No exact current October 2027 admissions route or documented rename to Film and Screen Media was established. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_65 — MSc Project Management**: Current programme catalogues/searches show project-management teaching/module references but no exact standalone MSc admissions route. Staff qualifications at other universities are not a Birkbeck course source. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_67 — MSc Social and Political Theory**: The official 2026/27 programme specification index explicitly marks Social and Political Theory as suspended. No new exact intake established. Required evidence: Require official reopening and exact next-intake admissions/fee evidence before further import.
- **C_UK011_69 — MA Gender and Sexuality**: Current description and 2026/27 specification discuss MA/MSc, but the fresh October 2027 fee headings and application links say MSc only. The stored MA cannot inherit that MSc fee; obtain an MA-specific route/fee confirmation or explicit award-reclassification evidence. Required evidence: Obtain MA-specific current application and international fee evidence, or explicit approval/evidence for award reclassification to MSc.
- **C_UK011_70 — LLM International Economic Law, Justice and Development**: Historical indexed programme material is not a current admissions window. Current LLM Law/pathways do not establish this exact award and October 2027 route. Preserve separately from the shorter International Economic Law record until identity/reference evidence is conclusive. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_72 — BSc (Hons) Business Management and Marketing**: Business, management and marketing is a subject catalogue heading. Current courses list Business Management and Marketing separately, with specified Business Management pathways. That heading does not establish the stored combined degree; historical Business and Marketing is not automatic 2027 scope. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_74 — BA (Hons) Philosophy, Religion and Ethics**: Current BA Philosophy already has a verified record. Religion/ethics content and a related subject title do not establish this combined programme or authorise a merge. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_75 — BA (Hons) Education and Social Policy**: No exact current undergraduate award was established. Postgraduate Education and Social Justice/other education programmes are different qualifications and cannot supply its intake or fees. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_76 — PhD History**: Exact subject MPhil/PhD advertises October 2027, four years full-time on campus (stored duration: three years). International 2027/28 fee is to be confirmed. Suitable supervisor required; do not reuse 2026/27 fees. Required evidence: Require published October 2027 international annual tuition, supervisor/route confirmation and guarded approval of intake/four-year duration corrections.
- **C_UK011_77 — PhD Computing**: The current research subject is Computer Science and Information Systems MPhil/PhD, advertised October 2027 with four years full-time. The stored Computing label and three-year duration need explicit correction; 2027/28 international fee is to be confirmed. Do not carry January/April 2027 fees into October. Required evidence: First establish Computing-to-Computer Science and Information Systems identity; then confirm supervisor, exact intake, four-year duration and published 2027/28 international fee.
- **C_UK011_78 — PhD Psychology**: Exact subject MPhil/PhD advertises October 2027, four years full-time on campus (stored duration: three years). International 2027/28 fee is to be confirmed. Suitable supervisor required; do not reuse 2026/27 fees. Required evidence: Require published October 2027 international annual tuition, supervisor/route confirmation and guarded approval of intake/four-year duration corrections.
- **C_UK011_79 — PhD Management**: Exact subject MPhil/PhD advertises October 2027, four years full-time on campus (stored duration: three years). International 2027/28 fee is to be confirmed. Suitable supervisor required; do not reuse 2026/27 fees. Required evidence: Require published October 2027 international annual tuition, supervisor/route confirmation and guarded approval of intake/four-year duration corrections.
- **C_UK011_80 — PhD Law**: Exact subject MPhil/PhD advertises October 2027, four years full-time on campus (stored duration: three years). International 2027/28 fee is to be confirmed. Suitable supervisor required; do not reuse 2026/27 fees. Required evidence: Require published October 2027 international annual tuition, supervisor/route confirmation and guarded approval of intake/four-year duration corrections.
- **C_UK011_81 — PhD Politics**: Exact subject MPhil/PhD advertises October 2027, four years full-time on campus (stored duration: three years). International 2027/28 fee is to be confirmed. Suitable supervisor required; do not reuse 2026/27 fees. Required evidence: Require published October 2027 international annual tuition, supervisor/route confirmation and guarded approval of intake/four-year duration corrections.
- **C_UK011_82 — MA Social and Cultural Theory**: Social and cultural theory appears in Psychosocial Studies teaching, but a topic description does not establish a separate MA Social and Cultural Theory or a documented rename. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.
- **C_UK011_90 — MSc Management (Jan Start)**: Current Management advertises October 2027. A matching January intake/application link was not established. Required evidence: Require an exact January 2027 application route for this award and applicant deadline category; October fees or a general January campaign cannot establish it.
- **C_UK011_92 — MSc Management with Marketing (Jan Start)**: Current Management with Marketing advertises October 2027; no exact January application route established. Required evidence: Require an exact January 2027 application route for this award and applicant deadline category; October fees or a general January campaign cannot establish it.
- **C_UK011_93 — MSc Computer Science (Jan Start)**: Current Computer Science advertises October 2027; no exact January application route established. Required evidence: Require an exact January 2027 application route for this award and applicant deadline category; October fees or a general January campaign cannot establish it.
- **C_UK011_94 — MSc Applied Data Science (Jan Start)**: Current Applied Data Science is PG Cert part-time online in October 2027, not an MSc January intake. Required evidence: Require an exact January 2027 application route for this award and applicant deadline category; October fees or a general January campaign cannot establish it.
- **C_UK011_95 — BA (Hons) English and Liberal Arts**: The official subject catalogue lists English and Liberal Arts as separate degrees. A shared BA English and Liberal Arts Dissertation module appears in both programmes and does not prove a combined degree identity. Required evidence: Obtain an exact current official admissions route and intake or written institutional clarification; absence from reviewed pages does not authorise deletion or retirement.

### Retirement and data retention

- C_UK011_73 remains inactive; canonical C_UK011_08 remains active. Course IDs, tuition/source/audit rows and reference history are retained.
- C_UK011_86 remains inactive; canonical C_UK011_04 remains active. Course IDs, tuition/source/audit rows and reference history are retained.

Original recovery receipt: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\birkbeck\duplicate-retirement-20261102T021752493882Z\retirement.json`. Restoration remains a separate guarded action. No additional retirement or merge is approved.

### Funding and product requirements

- Scholarship eligibility questions and saved answers belong on the Scholarship page; no questions are added to comparison.
- Net tuition subtracts only a confirmed, applicable tuition award matching course, intake, mode, currency and comparison period. Advertised awards and alumni rates are not automatic deductions.
- Entry-year annual tuition does not guarantee later-year fees or a whole-programme total. Foundation-year scope and exact award/mode remain explicit.
- The January Excellence page has conflicting cohort/enrolment terms; obtain clarification before treating it as an applicant award. UBEL pre-registration closed 30 October; the 9 November preliminary deadline does not reopen registration.
- General CAS deposit guidance is conditional. Deposits are credited toward tuition, not added as another fee or deducted as another scholarship. Unknown amount/deadline/exemptions remain unknown.
- The partner online Computer Science route has its own institution/administration, 2–5 year duration and residence-based programme/module fees. April cannot automatically replace autumn.
- Scheduler and Scholarship-page implementation remain deferred until UK reviews are complete. Reopen scopes only after fresh official evidence; do not roll intake years or inherit old funding terms.

### Follow-ups

Review January deadline categories before the 9 November main deadline; the category requiring pre-CAS checks closed 26 October. Recheck each saved receipt by its own expiry date; no blanket renewal occurs here. Partner October 2027 applications are published to open 28 April 2027 and still require a fresh scope/fee check.

All course scopes, source receipts, funding ledgers, saved questions, expiry dates and audit limitations are retained in the JSON audit and database snapshot.

Audit file: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\birkbeck-handoff-20261102T155958839025Z\birkbeck-final-audit.json`

Next UK university from the current database: UK012 Birmingham City University.
<!-- university-audit:UK011:final:end -->

<!-- university-audit:UK012:final:start -->
## UK — Birmingham City University (UK012): final saved-data audit

Generated: 2026-11-04T23:28:56.329836+00:00

Status: **reviewed with outstanding cases**. All 176 active pending reviews retain their reasons and required evidence.

| Measure | Audited count |
|---|---:|
| total course records | 184 |
| active courses | 181 |
| inactive courses | 3 |
| retired duplicate courses | 3 |
| verified international fees | 5 |
| outstanding active fee reviews | 176 |
| all fee unverified records | 179 |
| eligible for current comparison without applicant confirmation | 0 |
| verified needs applicant confirmation or recheck | 5 |
| active records with candidate international unavailability | 35 |
| active records with candidate banner panel conflict | 1 |
| restriction classifications applied by handoff | 0 |
| confirmed applicant awards inferred | 0 |
| numeric deposit quotes inferred | 0 |

### Retained fees and current availability

Five January 2027 receipts are retained: four standard one-year MSc scopes at GBP18,970 and a 15-month MBA at GBP20,370, annual 2026/27 entry-year tuition. These are not guaranteed whole-programme totals. All require exact applicant-category and evidence checks. The public comparison count above uses the actual Lagos date without applicant confirmations; it is not an assertion that five applicant routes are unconditionally open.

The audit re-ran 404 real comparison API scenarios, 50 evidence/source tests and current-date public checks. Receipt-date regressions do not renew sources. No live source refresh or database writes occurred.

### Outstanding groups

| Group | Active records |
|---|---:|
| direct application option advertised international dates unpublished | 67 |
| past nursing topup blended duration scope unconfirmed | 1 |
| current candidate explicitly unavailable international | 27 |
| canonical mres international route and fee hold | 3 |
| partner listing not campus admissions evidence | 1 |
| professional practice year not exactly advertised | 6 |
| correction candidate still held | 15 |
| cross level or distinct award mapping unconfirmed | 10 |
| no exact current admissions route established | 22 |
| january luxury route unconfirmed | 2 |
| register interest only not application open evidence | 2 |
| nearby renamed subject international unavailable | 1 |
| ucas 2027 link advertised individual international window unconfirmed | 2 |
| conservatoire award duration pathway and late scope pending | 5 |
| research intake duration supervision and fee scope pending | 3 |
| partner alias route international unavailable | 1 |
| foundation progression mapping unconfirmed | 1 |
| partner popular music international unavailable | 1 |
| topup title mapping unconfirmed | 1 |
| topup entry stage duration scope unconfirmed | 1 |
| china UK delivery and duration scope unconfirmed | 1 |
| module interest not separate award evidence | 1 |
| international banner and panel conflict | 1 |
| department mention not exact admissions route | 1 |

### All 176 outstanding cases

- **C_BCU012_01 — BA (Hons) International Business (Top-up)**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Exact top-up option/duration only; no fee or eligibility transfer from full degree or a two-year option. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_BCU012_09 — BSc (Hons) Professional Nursing Practice (Top-up)**: The Professional Practice Nursing page shows September2026,18-month blended delivery and no exact current dated international application option; the stored one-year campus top-up cannot inherit it. Required evidence: The Professional Practice Nursing page shows September2026,18-month blended delivery and no exact current dated international application option; the stored one-year campus top-up cannot inherit it. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_BCU012_RES_01 — Masters by Research (MRes) in Health and Life Sciences (Sport and Exercise)**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_BCU012_RES_02 — Masters by Research (MRes) Creative Arts**: Canonical MRes identity retained following the owned retirement. The captured exact subject pages explicitly state international unavailability; the original stored intake is past and no current international fee/route is approved. Required evidence: Obtain official exact-intake international admissions, supervision/duration and fee clarification; retain the canonical row quote-free. Confirm a broad internal subject classification separately where its link was cleared.
- **C_BCU012_RES_03 — Masters by Research (MRes) Built Environment**: Canonical MRes identity retained following the owned retirement. The captured exact subject pages explicitly state international unavailability; the original stored intake is past and no current international fee/route is approved. Required evidence: Obtain official exact-intake international admissions, supervision/duration and fee clarification; retain the canonical row quote-free. Confirm a broad internal subject classification separately where its link was cleared.
- **C_BCU012_RES_04 — Masters by Research (MRes) Business and Management**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_BCU012_RES_05 — Masters by Research (MRes) in Health and Life Sciences (Health)**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_BCU012_RES_06 — Masters by Research (MRes) Sustainable Engineering**: Canonical MRes identity retained following the owned retirement. The captured exact subject pages explicitly state international unavailability; the original stored intake is past and no current international fee/route is approved. Required evidence: Obtain official exact-intake international admissions, supervision/duration and fee clarification; retain the canonical row quote-free. Confirm a broad internal subject classification separately where its link was cleared.
- **C_BCU012_RES_07 — Masters by Research (MRes) Computing**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_01 — BSc (Hons) Accounting and Finance**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_02 — BSc (Hons) Accounting and Finance with Foundation Year**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Foundation entry-year fee only; later degree-year fees and funding must be separately established. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_03 — BSc (Hons) Finance and Investment**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_04 — BSc (Hons) Computer Science**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_05 — BSc (Hons) Computer Science with Artificial Intelligence**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_06 — BSc (Hons) Cyber Security**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_07 — BA (Hons) Game Art**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_08 — BA (Hons) Game Design**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_09 — BSc (Hons) Game Programming**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_10 — BSc (Hons) Architectural Technology**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_100 — MSc Building Surveying with Facilities Management**: The exact Building Surveying with Facilities Management title appears in the official partner register. That does not establish a current BCU-campus intake, delivery country or international application route. Required evidence: The exact Building Surveying with Facilities Management title appears in the official partner register. That does not establish a current BCU-campus intake, delivery country or international application route. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_101 — BA (Hons) Business Management with Professional Practice Year**: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Required evidence: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_102 — BA (Hons) Marketing with Professional Practice Year**: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Required evidence: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_103 — BSc (Hons) Computer Science with Professional Practice Year**: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Required evidence: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_104 — BSc (Hons) Cyber Security with Professional Practice Year**: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Required evidence: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_105 — BEng (Hons) Mechanical Engineering with Professional Practice Year**: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Required evidence: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_106 — BSc (Hons) Architectural Technology with Professional Practice Year**: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Required evidence: The current international option is the standard three-year degree; the stored record includes a four-year professional-practice route. General placement text is not an exact application option. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_107 — BA (Hons) Event, Venue and Experience Management**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_108 — BA (Hons) Sport Management**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_109 — BSc (Hons) Music Technology**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_11 — BEng (Hons) Civil Engineering**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_110 — BA (Hons) Public Relations and Media**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_111 — BA (Hons) Early Childhood Studies**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_112 — BSc (Hons) Public Health**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_113 — BSc (Hons) Psychology with Criminology**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_114 — BSc (Hons) Psychology with Sociology**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_115 — BA (Hons) Applied Theatre**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Confirm exact teaching site/delivery against the advertised multi-site scope; no location is silently rewritten. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_117 — MSc Luxury Brand Management (Jan Start)**: The current Luxury Brand Management award isMA with September2027 options. The old2026/27 URL redirects there; no exact January2027 route is established. Do not change January to September automatically. Required evidence: The current Luxury Brand Management award isMA with September2027 options. The old2026/27 URL redirects there; no exact January2027 route is established. Do not change January to September automatically. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_12 — BSc (Hons) Construction Management**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_120 — MSc Data Science (Jan Start)**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_121 — MSc Automotive Engineering**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_122 — MSc Mechanical Engineering**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_125 — MA Sociology**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_126 — BSc (Hons) Business and Entrepreneurship**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_127 — BA (Hons) Marketing with Advertising and Public Relations**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_128 — BA (Hons) International Finance (Top-Up)**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Register-interest is not evidence that applications are open. Exact top-up option/duration only; no fee or eligibility transfer from full degree or a two-year option. Register-interest link does not establish an open application window; exact dated admissions route required. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_129 — BA (Hons) International Marketing (Top-Up)**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Exact top-up option/duration only; no fee or eligibility transfer from full degree or a two-year option. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_13 — BA (Hons) Business and Management**: Confirm the stored-record-to-current-course mapping before a database correction. BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_130 — BA (Hons) Business Administration (Top-Up)**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Exact top-up option/duration only; no fee or eligibility transfer from full degree or a two-year option. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_131 — BSc (Hons) Learning Disability Nursing**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_132 — BSc (Hons) Mental Health Nursing**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. The exact international fee remains TBC; no other course/option fee may substitute. International September2027 panel explicitly says TBC. No home/adult-nursing/prior-year fee substitution. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_133 — BSc (Hons) Children and Young People's Nursing**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_134 — BSc (Hons) Midwifery**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_135 — BSc (Hons) Diagnostic Radiography**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_136 — BSc (Hons) Radiotherapy and Oncology**: Therapeutic Radiography is a nearby current subject route, but the stored Radiotherapy and Oncology identity is not independently equated; the candidate panel explicitly states international unavailability. Required evidence: Therapeutic Radiography is a nearby current subject route, but the stored Radiotherapy and Oncology identity is not independently equated; the candidate panel explicitly states international unavailability. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_137 — BSc (Hons) Occupational Therapy**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_138 — BSc (Hons) Speech and Language Therapy**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_139 — BA (Hons) Black Studies**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_14 — BSc (Hons) Business Information Technology**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_140 — BA (Hons) Criminology, Policing and Investigation**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_141 — BSc (Hons) Computer Forensics**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_142 — BSc (Hons) Digital Media Computing**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_143 — BEng (Hons) Electromechanical Engineering**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_144 — BSc (Hons) Gemmology and Jewellery Studies**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_145 — BA (Hons) Horology**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_146 — BA (Hons) Costume Design and Practice**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_147 — BA (Hons) Stage Management**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. A UCAS link/equal-consideration date does not establish the individual international window. Stage Management uses mainstream UCAS, not the Acting Conservatoires system. Exact listing gives13January2027 equal consideration; interview/applicant international scope remains to be confirmed. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_148 — BA (Hons) Film and Screenwriting**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_149 — BA (Hons) Film Technology and Visual Effects**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_15 — BA (Hons) Acting**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. A UCAS link/equal-consideration date does not establish the individual international window. BA Acting uses UCAS Conservatoires, as confirmed by its exact UCAS listing. 13January2027 equal-consideration date; international on-time window may differ and audition/fee requirements require confirmation. No automatic extension. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_150 — BA (Hons) Filmmaking**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_153 — PgCert Performance**: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Required evidence: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_154 — PgDip Performance**: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Required evidence: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_155 — MSc Accounting and Finance (Masters Stage)**: No exact May2027 international application/deposit/CAS deadline was established; do not borrowJanuary orSeptember dates. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_156 — PgCert Health Education**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_157 — PhD Health**: Current PhD/research options differ from stored October2026 scope and may span3-4years or use part-time/distance delivery. A generic PGR fee band or visible form does not confirm supervisor capacity, exact intake or applicant eligibility. Required evidence: Current PhD/research options differ from stored October2026 scope and may span3-4years or use part-time/distance delivery. A generic PGR fee band or visible form does not confirm supervisor capacity, exact intake or applicant eligibility. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_158 — BA (Hons) Conductive Education**: The Conductive Education URL redirects to Professional Practice with People with Physical Disabilities, delivered at the National Institute of Conductive Education; its international panel states unavailable. Partner/delivery mapping requires review. Required evidence: The Conductive Education URL redirects to Professional Practice with People with Physical Disabilities, delivered at the National Institute of Conductive Education; its international panel states unavailable. Partner/delivery mapping requires review. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_159 — MSc Building Information Modelling and Digital Construction**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_16 — BMus (Hons) Music**: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Required evidence: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_160 — MSc Real Estate Management**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_161 — MSc Nursing - Adult (Pre-registration)**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_162 — MSc Nursing - Mental Health (Pre-registration)**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_163 — Secondary Geography with QTS - PGCE (Jan Start)**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_164 — Secondary History with QTS - PGCE (Jan Start)**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_165 — MSc Social Work**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_166 — BA (Hons) Fashion Business and Promotion with Foundation Year**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Foundation entry-year fee only; later degree-year fees and funding must be separately established. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_167 — BA (Hons) Art and Design with Creative Technologies**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_168 — BA (Hons) English and Journalism**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_169 — BA (Hons) Art and Design with Creative Technologies with Foundation Year**: The old Art and Design foundation URL redirects to a four-year Art and Design Foundation Year option. Confirm the exact progression to Creative Technologies; do not treat every progression degree as the stored integrated course. Its missing tuition row remains missing. Required evidence: The old Art and Design foundation URL redirects to a four-year Art and Design Foundation Year option. Confirm the exact progression to Creative Technologies; do not treat every progression degree as the stored integrated course. Its missing tuition row remains missing. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_17 — BA (Hons) Popular Music**: Popular Music is delivered at South and City College Birmingham; its international panel states unavailable. This is not automatically a Conservatoire music route. Required evidence: Popular Music is delivered at South and City College Birmingham; its international panel states unavailable. This is not automatically a Conservatoire music route. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_170 — BSc (Hons) Software Engineering with Foundation Year**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Foundation entry-year fee only; later degree-year fees and funding must be separately established. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_171 — BA (Hons) Marketing (Top-Up)**: International Marketing (Top-up) is advertised, but a generic Marketing Top-up name does not establish an exact alias or duplicate of the already-recorded international route. Required evidence: International Marketing (Top-up) is advertised, but a generic Marketing Top-up name does not establish an exact alias or duplicate of the already-recorded international route. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_172 — BA (Hons) Global Management (Top-Up)**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_173 — LLB (Hons) Law (Top-Up)**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_174 — MA Luxury Management (Jan Start)**: The current Luxury Brand Management award isMA with September2027 options. The old2026/27 URL redirects there; no exact January2027 route is established. Do not change January to September automatically. Required evidence: The current Luxury Brand Management award isMA with September2027 options. The old2026/27 URL redirects there; no exact January2027 route is established. Do not change January to September automatically. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_175 — MLA Landscape Architecture (Conversion) (Jan Start)**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_18 — BSc (Hons) Biomedical Science**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_19 — BSc (Hons) Social Work**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_20 — BA (Hons) Education Studies**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_21 — BSc (Hons) Psychology**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_22 — BA (Hons) Criminology**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_23 — BA (Hons) Sociology**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_24 — LLB (Hons) Law**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_25 — BA (Hons) Marketing**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_26 — BEng (Hons) Automotive Engineering**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_27 — BEng (Hons) Biomedical Engineering**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_28 — BEng (Hons) Electronic Engineering**: Confirm the stored-record-to-current-course mapping before a database correction. BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_29 — BSc (Hons) Quantity Surveying**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_30 — BSc (Hons) Real Estate**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_31 — BSc (Hons) Building Surveying**: The current Building Surveying route is a one-year top-up, not the stored three-year full degree. Entry stage, award mapping and duration need confirmation. Required evidence: The current Building Surveying route is a one-year top-up, not the stored three-year full degree. Entry stage, award mapping and duration need confirmation. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_32 — BA (Hons) Fashion Design**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_33 — BA (Hons) Fashion Branding and Communication**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_34 — BA (Hons) Fashion Business and Promotion**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_35 — LLB (Hons) Law with American Legal Studies**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_36 — LLB (Hons) Law with Criminology**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_37 — BA (Hons) Journalism**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_38 — BA (Hons) Media and Communication**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_39 — BA (Hons) Film Production Technology**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_40 — BA (Hons) Graphic Communication**: Confirm the stored-record-to-current-course mapping before a database correction. BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_41 — BA (Hons) Photography**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_42 — BA (Hons) Illustration**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_43 — BSc (Hons) Health Studies (Public Health)**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_44 — BA (Hons) Primary Education with QTS**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_45 — BSc (Hons) Adult Nursing**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_46 — BA (Hons) Architecture**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. The headline/application option saysBArch while some body copy still saysBA; obtain qualification/revalidation confirmation before changing the storedBA. New BArch is explicitly subject to approval; no professional recognition, award equivalence or final approval is inferred. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_47 — MArch Architecture**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_48 — MSc Construction Project Management**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_49 — MSc Advanced Computer Science**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_50 — MSc Data Science**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_51 — MA Future Media**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Exact international fee isTBC; no tuition import can be prepared from another option. Register-interest does not establish open applications. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_52 — MSc Gemmology**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_53 — MA Interior Architecture and Design**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_54 — MA Jewellery and Related Products**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_55 — MA Landscape Architecture**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_56 — MLA Landscape Architecture (Conversion)**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_57 — MA Luxury Brand Management**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_59 — MSc Management and Finance**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_60 — MSc Management and International Business**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_61 — MSc Management and Marketing**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_62 — MSc Management and Entrepreneurship**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_63 — MSc Quantity Surveying**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_64 — MSc Physiotherapy (Pre-registration)**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_65 — MA Education**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_66 — MA International Human Resource Management**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_67 — MSc Health Psychology**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_68 — PGCE Secondary Geography with QTS**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_69 — MFA Acting**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Register-interest is not evidence that applications are open. Register-interest link does not establish an open application window; exact dated admissions route required. US audition/loan pathways do not establish this September application window, funding entitlement or a tuition discount. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_70 — MA International Education**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Confirm exact teaching site/delivery against the advertised multi-site scope; no location is silently rewritten. A module mentions online teaching; that alone does not establish whole-programme online delivery or campus/visa scope. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_71 — MA International Relations and Security**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_72 — BSc (Hons) Computer Networks and Security**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_73 — BSc (Hons) Computing and Information Technology**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_74 — BSc (Hons) Digital Media Technology**: The current Digital Media Technology route explicitly combines China and UK delivery and shows four years; the stored three-year route must not inherit its location, intake or money. Required evidence: The current Digital Media Technology route explicitly combines China and UK delivery and shows four years; the stored three-year route must not inherit its location, intake or money. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_75 — BA (Hons) Media Production**: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Required evidence: The nearby current course has a different award and/or qualification level. It cannot substitute for the stored degree merely because the subject is similar. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_76 — MSc Big Data Analytics**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_77 — MSc Health Data Science and Clinical Informatics**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_78 — LLM International Law**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_79 — LLM International Business Law**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_80 — International MBA**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_81 — MA Education (Special Educational Needs)**: Special Educational Needs appears as a module/interest in MA Education. This does not establish the stored separately named MA award or an international route. Required evidence: Special Educational Needs appears as a module/interest in MA Education. This does not establish the stored separately named MA award or an international route. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_82 — BA (Hons) Working with Children, Young People and Families**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_83 — BA (Hons) Youth Work and Communities**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_84 — BSc (Hons) Paramedic Science (Accelerated)**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_85 — PhD Built Environment**: Current PhD/research options differ from stored October2026 scope and may span3-4years or use part-time/distance delivery. A generic PGR fee band or visible form does not confirm supervisor capacity, exact intake or applicant eligibility. Required evidence: Current PhD/research options differ from stored October2026 scope and may span3-4years or use part-time/distance delivery. A generic PGR fee band or visible form does not confirm supervisor capacity, exact intake or applicant eligibility. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_86 — PhD Computing**: Current PhD/research options differ from stored October2026 scope and may span3-4years or use part-time/distance delivery. A generic PGR fee band or visible form does not confirm supervisor capacity, exact intake or applicant eligibility. Required evidence: Current PhD/research options differ from stored October2026 scope and may span3-4years or use part-time/distance delivery. A generic PGR fee band or visible form does not confirm supervisor capacity, exact intake or applicant eligibility. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_87 — Professional Doctorate in Health Practice (DHealth)**: DHealth has an international-open banner but the international panel says unavailable. Confirm the exact part-time September route, duration, sponsorship and fee before any quote. Required evidence: DHealth has an international-open banner but the international panel says unavailable. Confirm the exact part-time September route, duration, sponsorship and fee before any quote. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_88 — Doctorate of Education (EdD)**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_89 — PGCE Secondary History with QTS**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_90 — PGCE Secondary English with QTS**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_91 — PGCE Secondary Physical Education with Biology with QTS**: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Required evidence: The relevant current course international panel explicitly states unavailable. This is scoped to the candidate course/entry evidence; it is not a new database classification or verified fee. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_92 — MA Musicology**: The Musicology department mentions MA Musicology, but this is not an exact dated programme application option or late-application approval. Required evidence: The Musicology department mentions MA Musicology, but this is not an exact dated programme application option or late-application approval. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_93 — MMus Performance**: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Required evidence: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_94 — MMus Composition**: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Required evidence: Current Conservatoire application options must be matched by award, specialism and duration. MMus is advertised as two years, PgDip as one; a generic MMus/PgCert/PgDip heading does not create a PgCert application. Confirm late acceptance after the music on-time deadline rather than relying on a visible link. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_95 — MA Visual Communication**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_96 — MA Fine Art**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.
- **C_UK012_97 — BSc (Hons) Computer Games Technology**: BCU says international September2027 dates will be published inFebruary2027; applicant-specific window is not confirmed. Required evidence: Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.
- **C_UK012_98 — BA (Hons) Business Management (Supply Chain Management)**: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Required evidence: No exact dated admissions route was established from the442-entry current catalogue and targeted official-source checks. Historical mentions/modules/nearby titles do not prove a current route; absence is not retirement evidence. Keep the record active and quote-free; no database correction or retirement is authorized by this review.
- **C_UK012_99 — BSc (Hons) Business Finance**: The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027. Required evidence: Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.

### Retired aliases and recovery

- C_UK012_58 remains inactive; canonical C_BCU012_RES_02 remains active. Original financial/source/history rows and IDs are retained. Canonical subject classification changes: {'subject_id': None}.
- C_UK012_151 remains inactive; canonical C_BCU012_RES_03 remains active. Original financial/source/history rows and IDs are retained. Canonical subject classification changes: {'subject_id': None}.
- C_UK012_152 remains inactive; canonical C_BCU012_RES_06 remains active. Original financial/source/history rows and IDs are retained. Canonical subject classification changes: {}.

Recovery receipt: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\bcu\duplicate-retirement-20261104T171133400061Z\retirement.json`. Restore remains a separate guarded action; import guards remain installed.

### Funding and follow-up

- Scholarship questions, answers and conditional policy messages remain saved for the Scholarship page; no comparison-page questions are added.
- Net tuition deducts only a confirmed applicable award for the exact scope; an advertised award is not an applicant deduction. Unknown deposit amount/deadline stays unknown, not zero. A deposit is a tuition credit, not an additional tuition charge.
- Seventy September fee observations and one fee TBC remain documentary findings; 67 direct options, two UCAS links and two interest-only options do not establish individual international application windows. Captured BCU guidance says September 2027 dates are to be published in February 2027; this audit did not recheck that page.
- Fifteen correction candidates remain held. The nine former uncertain mappings have six supported links and three still unconfirmed; qualification/revalidation and teaching-site/delivery conflicts remain explicit. The May masters-stage option does not inherit a January or September window or a full-MSc total.
- Candidate international-unavailability observations remain evidence attached to the mapped candidate pages. They are not new persisted restriction classifications or fee verification. Missing admissions pages are not permanent-closure findings.
- January application dates remain category-specific; review the saved deadlines and individual offer before quoting. No unknown applicant category gets a default deadline.
- Recheck source receipts and documentary reviews by their own expiry dates. Scheduler and later Scholarship-page implementation remain deferred until UK reviews are complete.

Full original assessments, later resolution holds, source metadata, funding ledgers/questions and database snapshot are retained in the JSON audit.

Audit: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\bcu-handoff-20261104T231128743485Z\bcu-final-audit.json`

Next UK university from the current database: UK013 Birmingham Newman University.
<!-- university-audit:UK012:final:end -->

<!-- university-audit:UK013:final:start -->
## UK — Birmingham Newman University (UK013) — final audit

**Reviewed with outstanding cases**

126 active records were audited. Six January 2027 international fee scopes are retained and 120 active records are held.

The six retained receipts cover the £13,500 one-year full-time 2026/27 PGT course fee. The £5,500 Excellence deduction requires confirmed applicability. Deposit amount and timing are offer-specific. Public comparison requires a current exact offer and applicant scope.

The audit distinguishes the 30 November 2026 January deposit and conditions cutoff from individual application windows. Source receipt dates and expiry are recorded in the audit.

| Outstanding group | Records |
|---|---:|
| title pathway or qualification mapping confirmation required | 21 |
| advertised future international option year fee window pending | 15 |
| current course international route or delivery unconfirmed | 30 |
| qualification or duration correction candidate | 5 |
| no exact current catalogue admissions route established | 20 |
| professional practice year or qualification unconfirmed | 5 |
| school direct provider and exact intake unconfirmed | 5 |
| distance blended pathway or duration conflict | 4 |
| part time duration and international scope review | 5 |
| research subject intake supervision and fee unconfirmed | 4 |
| january exact option unconfirmed | 6 |

### Outstanding records

- **C_NEW013_01 — BA (Hons) Early Childhood Education (Top-up)**. Compare the stored award, intake and references with C_UK013_97. Both point to the same candidate, but that alone cannot establish a duplicate. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_01 — BSc (Hons) Accounting and Finance**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_02 — BSc (Hons) Accounting and Finance (with Foundation Year)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_03 — BSc (Hons) Adult Nursing**. Confirm clinical placement eligibility and availability for the applicant in addition to the common September requirements. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_04 — BSc (Hons) Adult Nursing (with Foundation Year)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_05 — BA (Hons) Applied Humanities (Accelerated)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_06 — BSc (Hons) Applied Health and Social Care (Top-Up)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_07 — BA (Hons) Business Management**. Page and international portal agree on BSc. Candidate title correction once the stored BA is mapped to the current award. Hold September 2027 fees until year-specific international terms and the application window are verified.
- **C_UK013_08 — BA (Hons) Business Management (with Foundation Year)**. Page and direct portal agree on BSc. Direct starts are 11 January and 14 September 2027. Establish international admissions and fees for the foundation year and subsequent years before pricing.
- **C_UK013_09 — BSc (Hons) Computer Science**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_10 — BSc (Hons) Computer Science (with Foundation Year)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_100 — MA Theology and Culture**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_101 — BSc (Hons) Psychology with Counselling Studies (Top-Up)**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_102 — BA (Hons) English (Top-Up)**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_103 — BA (Hons) History (Top-Up)**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_104 — BA (Hons) Theology and Philosophy (Top-Up)**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_105 — BSc (Hons) Sport Coaching and Performance (Top-Up)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_106 — BA (Hons) Working with Children, Young People and Families (Top-Up)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_107 — BSc (Hons) Computer Science (with Professional Practice Year)**. Confirm the professional practice year and exact award for the international cohort. Verify any placement restriction for that route before quoting.
- **C_UK013_108 — BSc (Hons) Cyber Security (with Professional Practice Year)**. Confirm the professional practice year and exact award for the international cohort. Verify any placement restriction for that route before quoting.
- **C_UK013_109 — BSc (Hons) Psychology (with Professional Practice Year)**. Confirm the professional practice year and exact award for the international cohort. Verify any placement restriction for that route before quoting.
- **C_UK013_11 — BSc (Hons) Cyber Security**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_110 — BA (Hons) Business Management (with Professional Practice Year)**. The current Sandwich Year page lists only the September 2027 mode. The earlier option 23921 failed the expected response schema. Keep placement eligibility tied to the exact route. Confirm the professional practice year and exact award for the international cohort. Verify any placement restriction for that route before quoting.
- **C_UK013_111 — BA (Hons) Early Childhood Education and Care (with Professional Practice Year)**. Confirm the professional practice year and exact award for the international cohort. Verify any placement restriction for that route before quoting.
- **C_UK013_112 — MSc Mental Health Nursing (April Intake)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_113 — MSc Adult Nursing (April Intake)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_114 — PGCE Secondary Mathematics (School Direct)**. Confirm the school partner, exact award/QTS route, start date and international applicant requirements.
- **C_UK013_115 — PGCE Secondary Science (School Direct)**. Confirm the school partner, exact award/QTS route, start date and international applicant requirements.
- **C_UK013_116 — PGCE Secondary English (School Direct)**. Confirm the school partner, exact award/QTS route, start date and international applicant requirements.
- **C_UK013_117 — PGCE Secondary Modern Languages (School Direct)**. Confirm the school partner, exact award/QTS route, start date and international applicant requirements.
- **C_UK013_118 — PGCE Secondary Physical Education (School Direct)**. Confirm the school partner, exact award/QTS route, start date and international applicant requirements.
- **C_UK013_119 — MA Education (Special Educational Needs) (Distance Learning)**. Confirm the exact online, blended or campus pathway and duration, then verify that pathway’s international fee basis.
- **C_UK013_12 — BSc (Hons) Cyber Security (with Foundation Year)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_120 — MA Education (Leadership and Management) (Distance Learning)**. Confirm the exact online, blended or campus pathway and duration, then verify that pathway’s international fee basis.
- **C_UK013_121 — MSc Clinical Applications of Psychology (Distance Learning)**. The previously captured course URL returned 404 and mode 8318 failed the expected response schema. Confirm current online delivery, award, duration and international route. Confirm the exact online, blended or campus pathway and duration, then verify that pathway’s international fee basis.
- **C_UK013_122 — MA Chaplaincy (Blended Learning)**. Confirm the exact online, blended or campus pathway and duration, then verify that pathway’s international fee basis.
- **C_UK013_123 — PgCert Leading Safeguarding in Education**. The prior part-time URL returned 404. The alternate PG Cert page advertises one-year part-time Direct options in January and September 2027. Confirm the stored pathway, delivery and exact international entry and fee terms. Confirm duration, applicant eligibility and the exact part-time fee basis. The reviewed full-time Excellence scheme has a separate scope.
- **C_UK013_124 — BA (Hons) Theology and Philosophy (with Foundation Year)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_125 — BSc (Hons) Psychology and Childhood Studies (with Foundation Year)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_13 — BA (Hons) Early Childhood Education and Care**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_14 — BA (Hons) Early Childhood Education and Care (with Foundation Year)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_15 — BA (Hons) Education Studies**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_16 — BA (Hons) English**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_17 — BA (Hons) English and Creative Writing**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_18 — BA (Hons) History**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_19 — BA (Hons) History and English**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_20 — LLB (Hons) Law**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_21 — LLB (Hons) Law (with Foundation Year)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_22 — BSc (Hons) Psychology**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_23 — BSc (Hons) Psychology (with Foundation Year)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_24 — BSc (Hons) Psychology and Counselling**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_25 — BSc (Hons) Psychology with Criminology**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_26 — BA (Hons) Primary Education (3-11) with QTS**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_27 — BA (Hons) Primary Education (3-11) with QTS (with Foundation Year)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_28 — BA (Hons) Primary Education (5-11) with QTS**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_29 — BSc (Hons) Sport and Exercise Science**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_30 — BSc (Hons) Sport Coaching and Performance**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_31 — BA (Hons) Theology and Philosophy**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_32 — BA (Hons) Working with Children, Young People and Families**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_33 — BA (Hons) Youth and Community Work**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_35 — MA Applied Humanities**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_36 — MA Chaplaincy**. Confirm duration, applicant eligibility and the exact part-time fee basis. The reviewed full-time Excellence scheme has a separate scope.
- **C_UK013_37 — MSc Clinical Applications of Psychology**. The previously captured course URL returned 404 and mode 8318 failed the expected response schema. University catalogue and finance references still exist. Confirm a current route and whether the exact MSc is online. Confirm duration, applicant eligibility and the exact part-time fee basis. The reviewed full-time Excellence scheme has a separate scope.
- **C_UK013_39 — MA Criminology and Social Justice**. Obtain the September 2027 international postgraduate taught fee basis and award policy for this MA. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_42 — MA Education (Early Childhood)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_43 — MA Education (Inclusion and Special Educational Needs)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_44 — MA Education (Leadership and Management)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_45 — MSc Integrative Counselling**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_46 — MS Integrative Psychotherapy**. Catalogue, mode, portal and finance schedule support the four-year MSc. Confirm that the stored two-year MS maps to this part-time programme before changing either field. A direct option and a UK fee schedule leave international eligibility and price unresolved.
- **C_UK013_48 — MA Leadership in Sport and Physical Activity**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_50 — MPH Master of Public Health**. Course page says Master of Public Health (MPH) while the international portal names MSc Public Health. Resolve the award against the exact intake. GREAT wording names January 2027 and supplies no September eligibility or January course option. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_51 — BSc (Hons) Business and Marketing**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_52 — BSc (Hons) Business and HR Management**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_53 — BSc (Hons) Business and Entrepreneurship**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_54 — BSc (Hons) Mathematics**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_55 — BSc (Hons) Forensic Psychology**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_56 — BSc (Hons) Psychology and Childhood Studies**. Confirm the application window, capacity, applicant and delivery scope, 2027/28 international fee basis, any scholarship for that cohort and offer-specific deposit terms.
- **C_UK013_57 — BSc (Hons) Psychology and Counselling Studies (with Foundation Year)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_58 — BSc (Hons) Professional Policing**. Page and direct portal agree on BA. Confirm the stored BSc mapping and the international route, including placement eligibility.
- **C_UK013_59 — BSc (Hons) Paramedic Science**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_60 — BSc (Hons) Physiotherapy**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_61 — BSc (Hons) Occupational Therapy**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_62 — PGCE Secondary Mathematics**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_63 — PGCE Secondary Science (Biology)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_64 — PGCE Secondary Science (Chemistry)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_65 — PGCE Secondary Science (Physics)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_66 — PGCE Secondary Religious Education**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_67 — PGCE Secondary Physical Education**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_68 — PGCE Secondary English**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_69 — PGCE Secondary Modern Languages (French)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_70 — PGCE Secondary Drama**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_71 — PGCE Secondary Computer Science**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_72 — PgCert Higher Education Practice**. Confirm duration, applicant eligibility and the exact part-time fee basis. The reviewed full-time Excellence scheme has a separate scope.
- **C_UK013_73 — PgCert Attachment, Trauma and Mental Health**. Confirm duration, applicant eligibility and the exact part-time fee basis. The reviewed full-time Excellence scheme has a separate scope.
- **C_UK013_74 — BA (Hons) Education Studies (with Foundation Year)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_75 — BA (Hons) History (with Foundation Year)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.
- **C_UK013_76 — BSc (Hons) Forensic Psychology (with Foundation Year)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_77 — BA (Hons) Education Studies and English**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_78 — BA (Hons) Education Studies and History**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_79 — BA (Hons) Education Studies and Theology**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_80 — BA (Hons) Criminology and Social Policy**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_81 — BSc (Hons) Business Management and Marketing (with Foundation Year)**. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_82 — PhD History**. Newman says it currently cannot accept international postgraduate research students who wish to study in the UK. Retain the row for follow-up on exact subject supervision, eligibility and any other delivery route. The generic PhD calendar and historic Home/EU fees cannot establish an international fee scope.
- **C_UK013_83 — PhD Education**. Newman says it currently cannot accept international postgraduate research students who wish to study in the UK. Retain the row for follow-up on exact subject supervision, eligibility and any other delivery route. The generic PhD calendar and historic Home/EU fees cannot establish an international fee scope.
- **C_UK013_84 — PhD Psychology**. Newman says it currently cannot accept international postgraduate research students who wish to study in the UK. Retain the row for follow-up on exact subject supervision, eligibility and any other delivery route. The generic PhD calendar and historic Home/EU fees cannot establish an international fee scope.
- **C_UK013_85 — PhD Theology**. Newman says it currently cannot accept international postgraduate research students who wish to study in the UK. Retain the row for follow-up on exact subject supervision, eligibility and any other delivery route. The generic PhD calendar and historic Home/EU fees cannot establish an international fee scope.
- **C_UK013_86 — PGCE Secondary Religious Education (Jan Start)**. Captured PGCE Religious Education with QTS option is September 2027. Establish a separate January option and its international teacher-training route. Confirm the exact stored month and award for the international route.
- **C_UK013_87 — PGCE Secondary Mathematics (Jan Start)**. Captured PGCE Mathematics with QTS option is September 2027. Establish a separate January option and its international teacher-training route. Confirm the exact stored month and award for the international route.
- **C_UK013_88 — PGCE Secondary Science (Jan Start)**. Captured September options are Biology, Chemistry and Physics with QTS. Identify the exact specialism and verify January and international eligibility. Confirm the exact stored month and award for the international route.
- **C_UK013_89 — PGCE Secondary PE with QTS (Jan Start)**. Captured PGCE Physical Education with QTS option is September 2027. Establish a separate January option and its international teacher-training route. Confirm the exact stored month and award for the international route.
- **C_UK013_90 — MA Higher Education Practice (Distance Learning)**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_91 — MSc Integrative Counselling (April Start)**. This stored row is April. The captured Integrative Counselling MSc option starts September 2027. Confirm the April route and exact international scope. Confirm the exact stored month and award for the international route.
- **C_UK013_92 — BA (Hons) Primary Education (3-11) (with Foundation Year) (Jan Start)**. The newly listed QTS Foundation route shows September 2027. The January option is Studies in Primary Education with Foundation Year. Confirm the stored award, QTS status and exact January international option. Confirm the exact stored month and award for the international route.
- **C_UK013_93 — BA (Hons) Business Management (Top-Up) (Jan Start)**. The page heading and direct portal say BSc, while the page overview says BA. Confirm the formal award and whether the January-labelled row represents the same route before changing it. The captured option is September and direct only.
- **C_UK013_94 — BSc (Hons) Computer Science (Top-Up)**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_95 — BSc (Hons) Cyber Security (Top-Up)**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_96 — BA (Hons) Youth and Community Work (Jan Start)**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_97 — BA (Hons) Early Childhood Education and Care (Top-Up)**. Compare the stored award, intake and references with C_NEW013_01. Both point to the same candidate, but that alone cannot establish a duplicate. Match the exact stored subject, award and pathway to a programme code or university confirmation before proposing a correction.
- **C_UK013_98 — BA (Hons) Education Studies (Top-Up)**. Confirm an exact programme or an authoritative successor. Keep the stored row on hold while identity and route are unresolved.
- **C_UK013_99 — BSc (Hons) Sport and Exercise Science (Top-Up)**. Confirm the dated international route and exact delivery for this award. A general international entry section, Direct or UCAS link leaves applicant scope unresolved.

Next UK university in the database is UK014 Bournemouth University.

Full audit and evidence are in `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\newman-handoff-20261106T122924746235Z\newman-final-audit.json`.
<!-- university-audit:UK013:final:end -->

<!-- university-audit:UK014:final:start -->
## UK — Bournemouth University (UK014) — final audit

**Reviewed with outstanding cases**

107 active records, 39 retained international entry-year fees, 68 outstanding fee reviews.

The installed comparison check passed 293 calls. 39 fee quotes passed on the audit date. Receipt dates and expiry are retained. This audit does not refresh source evidence.

| Outstanding group | Records |
|---|---:|
| research supervision intake or fee band | 12 |
| award mapping unconfirmed | 18 |
| fee or intake missing | 4 |
| exact route unconfirmed | 20 |
| professional placement and applicant scope | 5 |
| standard application unconfirmed | 2 |
| shared entry pathway | 2 |
| placement route unconfirmed | 2 |
| january applicant window and offer pending | 3 |

### Outstanding records

- **C_BOU014_RES_01 — MRes Faculty of Health, Environment and Medical Sciences (Ecology)**. Faculty route advertises January 2027. The general January research application deadline was 31 October. Confirm a specific exception or separately advertised later intake, supervisor, exact project and fee band.
- **C_BOU014_RES_02 — MRes Faculty of Media, Science & Technology (Archaeology & Anthropology)**. Faculty route advertises January 2027. The general January research application deadline was 31 October. Confirm a specific exception or separately advertised later intake, supervisor, exact project and fee band.
- **C_BOU014_RES_03 — MRes Faculty of Media, Science & Technology (Psychology)**. Faculty route advertises January 2027. The general January research application deadline was 31 October. Confirm a specific exception or separately advertised later intake, supervisor, exact project and fee band.
- **C_BOU014_RES_04 — MPhil Media and Design**. Stored level is MRES while the named award is MPhil. The earlier faculty evidence advertised April 2027. Confirm exact award, route and duration, supervisor and fee band.
- **C_BOU014_RES_05 — MRes Faculty of Business and Law**. Faculty route advertises January 2027. The general January research application deadline was 31 October. Confirm a specific exception or separately advertised later intake, supervisor, exact project and fee band.
- **C_BOU014_RES_06 — MRes Faculty of Health, Environment and Medical Sciences (Health)**. Faculty route advertises January 2027. The general January research application deadline was 31 October. Confirm a specific exception or separately advertised later intake, supervisor, exact project and fee band.
- **C_UK014_01 — BA (Hons) Computer Animation Art and Design**. Current combined Computer Animation and Visual Effects degree is a candidate. Establish the relationship of the stored Art and Design award to the new route.
- **C_UK014_02 — BA (Hons) Computer Animation Technical Arts**. Current combined Computer Animation and Visual Effects degree is a candidate. Establish the relationship of the stored Technical Arts award to the new route.
- **C_UK014_03 — BA (Hons) Visual Effects**. Current combined Computer Animation and Visual Effects degree is a candidate. Verify the stored standalone Visual Effects award before selecting a successor.
- **C_UK014_05 — BA (Hons) Film Production**. Film and TV Production and Film Production and Cinematography are separate current candidates. Identify the exact Film Production successor and award.
- **C_UK014_08 — BSc (Hons) Data Science and Analytics**. The former Data Science and Analytics URL redirects to Data Science and Artificial Intelligence. Confirm the programme code and award continuity before proposing a title correction.
- **C_UK014_10 — BA (Hons) International Business Management**. September 2027 International Business & Management has a 2027 course option, but its overseas fee still says TBC.
- **C_UK014_100 — MSc Forensic Investigation (Jan Start)**. The attempted MSc Forensic Investigation URL returned 404. BSc Forensic Investigation and MSc Investigative Forensic Psychology have different award scopes.
- **C_UK014_11 — BA (Hons) Marketing**. The catalogue lists BSc Marketing. Resolve the BA-to-BSc award mapping and keep Business and Management (Marketing) separate.
- **C_UK014_17 — BA (Hons) International Tourism Management**. Both Tourism Management and International Tourism and Hospitality Management appear in the catalogue. Resolve the exact stored International Tourism award.
- **C_UK014_18 — BA (Hons) International Hospitality Management**. The current combined Tourism and Hospitality title differs from the stored standalone International Hospitality award. Confirm the successor and published fee.
- **C_UK014_20 — BEng (Hons) Design Engineering**. The reviewed candidates are BSc Design Engineering and part-time BEng Engineering pathways. Verify the exact full-time BEng award.
- **C_UK014_24 — BSc (Hons) Adult Nursing**. BU publishes £18,685 overseas entry-year tuition and a September 2027 Adult Nursing route. The degree includes mandatory professional placements. Confirm applicant admissions and placement clearance, then bind the fee to this route.
- **C_UK014_25 — BA (Hons) Social Work**. BU publishes £18,685 overseas entry-year tuition and a September 2027 Social Work route. The degree includes mandatory professional placements. Confirm applicant admissions and placement clearance, then bind the fee to this route.
- **C_UK014_30 — MSc Artificial Intelligence**. The catalogue offers distinct AI for Media, Human Centred AI and Data Science and AI routes. Confirm the exact stored MSc Artificial Intelligence award.
- **C_UK014_31 — MSc Cyber Security and Human Factors**. The old Cyber Security and Human Factors slug redirects to a subject listing. MSc Cyber Security is a candidate with a distinct current title. Verify the mapping before quoting.
- **C_UK014_34 — MSc Marketing Management**. The current key facts now mention September 2027 and the fee card shows £19,075. The September application option remains 24 months with placement. Obtain the one-year standard option and confirm Lansdowne with Talbot activity.
- **C_UK014_37 — MSc Events Management**. MSc Events Management URL redirects to the tourism and hospitality subject area. Establish a current MSc award and dated intake.
- **C_UK014_39 — MSc Clinical Psychology**. BU confirms the Clinical Psychology rename. The one-year September 2027 option is visible, but the fee card is explicitly for September 2026 and January 2027. Obtain the September 2027 fee.
- **C_UK014_40 — LLM International Commercial Law**. The direct LLM International Commercial Law page still lists the next start as TBC and has no fee card. LLM Law is a separate award.
- **C_UK014_41 — MSc Archaeological Practice**. BU’s historical specification identifies Archaeological Practice as the former name of MSc Archaeology. It does not establish current admissions. Confirm the live exact award and intake before any mapping to Bioarchaeology.
- **C_UK014_43 — MSc Forensic Toxicology**. The attempted Forensic Toxicology URL returned 404. An older specification marks MSc Forensic Toxicology by Research closed in that historical framework. Confirm whether the stored MSc has a current distinct admissions route.
- **C_UK014_44 — MSc Mechanical Engineering**. The current direct MSc Mechanical Engineering page has a TBC fee card and no dated application option in this capture. Earlier January options do not establish September 2027.
- **C_UK014_46 — BA (Hons) Advertising**. Marketing Communications with Advertising is a related current programme. Verify the stored Advertising award and its programme code.
- **C_UK014_47 — BA (Hons) Public Relations**. Marketing Communications with Public Relations is a related current programme. Verify the stored Public Relations award and its programme code.
- **C_UK014_51 — BA (Hons) Business and Management with Marketing**. The Marketing route shares the September general Business & Management UCAS application. Confirm how a later pathway selection should be represented before opening a second quote.
- **C_UK014_54 — BA (Hons) Business and Management with Human Resource Management**. The HRM route shares the September general Business & Management UCAS application. Confirm how a later pathway selection should be represented before opening a second quote.
- **C_UK014_55 — LLB (Hons) Law with Business**. The attempted Law with Business LLB URL returned 404. Confirm the exact combined award separately from general Law.
- **C_UK014_56 — LLB (Hons) Law with Politics**. The Law with Politics URL timed out in this pass and previously redirected to a subject page. Obtain the exact current joint award before using a Law fee.
- **C_UK014_57 — LLB (Hons) Law with Criminology**. The identified Criminology with Law is a BA. Confirm the distinct Law with Criminology LLB before any title or fee change.
- **C_UK014_62 — BSc (Hons) Nutrition**. The undergraduate Nutrition URL redirects to the nursing and midwifery listing. The MSc Nutrition and Behaviour route has a separate level and award.
- **C_UK014_63 — BSc (Hons) Physiotherapy**. BU publishes £20,685 overseas entry-year tuition and a September 2027 Physiotherapy route. The degree includes mandatory professional placements. Confirm applicant admissions and placement clearance, then bind the fee to this route.
- **C_UK014_64 — BSc (Hons) Occupational Therapy**. BU publishes £19,685 overseas entry-year tuition and a September 2027 Occupational Therapy route. The degree includes mandatory professional placements. Confirm applicant admissions and placement clearance, then bind the fee to this route.
- **C_UK014_65 — BSc (Hons) Paramedic Science**. BU publishes £18,685 overseas entry-year tuition and a September 2027 Paramedic Science route. The degree includes mandatory professional placements. Confirm applicant admissions and placement clearance, then bind the fee to this route.
- **C_UK014_66 — MA Advertising**. The MA Advertising URL redirects to the postgraduate communications subject area. Obtain a current course and intake for the exact award.
- **C_UK014_67 — MA Public Relations**. The MA Public Relations URL was access-blocked. The undergraduate Marketing Communications pathway is a different level. Confirm a current exact MA.
- **C_UK014_68 — MA International Political Communication**. The exact MA URL timed out in this pass and previously led to a subject listing. Obtain a current award and dated admissions route.
- **C_UK014_69 — MSc Forensic Archaeology and Anthropology**. Confirm the exact Forensic Archaeology and Anthropology award. Bioarchaeology is a separate candidate with its own route and fees.
- **C_UK014_70 — MSc Forensic Biological Anthropology**. The attempted specialist URL returned 404. Establish a current exact postgraduate Biological Anthropology route.
- **C_UK014_71 — MSc Marketing and User Experience**. The current key facts now mention September 2027 and the fee card shows £19,075. The September application option remains 24 months with placement. Confirm the standard one-year route and split campus delivery.
- **C_UK014_72 — MSc Strategic Fashion Marketing**. No exact Strategic Fashion Marketing MSc was established in the reviewed taught catalogue. Confirm the specialist award before using related marketing results.
- **C_UK014_73 — MSc Data Science and AI (with Placement)**. The 24-month Data Science and AI options are labelled part-time. No distinct full-time placement option was confirmed.
- **C_UK014_74 — MSc Cyber Security and Human Factors (with Placement)**. The MSc Cyber Security candidate lacks a confirmed two-year placement option. Confirm the old award mapping and placement variant.
- **C_UK014_75 — MSc International Management (with Placement)**. The 24-month full-time September placement option is advertised. Confirm Lansdowne plus Talbot activity and which academic year the placement is charged in. The current £1,955 placement line does not establish a future placement-year charge or whole-programme total.
- **C_UK014_76 — MSc Internet of Things**. The exact MSc Internet of Things URL returned 404 in this pass. Confirm a named current award and intake before applying any computing fee.
- **C_UK014_77 — MSc Software Engineering**. The exact MSc Software Engineering URL returned 404. Current integrated MSci Computer Science (Software Engineering) is a different award and entry route.
- **C_UK014_79 — MSc Innovation Management and Entrepreneurship**. The MSc Innovation Management and Entrepreneurship URL redirects to the postgraduate business subject area. Establish a current exact MSc route.
- **C_UK014_80 — MSc Health and State of Mind**. The attempted Health and State of Mind course URL returned 404. Confirm the exact award and admissions route.
- **C_UK014_81 — MA Social Work (Post-registration)**. The current qualifying MA Social Work is two years. The Children and Families PG Dip/MA has separate scope. No current one-year post-registration match was established.
- **C_UK014_82 — MSc Sustainable Economic Development**. The attempted Sustainable Economic Development MSc URL returned 404. Historic programme evidence requires current admissions confirmation.
- **C_UK014_83 — MA History**. The attempted MA History URL returned 404. The current BA History page is evidence for a separate undergraduate award.
- **C_UK014_88 — BA (Hons) International Tourism Management (with Foundation Year)**. The stored International Tourism foundation pathway may correspond to a Tourism or combined Tourism and Hospitality route. Confirm exact award, foundation option and year-specific fee.
- **C_UK014_89 — PhD Computer Animation**. Faculty routes advertise April and September 2027, while the stored route says October. September faculty fees are TBC. Confirm exact subject, supervisor, offer intake, duration and research fee band before changing the record.
- **C_UK014_90 — PhD Media and Communication**. Faculty routes advertise April and September 2027, while the stored route says October. September faculty fees are TBC. Confirm exact subject, supervisor, offer intake, duration and research fee band before changing the record.
- **C_UK014_91 — PhD Computing**. Faculty routes advertise April and September 2027, while the stored route says October. September faculty fees are TBC. Confirm exact subject, supervisor, offer intake, duration and research fee band before changing the record.
- **C_UK014_92 — PhD Management**. Faculty routes advertise April and September 2027, while the stored route says October. September faculty fees are TBC. Confirm exact subject, supervisor, offer intake, duration and research fee band before changing the record.
- **C_UK014_93 — PhD Health and Social Care**. Faculty routes advertise April and September 2027, while the stored route says October. September faculty fees are TBC. Confirm exact subject, supervisor, offer intake, duration and research fee band before changing the record.
- **C_UK014_94 — PhD Tourism and Hospitality**. Faculty routes advertise April and September 2027, while the stored route says October. September faculty fees are TBC. Confirm exact subject, supervisor, offer intake, duration and research fee band before changing the record.
- **C_UK014_95 — MSc Data Science and AI (Jan Start)**. Typical January deposit date is 1 November. BU directs applicants to their offer deadline and does not automatically withdraw unpaid offers. Confirm individual admissions/CAS/remaining capacity before activating these three routes.
- **C_UK014_96 — MSc Cyber Security and Human Factors (Jan Start)**. The exact Cyber Security and Human Factors award remains unconfirmed. MSc Cyber Security advertises a separate 16-month January option and fee.
- **C_UK014_97 — MSc International Management (Jan Start)**. Typical January deposit date is 1 November. BU directs applicants to their offer deadline and does not automatically withdraw unpaid offers. Confirm individual admissions/CAS/remaining capacity before activating these three routes.
- **C_UK014_98 — MSc Marketing Management (Jan Start)**. Typical January deposit date is 1 November. BU directs applicants to their offer deadline and does not automatically withdraw unpaid offers. Confirm individual admissions/CAS/remaining capacity before activating these three routes.
- **C_UK014_99 — MSc Events Management (Jan Start)**. The MSc Events Management URL redirects to a subject area. Confirm a current exact January postgraduate option before changing this record.

Next UK university in the database is UK015 Brunel University London.

Full audit and evidence are in C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\bournemouth-handoff-20261107T132801705452Z\bournemouth-final-audit.json.
<!-- university-audit:UK014:final:end -->

<!-- university-audit:UK015:final:start -->
## UK — Brunel University of London (UK015) — final audit

**Reviewed with outstanding cases**

106 active records, 56 verified fee scopes and 50 held records.

Passed 72 regression calls and 106 audit-date comparison calls. 56 verified scopes returned an annual quote on the audit date. Source receipt dates and expiries are preserved.

| Outstanding group | Records |
|---|---:|
| Existing verified route collision | 1 |
| MBA intake and fee confirmation | 1 |
| January taught fees | 3 |
| Award, title or pathway mapping | 14 |
| PhD or MPhil scope | 12 |
| Exact admissions route unconfirmed | 10 |
| Foundation provider and progression | 7 |
| Online or distance delivery | 2 |

### Outstanding records

- **C_BRU015_RES_01 — MRes Social Policy**. Find an exact current subject and MRes award with an admissions route, intake and fee.
- **C_BRU015_RES_02 — MRes Education**. Find an exact current subject and MRes award with an admissions route, intake and fee.
- **C_BRU015_RES_03 — MPhil Engineering**. Confirm terminal MPhil award and stored level, exact subject and supervisor, mode, duration, intake, fee and any bench fees.
- **C_BRU015_RES_04 — MPhil Biosciences**. Confirm terminal MPhil award and stored level, exact subject and supervisor, mode, duration, intake, fee and any bench fees. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/phd-biosciences)
- **C_BRU015_RES_05 — MRes Health Sciences**. Find an exact current subject and MRes award with an admissions route, intake and fee.
- **C_BRU015_RES_06 — MRes Management**. Find an exact current subject and MRes award with an admissions route, intake and fee.
- **C_UK015_03 — BSc (Hons) Biomedical Sciences**. Confirm a documented mapping from the stored plural-title record to the current C902 route. The historical programme uses C900/C901. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/biomedical-science-bsc)
- **C_UK015_04 — BSc (Hons) Biomedical Sciences (Immunology)**. Find an exact current award and route with admissions, intake and fee evidence.
- **C_UK015_11 — BSc (Hons) Economics and Finance**. Stored Economics and Finance differs from Economics and Business Finance; confirm mapping. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/economics-and-business-finance-bsc)
- **C_UK015_18 — BSc (Hons) Environmental Sciences**. Find an exact current award and route with admissions, intake and fee evidence.
- **C_UK015_21 — MSc Public Health**. Stored Public Health differs from Public Health and Health Promotion; confirm mapping. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/public-health-and-health-promotion-msc)
- **C_UK015_22 — MBA Master of Business Administration**. January 2027 pending review. September 2027 held for the confirmed 2027/28 international fee and the exact full-time September eVision form. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/business-administration-mba)
- **C_UK015_26 — BA (Hons) Politics and International Relations**. Stored BA Politics and International Relations differs from BSc International Politics; qualification and subject need confirmation. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/international-politics-bsc)
- **C_UK015_27 — BSc (Hons) Criminology and Sociology**. Tie the stored course to the current L391 full-time Sociology and Criminology award using a course code or documented mapping. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/sociology-and-criminology-bsc)
- **C_UK015_37 — MA Media and Communications**. Stored MA versus current MSc Media and Communications; qualification correction required. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/media-and-communications-msc)
- **C_UK015_39 — MEng (Hons) Civil Engineering with Sustainability**. Stored Civil Engineering with Sustainability MEng is not the plain Civil Engineering MEng award by assumption. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/civil-engineering-meng)
- **C_UK015_40 — MEng (Hons) Mechanical Engineering with Automotive**. Stored Mechanical Engineering with Automotive MEng cannot be equated to plain Mechanical or Automotive MEng without mapping evidence. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/mechanical-engineering-meng)
- **C_UK015_41 — BSc (Hons) Environmental Sciences (with Placement Year)**. Find an exact current award and route with admissions, intake and fee evidence.
- **C_UK015_48 — PhD Engineering**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees.
- **C_UK015_49 — PhD Management**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees.
- **C_UK015_50 — PhD Computing**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/phd-computer-science)
- **C_UK015_51 — BA (Hons) Communication and Media Studies**. Stored BA Communication and Media Studies differs from BSc Media and Communications. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/media-and-communications-bsc)
- **C_UK015_52 — BA (Hons) Design Strategy and Innovation**. Stored undergraduate BA Design Strategy and Innovation differs from postgraduate MA; no cross-level substitution. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/design-strategy-and-innovation-ma)
- **C_UK015_53 — BSc (Hons) Biomedical Sciences (Genetics)**. Find an exact current award and route with admissions, intake and fee evidence.
- **C_UK015_55 — BSc (Hons) Business and Management (Marketing)**. Current Marketing BSc / Accounting and Business Management BSc is a documentary alternative, not proof that the stored historical Business and Management pathway is identical. Confirm alias, award, level and stored-record mapping before selecting a new intake or fee. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/marketing-bsc)
- **C_UK015_56 — BSc (Hons) Business and Management (Accounting)**. Current Marketing BSc / Accounting and Business Management BSc is a documentary alternative, not proof that the stored historical Business and Management pathway is identical. Confirm alias, award, level and stored-record mapping before selecting a new intake or fee. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/accounting-and-business-management-bsc)
- **C_UK015_59 — BSc (Hons) Sport, Health and Exercise Sciences (Coaching)**. Stored Coaching pathway differs from the full current Physical Education, Coaching and Social Issues pathway. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/sport-health-and-exercise-sciences-physical-education-coaching-and-social-issues-bsc)
- **C_UK015_62 — MSc Civil Engineering with Sustainability**. Stored Civil Engineering with Sustainability MSc differs from plain Civil Engineering MSc. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/civil-engineering-msc)
- **C_UK015_64 — MSc Cyber Security**. Find an exact current award and route with admissions, intake and fee evidence.
- **C_UK015_70 — MSc Occupational Therapy (Distance Learning)**. Confirm an exact online or distance award, duration, intake and fee basis. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/advanced-clinical-practice-occupational-therapy-pgcert-pgdip-and-msc)
- **C_UK015_71 — MA Education (Online)**. Confirm an exact online or distance award, duration, intake and fee basis. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/education-ma)
- **C_UK015_73 — MSc Data Science and Analytics (Jan Start)**. Confirm exact January 2027 fee and resolve conflicting one-year and 15-month metadata for the standard full-time route. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/data-science-and-analytics-msc)
- **C_UK015_74 — MSc Management (Jan Start)**. Confirm exact January 2027 fee and approve any duration correction from one year to the documented 15-month full-time option. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/management-msc)
- **C_UK015_75 — PhD Structural Engineering**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees.
- **C_UK015_77 — BSc (Hons) Biomedical Sciences (with Foundation Year)**. Confirm provider, exact degree progression, stage and duration, international intake and foundation-year fee.
- **C_UK015_78 — BEng (Hons) Engineering (with Foundation Year)**. Confirm provider, exact degree progression, stage and duration, international intake and foundation-year fee. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/engineering-with-an-integrated-foundation-year)
- **C_UK015_79 — BSc (Hons) Computer Science (with Foundation Year)**. Confirm provider, exact degree progression, stage and duration, international intake and foundation-year fee. Recheck the canonical provider page after the prior redirect or provider access failure.
- **C_UK015_80 — BSc (Hons) Business and Management (with Foundation Year)**. Confirm provider, exact degree progression, stage and duration, international intake and foundation-year fee. Recheck the canonical provider page after the prior redirect or provider access failure.
- **C_UK015_81 — LLB (Hons) Law (with Foundation Year)**. Confirm provider, exact degree progression, stage and duration, international intake and foundation-year fee.
- **C_UK015_82 — BSc (Hons) Psychology (with Foundation Year)**. Confirm provider, exact degree progression, stage and duration, international intake and foundation-year fee.
- **C_UK015_83 — BSc (Hons) Economics (with Foundation Year)**. Confirm provider, exact degree progression, stage and duration, international intake and foundation-year fee. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/economics-and-mathematics-with-an-integrated-foundation-year)
- **C_UK015_87 — BSc (Hons) Physics**. Find an exact current award and route with admissions, intake and fee evidence.
- **C_UK015_90 — PhD Education**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/phd-education)
- **C_UK015_91 — PhD Law**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/phd-law)
- **C_UK015_92 — PhD Biomedical Sciences**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/phd-biosciences)
- **C_UK015_93 — PhD Design**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/phd-design)
- **C_UK015_94 — PhD Economics and Finance**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/phd-economics-and-finance)
- **C_UK015_95 — PhD Public Health and Health Promotion**. Confirm exact subject/project and supervision, the next available intake, applicable international band and any bench fees. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/public-health-and-health-promotion-phd)
- **C_UK015_99 — LLM Law (Jan Start)**. Confirm exact January 2027 fee and approve any duration correction from one year to the advertised 15-month full-time option. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/master-of-laws-llm-law)
- **C_UK015_100 — MSc Sustainability, Entrepreneurship and Design (Jan Start)**. September alternative duplicates the verified C_UK015_38 route. Confirm the status of the January option and review references for any later retirement proposal. [Reviewed route evidence](https://www.brunel.ac.uk/study/courses/sustainability-entrepreneurship-and-design-msc)

The JSON audit preserves the intake-specific MBA holds, the Sustainability route collision, and the earlier reasons for each held record.

Full audit: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\brunel-handoff-20261110T000826575213Z\brunel-final-audit.json`.

Next UK university in the database is UK016 Buckinghamshire New University.
<!-- university-audit:UK015:final:end -->

<!-- university-audit:UK016:final:start -->
## UK — Buckinghamshire New University (UK016) — final audit

**Reviewed with outstanding cases**

205 records audited. 16 verified entry-year fees, 188 active fee reviews outstanding and 1 retired duplicate.

Compare Tuition returned 16 verified annual quotes during the audit. Availability and receipt dates are recorded separately.

Data Science requires an exact September 2027 fee. The verified April fee is retained as documentary evidence. Digital Marketing Leadership requires campus confirmation.

Aviation Security has a £6,090 annual entry-year fee for part-time distance learning. Its whole-programme total is unconfirmed. Scholarship deductions require confirmed applicability. Deposits remain offer-specific.

The audit uses saved evidence and does not refresh university sources.

| Outstanding reason | Active records |
|---|---:|
| campus confirmation pending | 1 |
| exact course scope unconfirmed | 76 |
| exact source pending | 12 |
| official page route unconfirmed | 24 |
| official route fee pending | 49 |
| official source access pending | 5 |
| postgraduate fee or application scope pending | 5 |
| september fee unverified | 1 |
| ucas option fee pending | 15 |

### Outstanding records

- **C_BNU016_01 — BA (Hons) Business Management (Top-up)**. BNU lists full time, one year, High Wycombe / Uxbridge. Confirm the campus for the specific intake. This and the other Business Management top-up record share the same page and scope. Review them as a possible duplicate pair. Verify the intake-specific international fee and the applicable application scope.
- **C_BNU016_RES_01 — Masters by Research (Health and Social Care)**. BNU’s Graduate School lists MPhil, PhD and EdD. Confirm the separately named master’s-by-research award and subject route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_BNU016_RES_02 — Masters by Research (Business and Law)**. BNU’s Graduate School lists MPhil, PhD and EdD. Confirm the separately named master’s-by-research award and subject route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_BNU016_RES_03 — Masters by Research (Creative and Digital Industries)**. BNU’s Graduate School lists MPhil, PhD and EdD. Confirm the separately named master’s-by-research award and subject route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_BNU016_RES_04 — Masters by Research (Society and Culture)**. BNU’s Graduate School lists MPhil, PhD and EdD. Confirm the separately named master’s-by-research award and subject route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_01 — BSc (Hons) Aviation Management**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_02 — BSc (Hons) Air Transport with Commercial Pilot Training**. Current award is Aviation Management with Commercial Pilot Training in Aeroplanes. BNU separately lists a helicopter route. Confirm the historic award and aircraft route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_03 — BSc (Hons) Adult Nursing**. BNU lists full time, three or four years, High Wycombe / Uxbridge. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_04 — BSc (Hons) Mental Health Nursing**. BNU lists full time, three or four years, Uxbridge. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_05 — BA (Hons) 3D Game Art**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_06 — BA (Hons) Animation**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_07 — BSc (Hons) Computer Science**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_08 — BSc (Hons) Cyber Security**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_09 — BSc (Hons) International Business Studies**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_10 — BSc (Hons) Accounting and Finance**. BNU uses Finance and Accounting. Confirm the record-to-award mapping before substituting this title. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_100 — MSc Digital Marketing Leadership (Jan Start)**. BNU lists full time, one or two years, High Wycombe / Nottingham. Confirm the campus for the specific intake. The one-year standard option is the relevant match. The retrieved tuition section is labelled 2027/28. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_101 — MSc Applied Positive Psychology (Part-time)**. BNU lists part time, two or three years, Distance Learning. Confirm the stored campus, mode or duration before treating the option as exact. Two stored Applied Positive Psychology part-time rows appear to overlap. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_102 — MSc Applied Positive Psychology (Full-time)**. BNU lists part time, two or three years, Distance Learning. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_103 — MSc Human Performance Optimization**. BNU lists part time, two years, Blended Learning. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_105 — BSc (Hons) Specialist Practitioner (Community Children's Nursing)**. Children’s Nursing is a pre-registration degree. A Community Children’s Nursing specialist-practitioner route requires its own award and admissions evidence. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_106 — BSc (Hons) Aviation Management with Logistics**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_107 — BSc (Hons) Aviation Management with Logistics (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_108 — MSc Mental Health Nursing (Pre-registration)**. BNU lists full time, two years, Uxbridge. BNU describes a pre-registration route at Uxbridge. Confirm the stored High Wycombe campus separately. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_109 — MSc Adult Nursing (Pre-registration)**. BNU lists full time, two years, Uxbridge. BNU describes a pre-registration route at Uxbridge. Confirm the stored High Wycombe campus separately. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_11 — LLB (Hons) Law**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_110 — BSc (Hons) Operating Department Practice**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_111 — BSc (Hons) Professional Practice (Healthcare)**. BNU lists full time, one year, Uxbridge. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_112 — BSc (Hons) Professional Policing**. The checked BNU Professional Policing URL returned HTTP 403. Programme specifications establish the award, without confirming a current admissions page. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_113 — BA (Hons) Primary Education (with QTS)**. The page is Childhood Studies with Primary Education. Confirm the stored Primary Education award and QTS separately. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_114 — BSc (Hons) Psychology with Forensic Psychology**. The 2027 UCAS listing uses Forensic Psychology and links BNU’s Criminal Psychology route. Neither source states the stored Psychology with Forensic Psychology award title. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_115 — BSc (Hons) Psychology with Social Psychology**. BNU Psychology is a related programme. A Social Psychology award or named pathway was not confirmed. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_116 — BA (Hons) Textiles Design**. The live Textile Design page covers a one-year top-up. The stored record requires a three-year degree. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_117 — BA (Hons) Textiles Design (with Foundation Year)**. The live Textile Design page is a top-up. Confirm the separately advertised four-year foundation route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_118 — BA (Hons) Illustration**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_119 — BA (Hons) Illustration (with Foundation Year)**. The BNU page confirms the base award. Confirm the separate four-year foundation option, campus and intake. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_12 — BSc (Hons) Psychology**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_120 — BA (Hons) Graphic Design**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_121 — BA (Hons) Graphic Design (with Foundation Year)**. The exact UCAS option links to a BNU course page that returned HTTP 403. Recheck the official page and confirm the option-specific fee.
- **C_UK016_122 — BSc (Hons) Software Engineering**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_123 — BSc (Hons) Software Engineering (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_124 — BSc (Hons) Artificial Intelligence**. The live undergraduate award is Computer Science with Artificial Intelligence. Confirm the standalone Artificial Intelligence award mapping. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_125 — BSc (Hons) Artificial Intelligence (with Foundation Year)**. The related award adds Computer Science. Confirm the award and foundation option independently. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_126 — BSc (Hons) Computing**. Computer Science is a related degree. Confirm a separately advertised BSc Computing award. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_127 — BSc (Hons) Computing (with Foundation Year)**. Confirm the separate BSc Computing award and its foundation year. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_128 — BA (Hons) Business Management and Marketing**. BNU lists Business Management and Marketing separately. Confirm the joint award or named pathway. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_129 — BA (Hons) Business Management and Marketing (with Foundation Year)**. Confirm the joint Business Management and Marketing award and foundation route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_13 — BA (Hons) Fashion Design**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_130 — BA (Hons) Business Management and Human Resources**. Confirm the Human Resources pathway and the award title. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_131 — BA (Hons) Business Management and Human Resources (with Foundation Year)**. Confirm the Human Resources pathway and its foundation route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_132 — BSc (Hons) Sport and Exercise Psychology**. A BNU Psychology specification documents the Sport and Exercise Psychology pathway. A current exact admissions course page was not established. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_133 — BSc (Hons) Sport and Exercise Psychology (with Foundation Year)**. Confirm Sport and Exercise Psychology as a current foundation entry route, beyond the historical programme specification. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_134 — BSc (Hons) Sports Coaching**. BNU advertises named BA Sports Coaching pathways. Confirm the stored BSc award and the specific pathway. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_135 — BSc (Hons) Sports Coaching (with Foundation Year)**. Confirm the BSc award, named pathway and foundation route separately from BNU’s advertised BA. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_136 — BA (Hons) Fashion Promotion and Communication**. The exact UCAS option links to a BNU course page that returned HTTP 403. Recheck the official page and confirm the option-specific fee.
- **C_UK016_137 — BA (Hons) Fashion Promotion and Communication (with Foundation Year)**. The exact UCAS option links to a BNU course page that returned HTTP 403. Recheck the official page and confirm the option-specific fee.
- **C_UK016_138 — BA (Hons) Costume Design and Making**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_139 — BA (Hons) Costume Design and Making (with Foundation Year)**. The BNU page confirms the base award. Confirm the separate four-year foundation option, campus and intake. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_14 — BSc (Hons) Architectural Design and Technology**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_140 — BA (Hons) Set Design for Stage and Screen**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_141 — BA (Hons) Set Design for Stage and Screen (with Foundation Year)**. The BNU page confirms the base award. Confirm the separate four-year foundation option, campus and intake. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_142 — EdD Professional Doctorate in Education**. BNU’s Graduate School describes a part-time, work-based EdD and advertises a 4 January 2027 start. The stored October 2026 record needs a separate intake and duration review. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_143 — MPhil Art, Design, Performance and Environment**. The Graduate School publishes the general research awards. Confirm the exact named subject, mode, supervisor and intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_144 — MPhil Business, Management, Aviation and Security**. The Graduate School publishes the general research awards. Confirm the exact named subject, mode, supervisor and intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_145 — MPhil Nursing, Health and Wellbeing**. The Graduate School publishes the general research awards. Confirm the exact named subject, mode, supervisor and intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_146 — BA (Hons) Animation (Top-Up)**. The live Animation page lists standard and online degrees. The checked top-up URL returned HTTP 404. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_147 — BA (Hons) 3D Game Art (Top-Up)**. The live 3D Game Art page lists standard and online degrees. The checked top-up URL returned HTTP 404. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_148 — BA (Hons) Business Management (Top-Up)**. BNU lists full time, one year, High Wycombe / Uxbridge. Confirm the campus for the specific intake. This and the other Business Management top-up record share the same page and scope. Review them as a possible duplicate pair. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_149 — BSc (Hons) Aviation Management (Top-Up)**. The live page is the standard degree. Confirm a separate one-year top-up. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_15 — BSc (Hons) Health and Social Care**. The matching subject is offered as FDA Health and Social Care. The stored award is a BSc. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_150 — BA (Hons) Early Childhood Studies (Top-Up)**. BNU’s Professional Practice top-up has a different award title. Confirm an exact Early Childhood Studies top-up. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_151 — BA (Hons) Costume Design and Making (Top-up)**. BNU lists full time, one year, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_152 — BA (Hons) Fashion Design (Top-up)**. BNU lists full time, one year, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_153 — BA (Hons) Graphic Design (Top-up)**. BNU lists full time, one year, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_154 — BA (Hons) Illustration (Top-up)**. BNU lists full time, one year, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_155 — BA (Hons) Interior and Spatial Design (Top-up)**. BNU lists full time, one year, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_156 — BA (Hons) Textiles Design (Top-up)**. BNU lists full time, one year, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_157 — BA (Hons) Visual Effects (Top-up)**. The checked Visual Effects top-up URL returned HTTP 404. A UCAS standard or foundation listing does not cover this top-up. Locate a current official source for the exact course and route.
- **C_UK016_158 — BA (Hons) Music Business (Top-up)**. The standard three-year Music Business degree does not establish a one-year top-up. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_159 — BSc (Hons) Air Transport with Commercial Pilot Training (with Foundation Year)**. Confirm the older Air Transport award and specific aircraft pathway. A four-year foundation option needs its own evidence. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_16 — BSc (Hons) Sport and Exercise Science**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_160 — BSc (Hons) Sports Coaching (Top-up)**. The related course is a BA Sports Coaching pathway. Confirm a separately advertised BSc top-up. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_161 — BA (Hons) Creative Media Production (Top-up)**. Confirm the named award and its own advertised option. A nearby title or base route is insufficient. Locate a current official source for the exact course and route.
- **C_UK016_162 — BSc (Hons) Professional Policing (Top-up)**. No current BNU course page verified for the one-year Professional Policing top-up. The standard Professional Policing specification does not identify this option. Locate a current official source for the exact course and route.
- **C_UK016_163 — MSc Cyber Security (with Professional Placement)**. BNU explicitly describes the two-year placement variant on the shared course page. Verify the placement-specific intake and application route before any update. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_164 — MSc Artificial Intelligence (with Professional Placement)**. BNU explicitly describes the two-year placement variant on the shared course page. Verify the placement-specific intake and application route before any update. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_165 — MSc Data Science (with Professional Placement)**. BNU explicitly describes the two-year placement variant on the shared course page. Verify the placement-specific intake and application route before any update. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_166 — MSc International Business Management (with Professional Placement)**. The page matches the base award. The two-year placement option for the stored route could not be confirmed. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_167 — MSc Digital Marketing Leadership (with Professional Placement)**. BNU explicitly describes the two-year placement variant on the shared course page. Verify the placement-specific intake and application route before any update. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_168 — MSc Construction Project Management (with Professional Placement)**. BNU explicitly describes the two-year placement variant on the shared course page. Verify the placement-specific intake and application route before any update. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_169 — MSc Engineering Management (with Professional Placement)**. BNU explicitly describes the two-year placement variant on the shared course page. Verify the placement-specific intake and application route before any update. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_17 — International MBA**. The previous university MBA URL returned HTTP 404. The programme specification establishes historical award identity only. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_170 — MSc Sustainable Electrical Power Engineering (with Professional Placement)**. The page matches the base award. The two-year placement option for the stored route could not be confirmed. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_171 — MSc Hospitality Leadership (with Professional Placement)**. The page matches the base award. The two-year placement option for the stored route could not be confirmed. BNU lists High Wycombe. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_172 — MSc International Supply Chain Management (with Professional Placement)**. BNU explicitly describes the two-year placement variant on the shared course page. Verify the placement-specific intake and application route before any update. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_173 — MSc Finance and Investment (with Professional Placement)**. BNU explicitly describes the two-year placement variant on the shared course page. Verify the placement-specific intake and application route before any update. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_174 — International MBA (with Professional Placement)**. The previous BNU MBA page returned HTTP 404. Confirm the two-year placement route separately from standard, partner and top-up MBA variants. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_175 — MSc Applied Forensic Psychology (with Professional Placement)**. The page matches the base award. The two-year placement option for the stored route could not be confirmed. BNU lists Distance Learning. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_176 — BSc (Hons) Health and Social Care (Top-Up)**. BNU lists a BA Integrated Health and Social Care top-up. The stored title and BSc award differ. UCAS also identifies a separate partner route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_177 — BSc (Hons) Psychology (Top-Up)**. BNU’s Psychology degree does not establish a separate one-year top-up. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_178 — BSc (Hons) International Business Studies (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_179 — BSc (Hons) Cloud Computing**. Cloud Computing appears as a module or topic within related degrees. A standalone BSc route was not confirmed. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_180 — BSc (Hons) Cloud Computing (with Foundation Year)**. Confirm a standalone Cloud Computing award with foundation entry. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_181 — BSc (Hons) Criminology (Top-Up)**. BNU’s standard Criminology degree does not establish the one-year top-up. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_182 — LLB (Hons) Law (Top-Up)**. BNU’s standard LLB does not establish a separate one-year top-up. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_183 — FDA Health and Social Care**. BNU lists full time, two years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_184 — BA (Hons) Games Development**. BNU advertises BSc Computer Games Development. The stored award is BA Games Development. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_185 — BA (Hons) Games Development (with Foundation Year)**. The BNU Computer Games Development foundation option is a BSc pathway. The stored award is a BA. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_186 — BA (Hons) Visual Effects (with Foundation Year)**. UCAS identifies the award and duration. A working exact BNU course page was not established. Recheck the official page and confirm the option-specific fee.
- **C_UK016_187 — BA (Hons) Product Design**. BNU advertises BSc Product and Furniture Design. The stored award is BA Product Design. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_188 — BA (Hons) Product Design (with Foundation Year)**. BNU’s related foundation option is in BSc Product and Furniture Design. The stored award is a BA. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_189 — BA (Hons) Dance and Fitness**. The BNU course is Dance. Confirm the exact Dance and Fitness award. Locate a current official source for the exact course and route.
- **C_UK016_190 — BA (Hons) Dance and Fitness (with Foundation Year)**. The BNU course is Dance. Confirm the exact Dance and Fitness award and foundation route. Locate a current official source for the exact course and route.
- **C_UK016_191 — BSc (Hons) Health and Wellbeing (April Start)**. Health and Social Science is a different title. Confirm the Health and Wellbeing award and April intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_192 — BA (Hons) Business Management and Finance (April Start)**. Finance and Business and Business Management are different titles. Confirm the stored joint award and April intake. Locate a current official source for the exact course and route.
- **C_UK016_194 — MSc Digital Marketing (April Start)**. The live MSc is Digital Marketing Leadership. Confirm the stored Digital Marketing award before mapping. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_196 — MSc Strategic Project Management (April Start)**. Construction Project Management has a different title. Confirm the exact Strategic Project Management award and April intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_200 — International MBA (April Start)**. The previous BNU MBA page returned HTTP 404. The historical April MBA joining instructions do not establish a new April intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_21 — MSc Digital Marketing Leadership**. The September 2027 fee is published, and the campus for portal option 80550 needs confirmation. Confirm the campus for the exact option before applying the fee or a campus-based alumni discount.
- **C_UK016_22 — MSc Hospitality Leadership**. BNU lists full time, one year, High Wycombe. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_23 — MSc Data Science**. The September 2027 international fee is unverified. The £16,280 April 2027 fee is recorded as documentary evidence. Obtain an exact September fee or separately approve an intake change.
- **C_UK016_26 — BA (Hons) Audio and Music Production**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_27 — BA (Hons) Music Business**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_28 — BA (Hons) Interior and Spatial Design**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_29 — BA (Hons) Acting for Stage and Screen**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_30 — BA (Hons) Event Management**. BNU lists full time, three years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_31 — BSc (Hons) Aviation Management (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_32 — BA (Hons) 3D Game Art (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_33 — BA (Hons) Animation (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_34 — BA (Hons) Fashion Design (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_35 — BSc (Hons) Architectural Design and Technology (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_36 — MA Advanced 3D Animation**. BNU lists full time, one year, High Wycombe. Confirm the exact intake, campus and fee year for the stored option.
- **C_UK016_37 — MA Advanced 3D Game Art**. BNU lists full time, one year, High Wycombe. Confirm the exact intake, campus and fee year for the stored option.
- **C_UK016_38 — MA Filmmaking**. BNU lists full time, one year, High Wycombe. Confirm the exact intake, campus and fee year for the stored option.
- **C_UK016_39 — MA Music Business**. The live BNU Music Business page is a BA. The stored record is an MA. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_40 — MA Music and Audio Production**. BNU lists full time, one year, High Wycombe. Confirm the exact intake, campus and fee year for the stored option.
- **C_UK016_41 — MA Design Innovation**. BNU published a programme specification and a September 2025 welcome pack. No current admissions page was found. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_42 — MA Special Effects for Film and TV**. BNU lists full time, one year, High Wycombe. Confirm the exact intake, campus and fee year for the stored option.
- **C_UK016_43 — MSc Hospitality Strategy and Governance**. The BNU course URL returned HTTP 403. The retrieved UCAS listing was for September 2026 at High Wycombe. The stored campus is Missenden Abbey. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_44 — MSc Food Media and Marketing**. BNU programme specification located. A current admissions page and intake were not established. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_47 — MSc Child Protection and Adult Safeguarding**. BNU lists full time, one year, Distance Learning. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_48 — MSc Aviation Security**. BNU lists part time, two years, Distance Learning. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_49 — MA Interior and Spatial Design (Online)**. A historical BNU welcome pack identifies the part-time distance course. The UCAS full-time online listing is a separate route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_51 — BSc (Hons) Paramedic Science**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_52 — BA (Hons) Acting (2 Year Accelerated)**. An indexed UCAS result identifies a two-year accelerated Court Theatre Training Company partner route. Direct retrieval returned HTTP 404. Confirm the exact provider and campus. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_53 — BA (Hons) Advertising**. The advertised award is Creative Advertising. Confirm the title mapping from the stored Advertising record. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_54 — MSc Applied Forensic Psychology**. BNU lists full time, one year, Distance Learning. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_55 — MSc Applied Positive Psychology**. BNU lists part time, two or three years, Distance Learning. Confirm the stored campus, mode or duration before treating the option as exact. Two stored Applied Positive Psychology part-time rows appear to overlap. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_56 — MSc Aviation Operations and Management (Distance Learning)**. BNU lists part time, two years, Distance Learning. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_57 — MSc Advanced Clinical Practice**. BNU lists part time, three years, Uxbridge. BNU requires employment in relevant clinical practice and access to a named consultant supervisor. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_58 — BSc (Hons) Nursing (Top-Up)**. The related BSc Professional Nursing Practice top-up is two years by distance learning with a July 2027 start. The MSc Nursing top-up is a different award. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_59 — MA Performance and Digital Media**. BNU published a programme specification. No current admissions page was established. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_60 — MSc Engineering Design**. The BNU Engineering Design page is for the BEng. The stored award is an MSc. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_61 — MSc Human Performance Optimization**. BNU lists part time, two years, Blended Learning. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_62 — MSc Hotel Innovation and Sustainability**. The BNU course URL returned HTTP 403. A programme specification does not establish current recruitment or the Missenden Abbey route. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_63 — BA (Hons) International Hospitality Management**. BNU lists full time, three years, High Wycombe. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_67 — BA (Hons) Visual Effects**. UCAS identifies the award and duration. A working exact BNU course page was not established. Recheck the official page and confirm the option-specific fee.
- **C_UK016_68 — BA (Hons) Post-Production**. Post-production is covered within Film Production. A separately advertised BA Post-Production was not established. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_69 — BA (Hons) Criminology and Law**. BNU awards a BSc in Criminology and Law. The stored record specifies a BA. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_70 — BSc (Hons) Health and Social Science (April Start)**. BNU lists full time, three or four years, High Wycombe / Uxbridge. Confirm the campus for the specific intake. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_71 — BSc (Hons) Psychology with Counselling**. The advertised degree is Counselling and Psychotherapy. A Psychology with Counselling award mapping was not established. Locate a current official source for the exact course and route.
- **C_UK016_72 — BA (Hons) Education (Special Educational Needs and Disability)**. Confirm the named award and its own advertised option. A nearby title or base route is insufficient. Locate a current official source for the exact course and route.
- **C_UK016_73 — MSc Strategic Project Management**. Construction Project Management is a different title. No exact BNU Strategic Project Management course page was established. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_74 — BSc (Hons) Social Work**. BNU lists full time, three or four years, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_75 — MEng (Hons) Computer Science**. The current BNU pages reviewed identify BSc and MSc Computer Science routes. Confirm the exact integrated MEng separately. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_76 — BSc (Hons) Children's Nursing**. BNU lists full time, three or four years, Uxbridge. Confirm the stored campus, mode or duration before treating the option as exact. Resolve the route mismatch and confirm the fee for the exact intake.
- **C_UK016_77 — BA (Hons) Creative Media Production**. Confirm the named award and its own advertised option. A nearby title or base route is insufficient. Locate a current official source for the exact course and route.
- **C_UK016_78 — BA (Hons) Creative Media Production (with Foundation Year)**. Confirm the named award and its own advertised option. A nearby title or base route is insufficient. Locate a current official source for the exact course and route.
- **C_UK016_79 — BA (Hons) Audio and Music Production (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_80 — BA (Hons) Music Business (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_81 — BA (Hons) Acting for Stage and Screen (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_82 — BA (Hons) Interior and Spatial Design (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_83 — BSc (Hons) Psychology and Criminology**. BNU’s programme specification documents Psychology and Criminology as a pathway. A current exact admissions course page was not established. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_84 — BSc (Hons) Psychology with Counselling (with Foundation Year)**. Confirm the Psychology with Counselling award and its own foundation-year route. Locate a current official source for the exact course and route.
- **C_UK016_85 — BSc (Hons) Sport and Exercise Science (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_86 — LLB (Hons) Law (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_87 — BA (Hons) Event Management (with Foundation Year)**. The UCAS option identifies a four-year foundation degree and links to this BNU page. Verify the international fee for the exact UCAS option and intake.
- **C_UK016_88 — BA (Hons) Education (SEND) (with Foundation Year)**. Confirm the named award and its own advertised option. A nearby title or base route is insufficient. Locate a current official source for the exact course and route.
- **C_UK016_89 — PhD Aviation**. The Graduate School publishes the general research awards. Confirm the exact named subject, mode, supervisor and intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_90 — PhD Nursing and Healthcare**. The Graduate School publishes the general research awards. Confirm the exact named subject, mode, supervisor and intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_91 — PhD Psychology**. The Graduate School publishes the general research awards. Confirm the exact named subject, mode, supervisor and intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_92 — PhD Design and Creative Industries**. The Graduate School publishes the general research awards. Confirm the exact named subject, mode, supervisor and intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_93 — PhD Management and Business**. The Graduate School publishes the general research awards. Confirm the exact named subject, mode, supervisor and intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_94 — PhD Sport and Performance**. The Graduate School publishes the general research awards. Confirm the exact named subject, mode, supervisor and intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_95 — MSc Cyber Security (Jan Start)**. BNU lists full time, one or two years, High Wycombe. BNU explicitly excludes the industrial-placement variant from January 2027. The one-year option is the relevant match. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_96 — International MBA (Jan Start)**. The previous BNU MBA page returned HTTP 404. The MBA is absent from the January 2027 shortlist. Historical and partner routes cannot establish this BNU-campus intake. Confirm the exact course, mode, duration and intake before verifying fees.
- **C_UK016_97 — MSc Computer Science (Conversion) (Jan Start)**. BNU lists full time, one year, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_98 — MPH Public Health (Jan Start)**. BNU lists full time, one year, High Wycombe. Verify the intake-specific international fee and the applicable application scope.
- **C_UK016_99 — MSc Strategic Project Management (Jan Start)**. The January shortlist lists Construction Project Management. Confirm Strategic Project Management as a separate BNU award. Confirm the exact course, mode, duration and intake before verifying fees.

The retired Supply Chain duplicate is C_UK016_195. Its retained April record is C_UK016_66.

Next UK university in the database is UK017 Canterbury Christ Church University.

Full audit and evidence are in `C:\Users\DELL\Downloads\academy-main\academy-main\logs\scraping-progress\bnu-handoff-20261112T134657856963Z\bnu-final-audit.json`.
<!-- university-audit:UK016:final:end -->


<!-- university-audit:UK017:final:start -->
## UK — Canterbury Christ Church University (UK017): final saved-data audit

Status: **reviewed with outstanding cases**. This audit was completed on 12 November 2026 and is added here from the saved final audit report so the register retains the UK university sequence before Cardiff Met.

- Total course records: 209; active: 209; inactive: 0.
- Verified international fee receipts: 0; active fee reviews outstanding: 209.
- Documentary fee candidates: 28 courses / 31 options; actionable import proposals: 0.
- The audit made no database changes. Keep all course fees pending until the exact route, tuition, intake and duration are verified.
- Full audit and course-level findings: `logs/scraping-progress/cccu-handoff-20261112T190810860108Z/cccu-final-audit.json`.

Next UK university: UK019 Cardiff University.
<!-- university-audit:UK017:final:end -->

<!-- university-audit:UK018:final:start -->
## UK — Cardiff Metropolitan University (UK018): 8 December 2026 audit

Status: **reviewed with outstanding cases**. The read-only audit reported 209 course records, 208 active, one inactive, 48 verified international fee receipts, 160 active fee reviews outstanding, and zero undergraduate application checks queued. The audit made no database or register changes.

### Verified May ACS scope

- `C_UK018_93` — MSc Advanced Computer Science (May Start), May 2027, 12 months full time, Llandaff Campus.
- Gross tuition: **GBP 17,600** for academic year 2026/27 on a full-time course-fee basis. The importer applied this to the reviewed tuition rows.
- No applicant scholarship award, automatic deduction, personal deposit amount or personal deadline was confirmed. Use the offer-letter deposit instruction.
- Exact international portal option, application opening and capacity remain unconfirmed. Evidence expires after 15 December 2026.
- Import applied once; the repeat reported `already_imported`. Import and repeat records: `logs/cardiff-met/may-acs-import-20261208T164800738261Z/reconciliation.json` and `logs/cardiff-met/may-acs-import-20261208T165353029914Z/reconciliation.json`.

### Outstanding reviews

Keep the two May MBA pathways `C_UK018_192` and `C_UK018_193` pending: the exact international pathway binding and fee-period scope remain unresolved. The other 158 active pending records retain their saved course-specific findings. Their detailed review evidence is in `data/universities/uk/cardiff_met/remaining168-review-20261207.json`, `data/universities/uk/cardiff_met/may3-review-20261208.json`, and the pending records in the May ACS import reconciliation.

The one inactive duplicate is retained in the database; the retirement review identifies `C_UK018_100` as the duplicate of active canonical course `C_UK018_46`. No record was deleted.

Full audit generated on the user's machine: `C:\Users\DELL\Downloads\academy-main\academy-main\logs\cardiff-met\audit-20261208T233031814895Z\reconciliation.json`. The uploaded project copy did not contain that generated reconciliation JSON, so this entry preserves the exact console summary and report path.

Cardiff Met (UK018) is closed for now as reviewed with outstanding cases. The user directed the workflow to proceed to Cardiff University (UK019) while retaining the 160 unresolved fee reviews and their documented reasons.
### Review of the remaining 160 active fee cases — 9 December 2026

The 8 December audit reports 48 verified fee receipts and 160 active fee reviews outstanding. A batch reconciliation against the saved 168-course review confirms that the eight removed from that pending set are the seven September 2027 UG imports and `C_UK018_93` (May 2027 MSc Advanced Computer Science). The remaining 160 match the latest pending list exactly. No additional course-specific fee proposal is supported without resolving source identity/option, intake, fee basis or applicant scope. This review made no database changes.

| Pending review group | Cases |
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

The two May MBA cases remain pending. Shared fee, scholarship, date and deposit pages were rechecked on 9 December; course-specific evidence remains current only through 14 December (May review through 15 December). No scholarship awards, net tuition deductions or personal deposit quotes were confirmed for these 160 cases. Full per-course findings: `data/universities/uk/cardiff_met/remaining160-review-20261209.json` and `data/universities/uk/cardiff_met/remaining160-review-20261209.md`.

Workflow transition to UK019 was authorized. Cardiff Met remains reviewed with outstanding cases; its 160 unresolved reviews are retained for a later return. Cardiff University is now pending, so proceed to UK020.

### May 2027 MBA refresh — 9 December 2026

Official Cardiff Met evidence confirms the named MBA Business Analytics and MBA Project Management pathways, May availability at MBA-family level, Llandaff campus and a general 12–16 month duration. International fee tables list MBA at £19,500 in both 2026/27 and 2027/28; the 2026/27 table labels the course length as one year. The exact May route duration and total fee for either pathway are not stated, and pathway-specific application capacity is not confirmed. Individual scholarship/net tuition and offer-letter deposit amounts remain unconfirmed. Both records (`C_UK018_192`, `C_UK018_193`) remain pending; no fee import or database write. December-start routes are closed and excluded from collection. Detail: `data/universities/uk/cardiff_met/may-mba-review-20261209.md`.

### Review of 85 title/pathway cases — 9 December 2026

The 85 pending title/pathway cases were reconciled against saved course findings and current official catalogue references. Forty-eight have related-course leads only; 37 have no confirmed exact catalogue match. Their stored September 2026 intake is past. No exact future 2027 route and course-specific fee scope is established; 0 fee imports, scholarship deductions/net tuition or personal deposits confirmed. Keep all 85 pending. No database writes. December-start routes remain excluded from collection. Details: `data/universities/uk/cardiff_met/title-pathway-85-review-20261209.md`.

<!-- university-audit:UK018:final:end -->


<!-- university-audit:UK019:pending:start -->
## UK — Cardiff University (UK019): pending with outstanding cases, 9 December 2026

**Disposition:** Pending; return when Cardiff confirms the next relevant intake and application/registration dates. The next university is **UK020 City St George's, University of London**. No database changes were made.

The supplied project snapshot has 200 core course records, 18 separate research records, 400 core seed-fee rows and 36 research seed-fee rows. The 174 core records with September/October 2026 starts are past and require future-intake confirmation before course-level revalidation. The 18 research records also require exact future intake, supervisor, study mode, duration and fee confirmation.

### Pending cases

- January screening covered 26 saved core records: 21 are not listed on Cardiff's current January catalogue; 2 have title/route mismatches; 2 have route/duration mismatches; and C_UK019_50 is an exact MSc Data Science and Analytics route with conflicting start dates (14 January on the course page and 25 January on the January index). Recheck only if a later cohort is published.
- Seven new January 2027 routes, C_UK019_201–207, are excluded for now under the user's close-deadline decision. Keep their prepared package preview-only and do not run the importer.
- No course-specific future-cohort tuition, scholarship deduction/net tuition, or per-course deposit application is verified. Do not reuse the flat seeded scholarship values or unverified fee rows.
- Resolve the research CSV title differences and the MPhil/MRes/MSc Research Methods classification questions.

Detailed records: `data/universities/uk/cardiff_university/uk019_218_review_batch1_20261209.json` and `uk019_218_course_review_ledger_20261209.csv`. Pending handoff: `data/universities/uk/cardiff_university/cardiff_university_pending_handoff_20261209.json`. Official reference: https://www.cardiff.ac.uk/study/postgraduate/taught/postgraduate-january-start-courses.
<!-- university-audit:UK019:pending:end -->


<!-- university-audit:UK020:initial-review:start -->
## UK — City St George’s, University of London (UK020): initial review in progress; 33-route deadline first pass complete, 9 December 2026

The initial snapshot contains 200 core records, 13 research records, 400 core seed-fee rows and 26 research seed-fee rows. Of the core rows, 160 start in September 2026, 7 in October 2026 and 33 in January 2027. The stored 2026 starts are past. All 33 January records remain held from import pending exact route, intake, fee and case review.

The deadline review screened every January record against the user’s **9 December 2026–10 January 2027 inclusive** exclusion window. It found zero confirmed course application deadlines and zero confirmed student-registration deadlines inside that window. Three confirmed January LLM routes (`C_UK020_148`, `C_UK020_187`, `C_UK020_197`) have a 4 January 2027 CAS issuance cutoff, which is a separate visa-document deadline and does not establish an application or registration cutoff. Two separate Genomic Medicine module deadlines are inferred as 13 and 27 December from the one-month-before policy; neither applies to the saved full MSc record.

Other dated findings: MSc Occupational Therapy and MSc Physiotherapy publish August 2027 starts, with a UCAS date of 13 January (outside the window); online Global MBA has a final application date of 17 January (outside the window), while its stored January start is wrong and the listed August 2026 registration instalment is past. Most postgraduate application deadlines are rolling/capacity-based; registration invitations are normally issued 4–6 weeks before course start, not as a fixed deadline. Remaining unmatched or changed routes stay pending.

Follow-up disposition for the other records: Global Finance Online (`C_UK020_132`) is February 2027 with rolling applications and registration at least five days before induction (exact induction date not stated); Charity Marketing and NGO Management (`C_UK020_75`, `C_UK020_129`) are October 2027 new-entry courses; the Genomic Medicine MSc (`C_UK020_164`) is September 2027, while two separate standalone modules have inferred application cutoffs 13 and 27 December 2026. Medical Ethics and Clinical Neuroscience Practice show September 2027; Heart Failure is closed/redeveloping; Global Health, Law Conversion and several legacy course titles remain unconfirmed or mismatched. See `uk020_january_routes_followup_disposition_review_20261209.md`. Second pass on four priority cases: the Master of Laws, Maritime Law LLM and Public International Law and Human Rights LLM have January 2027 entries and a 4 January CAS issuance cutoff, but no fixed course application or registration cutoff was found; CAS is a separate visa deadline. Advanced Clinical Practice is listed for January but its page currently says applications are not open; its apprenticeship pathway requires at least 8 weeks, and the stored Musculoskeletal/one-year description does not match the general 3-year part-time course. All remain unauthorized for import. No database writes/imports, fee updates, scholarship deductions or deposit values were applied. Seed values remain unverified. Cardiff UK019 remains pending with outstanding cases; UK020 is the active university.

Details: `data/universities/uk/city_st_georges/uk020_initial_review_20261209.md`, `uk020_initial_review_20261209.json`, `uk020_january_routes_deadline_review_20261209.md`, `uk020_january_routes_deadline_review_20261209.json`, and `uk020_january_routes_first_pass_20261209.csv`.
<!-- university-audit:UK020:initial-review:end -->
