# BIMM UK010 guarded bulk import — 30 October 2026

Status: in progress. No live database has been accessed. 35 supported proposals; 67 retained reviews. The 102-record matching report remains the wider inventory.

| Cohort / school | Proposals | Fee period |
|---|---:|---|
| September 2026, UK BIMM Music Institute | 29 | 2026/27 annual international tuition, GBP15,950 |
| September 2026, MetStudios Brighton | 1 | 2026/27 annual international tuition, GBP15,950 |
| September 2027, UK MetFilm undergraduate | 4 | 2027/28 annual international tuition, GBP15,950 |
| September 2027, MetFilm Manchester MA Screen & Film Production | 1 | Full-time programme fee, GBP16,500; not a recurring annual fee |

The 2026 cohort is historical. Its published fee does not verify a 2027 fee or establish that new applications remain open. Exact September dates differ between some MetFilm pages and UCAS: only month/year is imported.

## Supported proposals

| Record | Stored course / route | Campus | Mode | Year |
|---|---|---|---|---|
| C_UK010_01 | BA (Hons) Music | London | Full-time | 2026/27 |
| C_UK010_02 | BA (Hons) Music Production | London | Full-time | 2026/27 |
| C_UK010_03 | BA (Hons) Music Business Events and Media | London | Full-time | 2026/27 |
| C_UK010_04 | BMus (Hons) Popular Music Performance (Guitar) | London | Full-time | 2026/27 |
| C_UK010_05 | BMus (Hons) Popular Music Performance (Vocals) | London | Full-time | 2026/27 |
| C_UK010_06 | BMus (Hons) Popular Music Performance (Drums) | London | Full-time | 2026/27 |
| C_UK010_07 | BMus (Hons) Popular Music Performance (Bass) | London | Full-time | 2026/27 |
| C_UK010_08 | BMus (Hons) Popular Music Performance (Keyboards) | London | Full-time | 2026/27 |
| C_UK010_09 | BMus (Hons) Songwriting | London | Full-time | 2026/27 |
| C_UK010_10 | BA (Hons) Popular Music Performance & Music Production | London | Full-time | 2026/27 |
| C_UK010_11 | BA (Hons) Songwriting & Music Production | London | Full-time | 2026/27 |
| C_UK010_12 | BMus (Hons) Popular Music Performance & Songwriting | London | Full-time | 2026/27 |
| C_UK010_13 | BA (Hons) Filmmaking | London | Full-time | 2027/28 |
| C_UK010_16 | BA (Hons) Content Media and Film Production | Birmingham | Full-time | 2027/28 |
| C_UK010_18 | MA Popular Music Practice | London | Full-time | 2026/27 |
| C_UK010_19 | MA Music for Film Media and Games | London | Full-time | 2026/27 |
| C_UK010_20 | MA Business for the Creative Industries | London | Full-time | 2026/27 |
| C_UK010_27 | CertHE Music Production | London | Full-time | 2026/27 |
| C_UK010_31 | BA (Hons) Music (Brighton) | Brighton | Full-time | 2026/27 |
| C_UK010_32 | BA (Hons) Music Production (Brighton) | Brighton | Full-time | 2026/27 |
| C_UK010_33 | BA (Hons) Music Business Events and Media (Brighton) | Brighton | Full-time | 2026/27 |
| C_UK010_34 | BA (Hons) Music (Bristol) | Bristol | Full-time | 2026/27 |
| C_UK010_35 | BA (Hons) Music Production (Bristol) | Bristol | Full-time | 2026/27 |
| C_UK010_36 | BA (Hons) Music (Manchester) | Manchester | Full-time | 2026/27 |
| C_UK010_37 | BA (Hons) Music Production (Manchester) | Manchester | Full-time | 2026/27 |
| C_UK010_38 | BA (Hons) Music (Birmingham) | Birmingham | Full-time | 2026/27 |
| C_UK010_39 | BA (Hons) Music Production (Birmingham) | Birmingham | Full-time | 2026/27 |
| C_UK010_43 | BA (Hons) Film Business and Production | London | Full-time | 2027/28 |
| C_UK010_44 | BA (Hons) Games Art and Technology | Brighton | Full-time | 2026/27 |
| C_UK010_45 | BA (Hons) Hair and Make-Up for Screen and Film | Brighton | Full-time | 2027/28 |
| C_UK010_55 | MA Music for Film Media and Games (Brighton) | Brighton | Full-time | 2026/27 |
| C_UK010_56 | MA Music for Film Media and Games (Manchester) | Manchester | Full-time | 2026/27 |
| C_UK010_57 | MA Popular Music Practice (Manchester) | Manchester | Full-time | 2026/27 |
| C_UK010_58 | MA Popular Music Practice (Brighton) | Brighton | Full-time | 2026/27 |
| C_UK010_73 | MA Screen & Film Production (Manchester) | Manchester | Full-time | 2027/28 |

