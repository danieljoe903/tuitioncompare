# Bangor: 58-course bulk investigation v2

Status: **in progress**. This is not a final university handoff.

Reviewed all 58 retained records against the supplied project snapshot and captured 87 current public URLs. Source capture and supported mappings are separate: HTTP 200 does not establish exact award, current intake or applicable tuition. No database was connected here.

## Supported changes in this package

| Group | Courses | Change |
|---|---:|---|
| Already-reviewed September 2027 undergraduate routes | 15 | Replace generic website with exact course URL matched by catalogue UCAS code and qualification |
| English Literature, History, Politics, Sociology | 4 | Exact BA code, three-year full-time route and September 2027 intake; canonical course URL |
| Broadband and Optical Communications; Nanotechnology and Microfabrication | 2 | January 2027 intake and exact MSc URL; one-year full-time route evidence |
| Ocean Sciences PhD; Law PhD | 2 | Exact PhD course URL; variable start/duration not changed |
| **Total** | **23** | **Course details only** |

## Fee and policy position

No additional safe international fee proposal was established. The baseline remains 20 verified annual fees, all 2026/27; 58 fee reviews; one international restriction; one retired duplicate. Successful application of these course-detail proposals does not increase the verified-fee count.

The central international fee table does not supply applicable September 2027 international UG fees. UCAS course listings also label 2027/28 international pricing as being finalised. The 2027/28 Fee Limit Statement concerns regulated home fees. Neither old international values nor home prices are substituted.

Broadband remains a fee-band classification question. Nanotechnology remains a conflict between January recruitment and N/A in the January fee column. Their supported intake changes do not authorise a fee or scholarship scope.

Research fee schedules can be retained as conditional evidence, but exact stored award, mode/start and fee-year applicability must be reconciled. This package does not invent an intake or replace an MRes with an MARes/MMusRes/MScRes. Law and Ocean Sciences exact PhD URLs are supported; their variable route data remains preserved.

Canonical ABA remains active; no duplicate or restriction is changed. The 20 verified courses and their three duration follow-ups are outside this mutation scope.

## Scholarship and comparison flow

Preserve saved university messages, eligibility questions, answer keys and conditions. Connect collection/saving on the scholarship page after UK scraping. Applicable saved eligibility and confirmed awards feed the calculation API; compare_tuition displays net tuition. This package changes no frontend, rule scope, award value, tuition amount or deposit policy.

## Source handling and verification

Public HTML/text captures and SHA-256 metadata for all 87 URLs are included under bulk_details_v2_evidence. The importer re-fetches the sources needed for the 23 proposals and checks exact facts before preview/apply. A source failure blocks the batch. Repeat preview excludes volatile capture hashes from business-change detection while retaining new capture evidence in each run report.

The integration script only adds recognition of applied detail metadata to the existing read-only reconciliation. Original reasons remain retained as history. The four undergraduate route/intake cases become fee-only pending cases only after their stored fields and applied metadata match. All 58 fee reviews remain open.

## Local verification performed

All 23 proposal source-check sets passed against current captures. Checked plan idempotence, rejection of unaccepted/mismatched applied metadata, protection against money-field proposals, rejection of wrong intake evidence, no intersection with the 20 verified-course IDs, syntax, and integration patch repeat behaviour. The uploaded application was not connected to its live database; run the existing 140-scenario regression locally.

## Per-course review

### C_BAN008_01 — BA (Hons) Business and Management (Top-up)

Retained reason: Separate Business and Management Top-up award not established by a standard degree plus general advanced-entry guidance. Confirm exact route and international fee; original export lacked an INTL tuition row. International tuition row count: 0.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/n200-business-management-bsc-hons

Fee status: pending.

### C_BAN008_RES_01 — MRes Psychology

Retained reason: MRes Psychology: exact recruiting award/route not established by a broad Psychology research page. No fixed new intake or fee year selected; no scholarship amount inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/study/postgraduate-research/psychology

Fee status: pending.

### C_BAN008_RES_02 — MRes Marine Biology

Retained reason: MRes Marine Biology: related Ocean Sciences MScRes is a different title/award; no automatic substitution. No fixed new intake or fee year selected; no scholarship amount inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/ocean-sciences-mscres

Fee status: pending.

