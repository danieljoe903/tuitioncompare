# UK001–UK020 automatic refresh status

University-local course, tuition, deposit, and scholarship adapters are present
for UK001–UK020. The Monday scheduler currently runs UK001–UK013 and
UK015–UK020. UK014 (Bournemouth) is temporarily paused because the latest
review could not fetch its 48 official source URLs (HTTP 403); no database
changes were made. Its adapter remains available for manual review. Each
university adapter lives in its existing folder under `app/scraping/uk/`.

## Scholarship update behavior

Every university folder has `scholarship_refresh_adapter.py` pointing to the
university's official scholarship/funding pages. The weekly task fetches the
requested scholarship year, normalizes named tuition awards, saves offer
provenance, validates eligibility rules, and records a refresh audit.

Straightforward awards can update automatically:

- A plainly published automatic fixed award for all international students in
a specific study level updates each matching International tuition row and its
net fee.
- Conditional and competitive awards are saved as year-specific rules and
calculated against the applicant's answers. Published maxima remain estimates.
- Different published eligibility tiers are supported as separate rule amounts;
no default tier is applied if the applicant has not supplied the required fact.

A source that changes its amount or eligibility will be re-read on the next
weekly run. The rule and, where universally guaranteed, linked tuition
scholarship amount are updated from the new official content. Unmapped country,
grade, course, stacking, or amount conditions are marked pending and do not
produce a guessed deduction. The report identifies pending offers by
university. Thus all adapters run automatically, while offers whose published
terms cannot be mapped safely remain pending rather than being counted as
confirmed updates.

Run scholarship refresh by itself with:

```text
python manage.py update_uk_scholarships
```

Use `--university-ids UK001,UK002` to restrict it. The combined UK course/fee
refresh also calls the scholarship adapters. PythonAnywhere deployment should
schedule the Django command with a PythonAnywhere Scheduled Task; the Windows
Task Scheduler installer is for local development only.

## Pending scholarship cases from the 2026-12-18 report

The report contained 56 entries, including repeated UK002 anchor variants.
The shared crawler now removes fragments and deduplicates by award name and
level, so those variants will no longer inflate the next report. Temporary
connection/server errors are retried, and failure of one official link no
longer prevents the adapter from parsing its other successful pages. Text-based
official PDFs are now supported.

| University | Case from the report | Current handling |
|---|---|---|
| UK001 | DNS failure and remote reset | Retries; direct award pages added. Still pending if the official host stays unreachable. |
| UK002 | Global Citizens 2027/28 was previously pending because the generic parser could not split its mixed-level award table; AberGrad, Caru, Family, historic, and competitive awards still need custom mapping or year confirmation | The university-local adapter maps Global Citizens 2027/28 UG/PG subject tiers and its published new-student, international-fee, offer, academic, application-deadline, funding, and route-exclusion conditions. Course subject/level must map from the saved route; unknowns remain pending. The shared parser rewrites legacy `/features/` aliases. AberGrad, Caru, and Family stay pending until their prior-study/family conditions and complete stacking rules can be represented; historical/competitive awards stay pending. |
| UK003 | Connection resets for both fee years | Retries; direct international award pages added. |
| UK004 | 2026/27 scholarship information not confirmed | Remains pending until an official year-specific offer is available. |
| UK005 | 2027/28 connection reset | Retries against the official AUB scholarship pages. |
| UK006 | No clear 2027/28 amount/level | The 2026/27 official finance page is an additional source; 2027/28 remains pending until published. |
| UK007 | Official scholarship index returned HTTP 403 | Direct UG and PG award pages were added. Any page still returning 403 remains pending; no block bypass is attempted. |
| UK008 | DNS failure on the former scholarship path | Current official international scholarship path added; retries temporary DNS failures. |
| UK009 | DNS failures on scholarship detail pages | Retries; failed links no longer abort other pages. |
| UK010 | Connection resets; future-year discounts may be unconfirmed | Updated to the current official international finance page; unpublished discounts remain pending. |
| UK011 | DNS failures on older Birkbeck paths | Current official international finance page added; country-specific/competitive awards remain pending if conditions are not mapped. |
| UK012 | DNS failure | Retries the official UG/PG scholarship pages. |
| UK013 | Official scholarship page returned HTTP 403 | The general international page is an added fallback. A persistent 403 remains pending. |
| UK014 | Bournemouth review returned HTTP 403 for official sources | Excluded from the scheduled run for now. No writes were made. Re-enable only after course and application sources can be revalidated. |
| UK015 | A discovered official link returned 404 | The adapter now skips the failed link and continues with other official scholarship pages. |
| UK016 | Official site connection timeouts | Scholarship-specific official URLs replace the generic homepage; retries temporary timeouts. |
| UK017 | No verified tuition-source year | Remains pending until tuition provenance supplies an academic year. |
| UK018 | DNS failure and linked PDF unsupported | Text-extractable official PDFs are now supported; DNS failures still require the Cardiff Met host to respond. |
| UK019 | No verified tuition-source year | Remains pending until tuition provenance supplies an academic year. |
| UK020 | DNS failure on funding pages | Direct official City and Bayes funding pages added; retries temporary DNS failures. |

This repair does not turn unknown scholarship terms into deductions. The next
run should distinguish pages now recovered from cases still pending due to
official access restrictions, missing academic-year evidence, or unmapped award
conditions.


## Next phase after scholarship reconciliation

Once the scholarship refresh is complete, the UK tuition comparison page will be
scoped to universities and records with verified scraped tuition evidence.
Universities without completed scraping and records whose refresh results are
pending will not be presented as verified tuition offers; pending details remain
in `logs/uk-database-refresh/` for later review.