## Funding and deposits

Music 2026: exact conditional regional and early-acceptance scopes are connected; Creative Futures is available only for the selected eligible postgraduate routes with confirmed completed award and tuition period. The 6 August 2026 early-acceptance deadline has already passed: a timely historical acceptance/deposit must be confirmed; late applicants do not receive it. Benefits do not stack.

MetStudios 2026: the GBP2,000 early-acceptance rule is separately connected. The regional policy is an “up to” amount and is retained for further checking; it is not flattened into an automatic GBP6,000 award.

MetFilm Manchester MA 2027: the published GBP1,000 Creative Futures benefit is connected only with qualifying completed award, exact offer and programme-total confirmation. The four MetFilm undergraduate 2027 routes retain scholarship applicability awaiting confirmation. No 2026 early-acceptance deadline is rolled forward.

Music and MetStudios 2026 deposit branches are GBP4,000 self-funded / GBP1,000 government loan or grant-funded. Numeric display requires exact saved offer and deadline confirmation. A personal loan is not government funding. MetFilm 2027 deposit applicability remains unconfirmed. No applicant deposit amount is inferred by the import.

Deposits are credited toward tuition. They are never a second deduction from net tuition. Unknown applicant amounts stay null. An applied deduction requires all saved scholarship-page conditions; importing policy evidence does not confirm an applicant award. Synthetic answers are tests, not independently verified award letters.

## Frontend contract preserved

`compare_tuition`: gross tuition, confirmed matching deduction, net tuition, and confirmed deposit or guidance. No eligibility questions. Annual and programme-total comparisons are separated. Unknown fee rows and legacy unverified discounts/deposits are not exposed as verified values.

Scholarship page: saved questions and answer effects in `scholarship_eligibility_drafts.json`; exact session scope includes course, academic year, currency, mode, intake and comparison period. Actual question UI is deferred until UK reviews are complete. Funding policy data is stored as versioned JSON linked by `TuitionSource.raw_fees`; no legacy Scholarship or ScholarshipRule is silently promoted or deleted.

## Import protections

Preview makes no database writes. Apply checks the complete 102-course identity inventory, original course/tuition snapshot, source ownership and exact source scope. All selected course/fee/source/audit changes share one transaction. Manual drift stops the batch. Duplicate pairs, Ireland/Germany records, EU fees, pending rows and previous universities stay unchanged. Imported INTL rows clear unverified legacy scholarship and numeric deposit; the original values are retained in the audit trail. No migration is required.

Source validation: live HTTP checks run first. HTTP200 with changed facts, a redirect away from the reviewed route, HTTP404 or other failures block affected proposals. `--use-reviewed-source-review` permits only HTTP403 fallback to checksum-pinned, paraphrased official web observations dated 30 October 2026, up to 14 days old. This is explicitly logged as a reviewed-observation fallback, not a cached HTML capture or live revalidation. It does not suppress source errors or turn an unresolved route into an approved one.

## Outstanding 67 records

All prior reasons remain below. Candidates outside this import remain reviewable; this report does not declare their evidence unavailable permanently.

- **C_BIM010_01 — BA (Hons) Creative Music Production (Top-up)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored duration differs from official candidate duration.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_BIM010_02 — BA (Hons) Music Business (Top-up)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored duration differs from official candidate duration.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; International tuition row is missing; any future creation requires guarded review.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_100 — MA Popular Music Practice (Jan Start)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Exact January intake not found; September availability does not verify January.; central_fee_requires_course_cohort_binding