### C_BAN008_RES_03 — MRes Education

Retained reason: MRes Education: MPhil/PhD evidence does not establish exact MRes route. No fixed new intake or fee year selected; no scholarship amount inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/education-mphil

Fee status: pending.

### C_BAN008_RES_04 — MRes Social Policy

Retained reason: MRes Social Policy: related broader MARes is not proof of this exact MRes award. No fixed new intake or fee year selected; no scholarship amount inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/criminology-criminal-justice-social-policy-social-sciences-mares

Fee status: pending.

### C_BAN008_RES_05 — MRes Sport and Exercise Science

Retained reason: MRes Sport and Exercise Science: confirm exact mode/start and whether published research fee band covers this MRes; retain individual duration evidence. No fixed new intake or fee year selected; no scholarship amount inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/sport-and-exercise-sciences-mres

Fee status: pending.

### C_BAN008_RES_06 — MPhil (Research) Business

Retained reason: Business MPhil: subject page supports MPhil study but exact programme mapping, route, agreed start and mode remain unconfirmed. Retain typical two-year full-time/three-year part-time guidance. No fixed new intake or fee year selected; no scholarship amount inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/study/postgraduate-research/business-management-and-marketing

Fee status: pending.

### C_BAN008_RES_07 — MScRes Biological Sciences

Retained reason: MScRes Biological Sciences accepted award/title and URL correction audited. Stored MRES grouping unchanged; exact mode, start and research fee applicability remain pending. No fixed new intake or fee year selected; no scholarship amount inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/biological-sciences-mscres

Fee status: pending.

### C_BAN008_RES_08 — MRes Music

Retained reason: MRes Music: MARes versus MMusRes award scope unresolved; no automatic replacement. No fixed new intake or fee year selected; no scholarship amount inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/music-mphil-mphil
- https://www.bangor.ac.uk/courses/postgraduate-research/music-mmus-by-research-mmusres

Fee status: pending.

### C_BAN008_RES_09 — MRes Welsh / Cymraeg

Retained reason: MRes Welsh/Cymraeg: exact MRes award not established by MPhil/PhD evidence. No fixed new intake or fee year selected; no scholarship amount inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/study/postgraduate-research/welsh-and-celtic-studies

Fee status: pending.

### C_UK008_01 — BSc (Hons) Accounting and Finance

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?term=accounting+and+finance
- https://www.bangor.ac.uk/courses/undergraduate/nn4h-accounting-and-finance-bsc-hons

Fee status: pending.

### C_UK008_02 — BSc (Hons) Business Management

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?term=Business+Management
- https://www.bangor.ac.uk/courses/undergraduate/n200-business-management-bsc-hons

Fee status: pending.

### C_UK008_03 — BSc (Hons) Computer Science

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=computer
- https://www.bangor.ac.uk/courses/undergraduate/g400-computer-science-bsc-hons

Fee status: pending.

### C_UK008_04 — LLB (Hons) Law

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?level_of_study=All&term=law
- https://www.bangor.ac.uk/courses/undergraduate/m100-law-llb-hons

Fee status: pending.

### C_UK008_05 — BSc (Hons) Psychology

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?level_of_study=All&term=psychology
- https://www.bangor.ac.uk/courses/undergraduate/c800-psychology-bsc-hons

Fee status: pending.

### C_UK008_06 — BSc (Hons) Marine Biology

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=marine+biology
- https://www.bangor.ac.uk/courses/undergraduate/c167-marine-biology-msci

Fee status: pending.

### C_UK008_07 — BSc (Hons) Zoology with Herpetology

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?term=zoology
- https://www.bangor.ac.uk/courses/undergraduate/c304-zoology-with-herpetology-bsc-hons

Fee status: pending.

### C_UK008_08 — BSc (Hons) Environmental Science

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=environmental
- https://www.bangor.ac.uk/courses/undergraduate/f900-environmental-science-bsc-hons

Fee status: pending.

### C_UK008_09 — BSc (Hons) Marketing

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?term=marketing
- https://www.bangor.ac.uk/courses/undergraduate/n501-marketing-bsc-hons

Fee status: pending.

### C_UK008_10 — BA (Hons) Criminology and Criminal Justice

