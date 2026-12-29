# UK scholarship refresh rules

Each adapter stays beside its university scraper at
`app/scraping/uk/<university>/scholarship_refresh_adapter.py` and exposes
`refresh(*, academic_year)`. All twenty UK university adapters use the shared
fetcher and guarded database writer.

The extractor stores year-specific scholarship records and provenance only
when a named award has a clear tuition-award amount and level. It verifies a
calculation rule only when the official page also establishes the academic year,
award period, and supported eligibility conditions. It maps only explicit facts
such as fee status, new-entrant status, full-time study, and self-funding.
Country lists, grades, exclusions, ambiguous amounts, and unsupported
conditions remain pending unless a university-local adapter maps them to exact
course/profile facts; they are never saved as fake awards or zero-value
scholarship rows. Generic headings such as “Eligibility” or
“Scholarship amount” are not treated as named awards.

## Amount and eligibility rules

A simple rule uses `kind`, `value`, and `conditions`. Rules may instead include
`amount_tiers`, where each tier contains its own `kind`, `value`, and exact
`conditions`. Only one tier may match a student's saved answers. Missing answers
remain unknown; the calculator does not select a default tier. Tier values may
be fixed, fixed maxima, or percentages of original tuition. Rules may use
`compatible_names` for symmetric compatibility with another named award when
the official terms explicitly permit stacking; otherwise the awards remain
exclusive. A verified `max_combined_percentage` can cap the combined selected
awards against original tuition when an official rule sets a combined-award
limit.

Competitive or conditional awards are calculated for the applicant using the
profile-aware scholarship calculator. A maximum remains an estimate. The
Scholarships API exposes the academic year, whether the rule is verified, the
published tiers, questions, and source URL so the scholarship page can present
the current status.

## Tuition table writes

The shared `Tuition.scholarship` value is updated only when the source says an
award is automatic, fixed, first-year/annual, and applies to all international
students in that study level. The extractor enumerates matching course and
International tuition rows, and the writer checks the exact course, fee status,
currency, amount, and source link before saving. `net_tuition_fee` then follows
the model's tuition-minus-scholarship calculation.

Conditional, competitive, capped, country-specific, applicant-specific, and
multi-tier awards do not get written as one universal tuition deduction. Their
rules are stored for profile-aware calculation. If any eligibility, amount,
fee period, year, or scope is unclear, that award is reported pending and no
new deduction is invented. A missing award on a refreshed page is not treated
as withdrawal; only explicit withdrawal evidence can clear a linked deduction.

## Snapshot contract

An adapter returns an `offers_confirmed` snapshot with schema version 1,
university ID, requested academic year, official source URL, SHA-256 of fetched
content, and normalized offers. Unresolved named awards may be returned in
`pending_offers`; they appear in the run report and do not create a Scholarship
row. A complete rule includes `benefit: "tuition"`, kind/value/currency,
matching academic year and non-empty study years, supported conditions, award
status, stacking policy, `fee_basis_confirmed: true`, and `evidence_complete: true`.

The shared page adapter strips URL fragments before crawling, retries transient
connection/server failures, and records failed official pages as `pending_sources`
when another valid page for the requested year is available. It can extract
text from official PDFs when the PDF contains selectable text. A failed or
unreadable source never confirms a zero award or withdrawal.

`no_offers_confirmed` is valid only when the official source explicitly confirms
no applicable offer for the requested year. A missing page or empty scrape is
pending, never zero.

## Aberystwyth 2027/28 mappings

UK002 maps the 2027/28 Global Citizens tables into separate UG and PG awards.
The tier selection uses the official level/subject categories plus course facts
from the saved Aberystwyth course record. Eligibility requires the existing
profile answers for new entrant, offer received, academic requirements, the
1 August application deadline, and external funding, as well as a known eligible
course route. Unknown subject or mode values do not match a tier. The award is
profile-calculated and never written as a universal Tuition deduction.

The 2027/28 Aber Grad Global Scholarship is mapped as an automatic £2,000 annual
postgraduate tuition discount for eligible Aberystwyth 2027 graduates with at
least a 2:2, who meet the 31 July application deadline, have an eligible course,
and have no external scholarship/sponsorship. The profile asks about the
graduate year and grade; course facts determine level and delivery eligibility.
When combined with Global Citizens, the two awards are capped at 50% of original
Masters tuition as published. Neither award requires a separate award letter for
the published automatic assessment. Application-based Caru Aber and Family
awards, historical competitions, and unclear awards remain outside guaranteed
net-fee calculations pending applicant award confirmation or current-year terms.

The 2027/28 Aber Grad Global Scholarship is mapped as an automatic £2,000 annual
postgraduate tuition discount for eligible Aberystwyth 2027 graduates with at
least a 2:2, who meet the 31 July application deadline, have an eligible course,
and have no external scholarship/sponsorship. The profile asks about the
graduate year and grade; course facts determine level and delivery eligibility.
When combined with Global Citizens, the two awards are capped at 50% of original
Masters tuition as published. Neither award requires a separate award letter for
the published automatic assessment. Application-based Caru Aber and Family
awards, historical competitions, and unclear awards remain outside guaranteed
net-fee calculations pending applicant award confirmation or current-year terms.