- **C_UK010_14 — BA (Hons) Acting for Stage Screen and Digital Media** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_15 — BA (Hons) Animation** (exact_candidate_not_established)
  Animation has historical official listing but current course URL redirects to catalogue; dated London route and fee not established.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_17 — BA (Hons) Games Design and Development** (campus_or_delivery_mismatch)
  Stored campus/delivery is not listed for this candidate.; Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.

- **C_UK010_21 — MA Learning and Teaching in the Creative Industries** (campus_or_delivery_mismatch)
  Stored campus/delivery is not listed for this candidate.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; central_fee_requires_course_cohort_binding

- **C_UK010_22 — BA (Hons) Musical Theatre** (campus_or_delivery_mismatch)
  Stored campus/delivery is not listed for this candidate.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_23 — BA (Hons) Music (Top-Up)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored duration differs from official candidate duration.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_24 — BA (Hons) Music Production (Top-Up)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored duration differs from official candidate duration.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_25 — BA (Hons) Filmmaking (Top-Up)** (campus_or_delivery_mismatch)
  Stored campus/delivery is not listed for this candidate.; Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Published dated option changes stored intake year; guarded acceptance required before import.

- **C_UK010_26 — CertHE Music** (named_award_or_pathway_pending)
  Official exit award depends on the named pathway; generic CertHE Music is not an exact title match.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; CertHE Music is generic; select the published performance/songwriting/production pathway.; central_fee_requires_course_cohort_binding

- **C_UK010_28 — CertHE Animation** (exact_candidate_not_established)
  No current exact CertHE Animation found. Creative Technologies certificates are different awards.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_29 — BA (Hons) Screen Acting** (official_route_candidate)
  Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Stored duration differs from official candidate duration.; Dated rows say per year while their introduction says prices cover course duration; resolve before net tuition or annual/total conversion.; Published dated option changes stored intake year; guarded acceptance required before import.

- **C_UK010_30 — BA (Hons) Musical Theatre and Dance** (campus_or_delivery_mismatch)
  Stored campus/delivery is not listed for this candidate.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_40 — BA (Hons) Acting for Screen** (campus_or_delivery_mismatch)
  Stored campus/delivery is not listed for this candidate.; Published dated option changes stored intake year; guarded acceptance required before import.

- **C_UK010_41 — BA (Hons) Digital Film Practice (Visual Effects)** (named_award_or_pathway_pending)
  Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Official UCAS guide lists BDVF (VFX) and BDPP (Post Production), but current shared page emphasises Post Production. Confirm named pathway option before using common price.; Published dated option changes stored intake year; guarded acceptance required before import.; BDVF VFX code is listed officially; current shared page emphasises Post Production. Confirm actual dated VFX option.

- **C_UK010_42 — BA (Hons) Digital Film Practice (Post Production)** (named_award_or_pathway_pending)
  Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Official UCAS guide lists BDVF (VFX) and BDPP (Post Production), but current shared page emphasises Post Production. Confirm named pathway option before using common price.; Published dated option changes stored intake year; guarded acceptance required before import.; BDPP Post Production code is listed officially; bind this exact option to shared dated price before import.

- **C_UK010_46 — MA Choreography** (duplicate_candidate_pending)
  Current catalogue labels New for 2027, while a university news post describes September 2026 launch; intake/fee cohort requires resolution.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Potential duplicate pair C_UK010_46, C_UK010_53; compare full identity and links before retiring either.

- **C_UK010_47 — BA (Hons) Music (Berlin)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.; Existing INTL tuition currency is GBP for an overseas-campus record; official candidate pricing uses EUR. No currency conversion or silent replacement approved.

- **C_UK010_48 — BA (Hons) Music Production (Berlin)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.; Existing INTL tuition currency is GBP for an overseas-campus record; official candidate pricing uses EUR. No currency conversion or silent replacement approved.

- **C_UK010_49 — BA (Hons) Music (Dublin)** (named_award_or_pathway_pending)
  Stored duration differs from official candidate duration.; Awarded by TU Dublin; page price has no independently established intake academic year.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Generic BA Music Dublin is not equivalent to four-year TU Dublin Commercial Modern Music.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.; Existing INTL tuition currency is GBP for an overseas-campus record; official candidate pricing uses EUR. No currency conversion or silent replacement approved.