Retained reason: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/m930-criminology-and-criminal-justice-ba-hons

Fee status: pending.

### C_UK008_11 — BA (Hons) English Literature

Retained reason: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.

Current outcome: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/8h25-english-literature-ba-hons
- https://www.ucas.com/explore/courses/75e3e05f-34a5-8d23-cb5f-022db0c55eba/course?studyYear=2027

Fee status: pending.

### C_UK008_12 — BA (Hons) History

Retained reason: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.

Current outcome: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/v100-history-ba-hons
- https://www.ucas.com/explore/courses/7bb64cc6-8f3d-fb59-c4d7-a994a0440ec7/history?studyYear=2027

Fee status: pending.

### C_UK008_14 — MBA International Business

Retained reason: Separate stored September MBA record: verify exact course/intake and applicable fee. Do not copy the reviewed January MBA record or retire it as a duplicate without evidence.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/international-business-mba

Fee status: pending.

### C_UK008_15 — MSc Data Science

Retained reason: Stored MSc Data Science is not automatically the already-reviewed MSc Advanced Data Science. Confirm exact award/route and current intake.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/health-science-phd
- https://www.bangor.ac.uk/courses?term=data+science

Fee status: pending.

### C_UK008_16 — MSc Applied Behaviour Analysis

Retained reason: Active canonical Applied Behaviour Analysis course. Duplicate C_UK008_56 retired; canonical current recruiting intake, mode-specific duration and applicable international fee remain unverified.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/applied-behaviour-analysis-msc

Fee status: pending.

### C_UK008_17 — MSc Environmental Forestry

Retained reason: Campus Environmental Forestry URL corrected and audited. Confirm current intake, mode and international fee; do not use the separate distance-learning price.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/environmental-forestry-msc

Fee status: pending.

### C_UK008_19 — Master of Public Health (MPH)

Retained reason: Exact Master of Public Health (MPH) award not established. MSc Public Health and Health Promotion is a different award and not an automatic replacement.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/doctorate-in-public-health-dhealthcare

Fee status: pending.

### C_UK008_20 — MA Education Studies

Retained reason: Education Studies full-time URL corrected. Confirm intended 12-month route and current intake/fee; keep the 15-month placement route and its fee separate.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/education-studies-full-time-ma

Fee status: pending.

### C_UK008_21 — MA Creative Writing

Retained reason: Separate English and Welsh MA Creative Writing routes exist. Confirm teaching language and upcoming recruiting intake; reviewed headings show 2026 entry. No 2027 fee inferred.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/w801-creative-writing-ba-hons
- https://www.bangor.ac.uk/courses/postgraduate-taught/creative-writing-english-medium-ma
- https://www.bangor.ac.uk/courses/postgraduate-taught/creative-writing-welsh-medium-ma

Fee status: pending.

### C_UK008_22 — MSc Marine Biology

Retained reason: Exact Marine Biology MSc URL corrected and audited. Old September 2026 heading does not confirm an upcoming intake or applicable fee.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/marine-biology-msc
- https://www.bangor.ac.uk/courses/undergraduate/c167-marine-biology-msci

Fee status: pending.

### C_UK008_28 — BSc (Hons) Business Management (with Foundation Year)

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?term=Business+Management
- https://www.bangor.ac.uk/courses/undergraduate/n20f-business-management-with-foundation-year-bsc-hons

Fee status: pending.

### C_UK008_29 — BSc (Hons) Computer Science (with Foundation Year)

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=computer
- https://www.bangor.ac.uk/courses/undergraduate/g40f-computer-science-with-foundation-year-bsc-hons

Fee status: pending.

### C_UK008_30 — BSc (Hons) Marine Biology & Oceanography

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?level_of_study=wt_undergraduate_programme&term=biology
- https://www.bangor.ac.uk/courses/undergraduate/cf17-marine-biology-and-oceanography-bsc-hons

Fee status: pending.

### C_UK008_31 — BSc (Hons) Zoology with Animal Behaviour

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?term=zoology
- https://www.bangor.ac.uk/courses/undergraduate/c302-zoology-with-animal-behaviour-mzool

Fee status: pending.

### C_UK008_32 — BSc (Hons) Sport and Exercise Science

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?term=sport
- https://www.bangor.ac.uk/courses/undergraduate/c616-sport-and-exercise-science-bsc-hons

