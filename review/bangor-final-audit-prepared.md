# Prepared Bangor final audit

This review is based on user-confirmed results, not a fresh database query. Run the supplied management command to produce the canonical audit and update the existing register.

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