- **C_UK010_50 — MA Professional Performance (Acting)** (duplicate_candidate_pending)
  Current New for 2027 catalogue label conflicts with September 2026 launch news; do not silently assign fee year.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Potential duplicate pair C_UK010_50, C_UK010_52; compare full identity and links before retiring either.

- **C_UK010_51 — BA (Hons) Contemporary Dance (Brighton)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored campus/delivery is not listed for this candidate.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_52 — MA Professional Performance (Acting)** (duplicate_candidate_pending)
  Current New for 2027 catalogue label conflicts with September 2026 launch news; do not silently assign fee year.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Potential duplicate pair C_UK010_50, C_UK010_52; compare full identity and links before retiring either.

- **C_UK010_53 — MA Choreography** (duplicate_candidate_pending)
  Current catalogue labels New for 2027, while a university news post describes September 2026 launch; intake/fee cohort requires resolution.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Potential duplicate pair C_UK010_46, C_UK010_53; compare full identity and links before retiring either.

- **C_UK010_54 — MA Theatre Directing** (official_route_candidate)
  Current New for 2027 catalogue label conflicts with September 2026 launch news; exact cohort pending.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.

- **C_UK010_59 — BA (Hons) Electronic Music Production (Brighton)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_60 — BA (Hons) Electronic Music Production (Bristol)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_61 — BA (Hons) Electronic Music Production (Manchester)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_62 — BMus (Hons) Popular Music Performance (Vocals) (Online)** (duplicate_candidate_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored campus/delivery is not listed for this candidate.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Potential duplicate pair C_UK010_62, C_UK010_99; compare full identity and links before retiring either.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_63 — BA (Hons) Music Business (Online)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored campus/delivery is not listed for this candidate.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_64 — BA (Hons) Songwriting (Online)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored campus/delivery is not listed for this candidate.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_65 — BA (Hons) Music Production (Online)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored campus/delivery is not listed for this candidate.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_66 — BA (Hons) Musical Theatre (Brighton)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_67 — BA (Hons) Musical Theatre (Manchester)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_68 — BA (Hons) Acting for Stage Screen & Digital Media (Brighton)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_69 — BA (Hons) Acting for Stage Screen & Digital Media (Essex)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_70 — BA (Hons) Acting for Stage Screen & Digital Media (Manchester)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_71 — BA (Hons) Performing Arts (Top-Up) (Brighton)** (official_route_candidate)
  Final year entry only; programme page describes three years with final-year top-up route. One-year top-up also corroborated by official international prospectus (turn78search50).; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_72 — BA (Hons) Performing Arts (Top-Up) (Manchester)** (official_route_candidate)
  Final year entry only; programme page describes three years with final-year top-up route. One-year top-up also corroborated by official international prospectus (turn78search50).; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_74 — MA Music and Creative Industries Management (Manchester)** (named_award_or_pathway_pending)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; MA Music and Creative Industries Management is not proven equivalent to MA Business for the Creative Industries.; central_fee_requires_course_cohort_binding

- **C_UK010_75 — MA Music and Creative Industries Management (Brighton)** (named_award_or_pathway_pending)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; MA Music and Creative Industries Management is not proven equivalent to MA Business for the Creative Industries.; central_fee_requires_course_cohort_binding

- **C_UK010_76 — MA Directing** (official_route_candidate)
  Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Published dated option changes stored intake year; guarded acceptance required before import.

- **C_UK010_77 — MA Producing** (official_route_candidate)
  Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Published dated option changes stored intake year; guarded acceptance required before import.

- **C_UK010_78 — MA Cinematography** (official_route_candidate)
  Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Published dated option changes stored intake year; guarded acceptance required before import.

- **C_UK010_79 — MA Documentary and Factual** (campus_or_delivery_mismatch)
  Stored campus/delivery is not listed for this candidate.; Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Published dated option changes stored intake year; guarded acceptance required before import.

- **C_UK010_80 — MA Screen Acting** (official_route_candidate)
  Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Published dated option changes stored intake year; guarded acceptance required before import.

- **C_UK010_81 — MA Screenwriting** (official_route_candidate)
  Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Published dated option changes stored intake year; guarded acceptance required before import.

- **C_UK010_82 — MA Business for the Creative Industries (Performing Arts)** (named_award_or_pathway_pending)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Performing Arts named award pathway must be verified, not inferred from generic MA Business.; central_fee_requires_course_cohort_binding

- **C_UK010_83 — MA Business for the Creative Industries (Video Games)** (named_award_or_pathway_pending)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Video Games named award pathway and London school must be verified.; central_fee_requires_course_cohort_binding

- **C_UK010_84 — BA (Hons) Contemporary Dance (Birmingham)** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_85 — BA (Hons) Theatre Production** (related_candidate_identity_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_86 — CertHE Screen and Film (Berlin)** (official_route_candidate)
  Explicit study-mode confirmation for dated option remains to be obtained; duration alone is not mode proof.; Berlin EUR16,950; Brighton GBP15,950. Do not apply UK currency to Berlin.; Published dated option changes stored intake year; guarded acceptance required before import.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_87 — MA Popular Music Practice (Berlin)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_88 — MA Music for Film Media and Games (Berlin)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_89 — BA (Hons) Popular Music Performance (Guitar) (Berlin)** (named_award_or_pathway_pending)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Stored BA differs from published BMus Popular Music Performance; qualification correction requires explicit route confirmation.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_90 — BA (Hons) Music Business Events and Media (Berlin)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_91 — BA (Hons) Commercial Modern Music (Songwriting) (Dublin)** (official_route_candidate)
  Stored duration differs from official candidate duration.; Awarded by TU Dublin; page price has no independently established intake academic year.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_92 — BA (Hons) Commercial Modern Music (Performance) (Dublin)** (official_route_candidate)
  Stored duration differs from official candidate duration.; Awarded by TU Dublin; page price has no independently established intake academic year.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_93 — BA (Hons) Commercial Modern Music (Production) (Dublin)** (official_route_candidate)
  Stored duration differs from official candidate duration.; Awarded by TU Dublin; page price has no independently established intake academic year.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_94 — Foundation Diploma in Professional Musicianship (Dublin)** (official_route_candidate)
  Instrumental/singing pathway or Songwriting must be selected; nominal credits 60 CATS/30 ECTS, not a full-time BA foundation year.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_95 — Foundation Diploma in Music and Audio Production (Dublin)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_96 — MA Popular Music Practice (Dublin)** (official_route_candidate)
  Fee page not tied to exact intake year/mode; do not apply full-time amount to two-year part-time option.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_97 — MA Creative Music Production (Berlin)** (named_award_or_pathway_pending)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; MA Creative Music Production is not proven equivalent to MA Popular Music Practice production specialism.; Destination country and currency must be scoped independently of the parent UK university before comparison/import.

- **C_UK010_98 — BA (Hons) Musical Theatre (Brighton - Jan Start)** (official_route_candidate)
  Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Exact January intake not found; September availability does not verify January.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

- **C_UK010_99 — BMus (Hons) Popular Music Performance (Vocals) (Online)** (duplicate_candidate_pending)
  Related course only: exact stored qualification/top-up/online route is not established; no fee transfer.; Stored campus/delivery is not listed for this candidate.; Exact course-specific intake year/admissions option not yet established; common calendar is context, not selected-option proof.; Potential duplicate pair C_UK010_62, C_UK010_99; compare full identity and links before retiring either.; No exact matched international fee approved; related-course or legacy amounts cannot substitute.

## Official evidence links

- [Music international fees and conditional funding](https://www.bimm.ac.uk/international/fees-finance/)
- [Music alumni terms](https://www.bimm.ac.uk/fees-finance/)
- [UCAS BIMM 2026 course directory](https://www.ucas.com/explore/unis/5871db48/bimm-university/courses?studyYear=2026)
- [MetStudios course](https://www.metstudios.ac.uk/courses/undergraduate/ba-games-art-and-technology/)
- [MetStudios funding](https://www.metstudios.ac.uk/international/fees-finance/)
- [MetFilm Manchester MA and funding](https://www.metfilmschool.ac.uk/courses/postgraduate/ma-screen-film-production/)

Per-record official course, cohort and fee links are in `bulk_import_plan.json`; reviewed source observations and checksums are in `reviewed_sources.json`.