Fee status: pending.

### C_UK008_33 — BSc (Hons) Healthcare Science

Retained reason: Generic Healthcare Science record does not identify a confirmed specialist award/route. Confirm speciality and recruiting intake before assigning fees.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/health-science-phd
- https://www.bangor.ac.uk/courses?term=healthcare

Fee status: pending.

### C_UK008_34 — BSc (Hons) Physical Geography

Retained reason: Physical Geography and combined Physical Geography/Oceanography are different titles. No replacement accepted; exact stored award/current route remains pending.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/f734-physical-oceanography-msci
- https://www.bangor.ac.uk/courses?term=physical+geography

Fee status: pending.

### C_UK008_35 — BSc (Hons) Forestry

Retained reason: September 2027 route details reviewed; applicable 2027/28 international tuition remains unconfirmed. Course-detail updates do not complete the fee review. Do not carry forward September 2026 prices.

Current outcome: Exact catalogue UCAS code and award support canonical course URL. Existing 2027 year/code/duration retained; 2027/28 tuition remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses?term=forestry
- https://www.bangor.ac.uk/courses/undergraduate/d500-forestry-bsc-hons

Fee status: pending.

### C_UK008_41 — MSc Broadband and Optical Communications

Retained reason: Broadband and Optical Communications appears on January list, but computing and Electronic Engineering bands differ (GBP 20,500 versus GBP 22,500 in reviewed evidence). Confirm exact intake and applicable band.

Current outcome: January 2027 recruitment and one-year full-time route supported. Subject fee-band conflict remains unresolved; no fee or scholarship/deposit scope proposed.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/broadband-and-optical-communications-msc

Fee status: pending.

### C_UK008_42 — MSc Clinical and Health Psychology

Retained reason: Clinical and Health Psychology exact MSc found; course advertises September 2026. Confirm upcoming intake and chosen mode before assigning its fee.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/clinical-and-health-psychology-msc

Fee status: pending.

### C_UK008_43 — MSc Cognitive Neuroscience

Retained reason: Exact MSc Cognitive Neuroscience route/intake not established. Do not replace automatically with related neuroscience awards.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/study/postgraduate/neuroscience

Fee status: pending.

### C_UK008_44 — MSc Environmental Management

Retained reason: Stored MSc Environmental Management differs from Environmental and Business Management MSc and Environmental Management MBA. Exact award/accepted replacement remains pending.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/environmental-management-mba
- https://www.bangor.ac.uk/courses/postgraduate-taught/environmental-and-business-management-msc

Fee status: pending.

### C_UK008_47 — LLM International Criminal Law and Human Rights

Retained reason: International Criminal Law and Human Rights record remains active. Shared candidate with C_UK008_18 does not prove duplicate identity; no retirement approved.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/international-law-and-human-rights

Fee status: pending.

### C_UK008_51 — BA (Hons) Linguistics

Retained reason: Stored BA Linguistics differs from related combined awards. Exact award and forthcoming intake require confirmation.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/linguistics-phd
- https://www.bangor.ac.uk/courses?term=linguistics

Fee status: pending.

### C_UK008_52 — BMus (Hons) Music

Retained reason: Exact BMus Music W302 URL/code corrected, not BA Music W300. Confirm current intake and mode-specific duration/fee.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/w302-music-bmus-hons
- https://www.bangor.ac.uk/courses/undergraduate/w300-music-ba-hons

Fee status: pending.

### C_UK008_53 — BA (Hons) Drama, Theatre and Performance

Retained reason: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses?term=drama

Fee status: pending.

### C_UK008_54 — BA (Hons) Politics

Retained reason: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.

Current outcome: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/l200-politics-ba-hons
- https://www.ucas.com/explore/courses/0bd0b0fd-fbe1-4a71-9bf5-f0add4a94f99/politics?studyYear=2027

Fee status: pending.

### C_UK008_55 — BA (Hons) Sociology

Retained reason: Exact forthcoming undergraduate award/route and recruiting intake still need confirmation before assigning its international fee.

Current outcome: UCAS confirms exact full-time 3-year BA route, code and 20 September 2027 start. International tuition for 2027/28 remains pending.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/l300-sociology-ba-hons
- https://www.ucas.com/explore/courses/aa08f01f-cae7-931a-9cc3-3bdfe540b7db/sociology?studyYear=2027

Fee status: pending.

### C_UK008_57 — MSc Medical Molecular Biology with Genetics

Retained reason: MSc Medical Molecular Biology with Genetics: official September 2027 one-year full-time route supported. GBP 26,000 including GBP 5,000 bench fee belongs to September 2026 only. Obtain 2027/28 fee; do not add bench fee twice.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/medical-molecular-biology-with-genetics

Fee status: pending.

### C_UK008_58 — MSc Genomics and Precision Medicine

Retained reason: Former Genomics and Precision Medicine URL returned broader Medical Sciences page. Confirm exact current recruiting route, mode, duration and intake. A redirect or historical fee table proves neither closure nor availability.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/study/postgraduate/medical-sciences

Fee status: pending.

### C_UK008_59 — MA Music Education

Retained reason: Exact Music Education MA shows September 2026; GBP 22,500 relates to 2026/27. Confirm next recruiting intake and mode-specific duration/fee.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/music-education-ma

Fee status: pending.

### C_UK008_60 — MA Translation Studies

Retained reason: Translation Studies has historical course/fee evidence, but exact forthcoming taught route/intake not established. Redirect or capture failure is not closure proof; do not substitute a research award.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/translation-studies-phd
- https://www.bangor.ac.uk/study/postgraduate/translation-studies

Fee status: pending.

### C_UK008_61 — MA Philosophy and Religion

Retained reason: Exact Philosophy and Religion MA recruiting route not established. Related PhD evidence does not confirm this taught award.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/philosophy-and-religion-phd
- https://www.bangor.ac.uk/study/postgraduate-research/philosophy-and-religion

Fee status: pending.

### C_UK008_63 — PhD Agriculture

Retained reason: Agriculture PhD exact URL corrected and audited. Preserve published duration range and full/part-time wording; exact start/mode and fee-band applicability still pending.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/agriculture-phd

Fee status: pending.

### C_UK008_64 — PhD Ocean Sciences

Retained reason: Ocean Sciences PhD: published GBP 24,500 research band includes the stated GBP 2,000 bench fee. Confirm exact start/mode/year and route applicability; do not add bench fee again.

Current outcome: Exact PhD URL supported. Variable start/mode and duration evidence retained; no new fixed start, duration or verified fee selected.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-research/ocean-sciences-mscres
- https://www.bangor.ac.uk/courses/postgraduate-research/ocean-sciences-phd

Fee status: pending.

### C_UK008_65 — PhD Law

Retained reason: Law PhD: GBP 18,500 annual research-band candidates reviewed for both years. Variable start and duration require agreed exact start/mode before selecting a fee year.

Current outcome: Exact PhD URL supported. Variable start/mode and duration evidence retained; no new fixed start, duration or verified fee selected.

Sources inspected:
- https://www.bangor.ac.uk/courses/undergraduate/m100-law-llb-hons
- https://www.bangor.ac.uk/courses/postgraduate-research/law-phd

Fee status: pending.

### C_UK008_68 — PGCE Primary (with QTS)

Retained reason: PGCE Primary with QTS generic stored record: confirm English versus Welsh route, exact code and upcoming intake. Preserve saved dedicated PGCE follow-up for final handoff.

Current outcome: Current source capture did not establish an additional safe exact-route correction; retained evidence reason remains open.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/pgce-primary-with-qts-3-11-english-medium
- https://www.bangor.ac.uk/courses/postgraduate-taught/pgce-primary-with-qts-3-11-welsh-medium-tar

Fee status: pending.

### C_UK008_70 — MSc Nanotechnology and Microfabrication

Retained reason: Nanotechnology and Microfabrication is named on January list, but January fee cell is N/A in reviewed evidence. Confirm actual international fee and exact intake; do not infer fee from September.

Current outcome: January 2027 recruitment and one-year full-time route supported. Subject fee-band conflict remains unresolved; no fee or scholarship/deposit scope proposed.

Sources inspected:
- https://www.bangor.ac.uk/courses/postgraduate-taught/nanotechnology-and-microfabrication-msc

Fee status: pending.
