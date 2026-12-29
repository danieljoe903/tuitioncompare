"""Ten exact option proposals. Read-only; no importer or comparison activation."""
import copy
import hashlib
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from app.scraping.uk.brunel import remaining65 as R, owned41 as O, september41 as E

REL = 'data/universities/uk/brunel/guarded10'
PLAN_SHA = '2dce3842de4ee6d23e7dc55568064054c8704400aa6ba6ab3a48180c80874c02'
IDS = R.CANDIDATE_IDS
ALLOWED_CHANGES = {'start_year', 'start_month', 'intake_months', 'course_url', 'work_placement'}
PG_APPLICATIONS = {
    'C_UK015_63': 'Apply full-time',
    'C_UK015_96': 'Apply full-time MSc with Placement (September)',
    'C_UK015_97': 'Full-time, Sept, extended placement (1 year)',
    'C_UK015_98': 'Full-time September (with Placement)',
}
ZERO_FIELDS = ('actionable_import_proposals', 'confirmed_applicant_awards',
               'scholarship_deductions_inferred', 'applicant_deposit_quotes_inferred',
               'retirements', 'database_changes', 'api_changes', 'combined_register_changed')
require = E.require

def duration_key(value):
    return re.sub(r'\s+', '', value).casefold()

def validate(plan, base, review, owned_plan):
    rows = plan['records']
    require(plan['university_id'] == 'UK015' and plan['assessed'] == 10, 'Wrong preparation university/count.')
    require(len(rows) == len({r['course_id'] for r in rows}) == 10 and {r['course_id'] for r in rows} == IDS, 'Exact ten IDs required.')
    require(plan['level_counts'] == {'UG': 6, 'PG': 4}, 'Six UG / four PG options required.')
    require(plan['assessment_date'] == '2026-11-08' and plan['expires_on'] == '2026-11-14', 'Preparation dates changed; no receipt renewal.')
    require(plan['prior_review_sha256'] == R.REVIEW_SHA and plan['owned41_plan_sha256'] == E.PLAN_SHA, 'Review/ownership dependency differs.')
    require(plan['retained_brunel_fee_receipts'] == 41 and plan['outstanding_brunel_fee_reviews'] == 65, 'Receipt/hold counts changed.')
    require(not any(plan[k] for k in ZERO_FIELDS), 'Preparation cannot import, retire or create awards/quotes.')
    expected_other = [dict(course_id=r['course_id'], classification=r['classification'], reason=r['reason'], original_classification=r['original_classification'], original_reason=r['original_reason']) for r in review['records'] if r['course_id'] not in IDS]
    require(plan['other55_preserved'] == expected_other and len(expected_other) == 55, 'Other55 reasons changed or missing.')
    require(plan['schemes'] == owned_plan['schemes'] and plan['application_guidance'] == owned_plan['application_guidance'] and plan['deposit_policy'] == owned_plan['deposit_policy'], 'Funding/application/deposit terms drift.')
    courses = {c['course_id']: c for c in base['courses']}
    reviewed = {r['course_id']: r for r in review['records']}
    for row in rows:
        cid = row['course_id']; before = row['before_course']; proposed = row['proposed_course']
        require(before == courses[cid] and before['is_active'], 'Exact original active row required: ' + cid)
        require(set(before) == set(proposed), 'Unexpected proposed course fields.')
        delta = {k: dict(before=before[k], after=proposed[k]) for k in before if before[k] != proposed[k]}
        require(delta == row['changed_course_fields'] and set(delta) <= ALLOWED_CHANGES, 'Unapproved course correction: ' + cid)
        require(proposed['start_year'] == 2027 and proposed['start_month'] == proposed['intake_months'] == 'September', 'Wrong proposed intake.')
        require(row['academic_year'] == '2027/28' and row['study_year'] == 1 and row['fee_basis'] == 'annual_tuition', 'Wrong fee year/period.')
        require(row['study_mode'] == 'full_time' and row['delivery'] == 'on_campus', 'Wrong mode/delivery.')
        placement = cid in R.PLACEMENT_IDS
        require(before['work_placement'] is False and row['work_placement'] is proposed['work_placement'] is placement, 'Placement flag conflict not explicitly corrected.')
        require(row['requires_separate_intake_approval'] and row['requires_separate_placement_flag_approval'] is placement, 'Separate correction approval must be retained.')
        require(not any(row[k] for k in ('scholarship_quote_approved', 'import_authorized', 'portal_application_submitted', 'legacy_scholarship_inheritance', 'legacy_deposit_inheritance')), 'Preparation cannot activate a quote or submit an application.')
        require(all(row[k] is None for k in ('deposit_quote', 'placement_year_fee_quote', 'whole_programme_total_quote', 'future_year_fee_quote')), 'Unknown fee/deposit must stay null.')
        original = reviewed[cid]
        require(row['source_key'] == original['current_source_key'] and row['pinned_facts'] == original['current_course'] and row['exact_option'] == original['candidate_option'], 'Remaining65 option binding changed.')
        course = row['pinned_facts']; option = row['exact_option']
        require(proposed['course_url'] == plan['sources'][row['source_key']]['url'], 'Wrong official course URL.')
        require(duration_key(proposed['duration']) == duration_key(option['duration']), 'Programme duration differs from selected option.')
        modes = [m for m in course['courseStudyMode'] if m['duration'] == option['duration'] and m['mode'] == option['mode'] and any(d['name'] == 'September' for d in m['startDates'])]
        require(len(modes) == 1 and row['qualification'] == course['title'], 'Qualification/mode option ambiguous.')
        observations = [f for f in R.fees(course) if f['academic_year'] == '2027/28' and f['fee_type'] == ('UG International' if before['level'] == 'UG' else 'PG International')]
        require(len(observations) == 1 and row['gross_annual_tuition_gbp'] == observations[0]['amount_gbp'], 'Wrong international entry-year fee.')
        link = row['exact_application_link']; require(link['raw_url'] == option['application_link'] and link['url'] == link['raw_url'].strip(), 'Unexpected application URL normalization.')
        parts = urlparse(link['url']); q = parse_qs(parts.query, keep_blank_values=True)
        require(parts.scheme == 'https' and parts.hostname == 'evision.brunel.ac.uk' and not parts.username and not parts.fragment and set(q) == {'process', 'code1', 'code2'} and q['process'] == ['siw_ipp_app'] and len(q['code1']) == 1 and q['code2'] == ['0001'], 'Application ID/query ambiguous.')
        if before['level'] == 'UG':
            choices = [a['value']['internationalThickSandwich'] for a in course['applicationLinks'] if a['type'] == 'agentLinks']
            require(choices == [link['raw_url']], 'UG standard option cannot supply placement.')
        else:
            choices = [a['value']['linkURL'] for a in course['applicationLinks'] if a['type'] == 'pgLinks' and a['value']['title'] == PG_APPLICATIONS[cid]]
            require(choices == [link['raw_url']] and link['option_title'] == PG_APPLICATIONS[cid], 'PG January/internship/standard/placement substitution.')
        expected_schemes = ['eu_ug', 'beaconhouse_ug'] if before['level'] == 'UG' else ['pg_excellence', 'pg_bursary', 'graduate_standalone']
        require([s['scheme'] for s in row['conditional_net_previews']] == expected_schemes, 'Scholarship alternatives changed.')
        for sample in row['conditional_net_previews']:
            scheme = plan['schemes'][sample['scheme']]; gross = Decimal(row['gross_annual_tuition_gbp'])
            deduction = Decimal(scheme['amount']) if scheme['kind'] == 'fixed' else gross * Decimal(scheme['percentage']) / 100
            require(sample['deduction_gbp'] == format(deduction, '.2f') and sample['not_additive'] and not sample['applicant_award_confirmed'] and sample['study_year'] == 1 and sample['placement_year_calculation_approved'] is False, 'Unsupported award arithmetic/scope.')
            conflict = sample['scheme'] == 'eu_ug' and gross == Decimal('22445')
            require(sample['conditional_net_annual_tuition_gbp'] == (None if conflict else format(gross - deduction, '.2f')), 'Wrong conditional net / removed arithmetic hold.')
            if conflict:
                require(sample['status'] == 'published_net_arithmetic_conflict_hold' and sample['arithmetic_net_before_source_resolution'] == '17445.00' and sample['published_net_if_conflicting'] == '17455.00', 'EU source conflict must remain held.')
    return plan

def load_plan(root):
    root = Path(root); folder = root / REL; path = folder / 'plan.json'
    require(not path.is_symlink(), 'Symlink plan rejected.')
    raw = path.read_bytes(); require(hashlib.sha256(raw).hexdigest() == PLAN_SHA, 'Ten-option plan changed.')
    plan = json.loads(raw); review = R.load(root); owned_plan = O.load_plan(root)
    validate(plan, O.baseline(root), review, owned_plan)
    questions = folder / 'scholarship_questions.json'
    require(not questions.is_symlink() and hashlib.sha256(questions.read_bytes()).hexdigest() == plan['questions_sha256'], 'Saved scholarship questions changed.')
    for key, src in plan['sources'].items():
        path = folder / src['file']
        require(path.resolve().is_relative_to(folder.resolve()) and not path.is_symlink(), 'Unsafe source path.')
        body = path.read_bytes(); require(hashlib.sha256(body).hexdigest() == src['sha256'], 'Captured source changed: ' + key)
        require(src['status'] == 200 and src['url'] == src['final_url'] and urlparse(src['url']).hostname == 'www.brunel.ac.uk', 'Unexpected source status/redirect/host.')
        captured = date.fromisoformat(src['captured_at'][:10])
        require(date(2026, 11, 7) <= captured <= date(2026, 11, 8), 'Source provenance date differs.')
        if src['kind'] == 'course':
            matches = [r for r in plan['records'] if r['source_key'] == key]
            require(len(matches) == 1 and R.clean(R.Initial.parse_course(body)) == matches[0]['pinned_facts'], 'Course/source factual binding differs.')
    require(len(plan['sources']) == 23, 'Ten course / thirteen policy sources required.')
    return plan

def fresh(plan, today):
    return date.fromisoformat(plan['assessment_date']) <= today <= date.fromisoformat(plan['expires_on'])

def check_response(plan, key, response, root, today, allow_reviewed=False, error=None):
    src = plan['sources'][key]
    out = dict(key=key, url=src['url'], checked_on=src['captured_at'][:10], preparation_date=plan['assessment_date'], expires_on=plan['expires_on'], evidence_date_renewed=False)
    def result(status, reason):
        return dict(out, status=status, reason=reason)
    if not fresh(plan, today):
        return result('blocked', 'Evidence expired or assessment is in the future.')
    if error is not None:
        permitted = isinstance(error, (TimeoutError, ConnectionError)) and allow_reviewed
        return result('reviewed_capture_after_network_failure' if permitted else 'blocked', 'Network failure; original capture date retained.')
    if response is None or response.url != src['url']:
        return result('blocked', 'Missing response or changed final URL; no fallback.')
    if response.status_code in (403, 429):
        return result('reviewed_capture_after_http_' + str(response.status_code) if allow_reviewed else 'blocked', 'Access failure; original date retained.')
    if response.status_code != 200:
        return result('blocked', 'HTTP' + str(response.status_code) + ' cannot use reviewed fallback.')
    try:
        old = (Path(root) / REL / src['file']).read_bytes()
        require(E.projection(response.content, src['kind']) == E.projection(old, src['kind']), 'Observed course/policy changes require a new review.')
    except Exception as exc:
        return result('blocked', str(exc))
    return result('live_projection_matched', 'Current facts match; pinned expiry is unchanged.')

def revalidate(plan, root, today, allow_reviewed=False, fetch=None):
    if not fresh(plan, today):
        return {k: check_response(plan, k, None, root, today) for k in plan['sources']}
    if fetch is None:
        from urllib.request import build_opener, HTTPRedirectHandler, Request
        from urllib.error import HTTPError, URLError
        from types import SimpleNamespace
        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                return None
        def fetch(url):
            try:
                with build_opener(NoRedirect).open(Request(url, headers={'User-Agent': 'TuitionCompare documentary source check'}), timeout=20) as response:
                    return SimpleNamespace(status_code=response.status, url=response.url, content=response.read())
            except HTTPError as exc:
                return SimpleNamespace(status_code=exc.code, url=exc.url, content=exc.read())
            except (URLError, TimeoutError, OSError) as exc:
                raise ConnectionError(str(exc)) from exc
    def one(key):
        try:
            response = fetch(plan['sources'][key]['url'])
        except Exception as exc:
            return key, check_response(plan, key, None, root, today, allow_reviewed, error=exc)
        return key, check_response(plan, key, response, root, today, allow_reviewed)
    with ThreadPoolExecutor(max_workers=6) as executor:
        return dict(executor.map(one, plan['sources']))

def report(plan, checks, today):
    require(set(checks) == set(plan['sources']), 'Incomplete source checks.')
    result = copy.deepcopy(plan)
    result.update(run_date=today.isoformat(), source_checks=checks, source_status_counts=dict(Counter(v['status'] for v in checks.values())), evidence_recheck_required=not fresh(plan, today), evidence_dates_renewed=False, owned41_evidence_dates_extended=False)
    for row in result['records']:
        app = 'policies/ug-applications' if row['before_course']['level'] == 'UG' else 'policies/pg-applications'
        row['source_blockers'] = [k for k in (row['source_key'], app) if checks[k]['status'] == 'blocked']
        row['preparation_status'] = 'source_recheck_required' if row['source_blockers'] else 'documentary_preparation_supported_import_pending'
        for sample in row['conditional_net_previews']:
            keys = {plan['schemes'][sample['scheme']]['source'], 'policies/scholarships', 'policies/scholarship-faq'} & set(checks)
            if sample['scheme'] in ('pg_bursary', 'pg_excellence'): keys.add('policies/deposits')
            sample['source_blockers'] = sorted(k for k in keys if checks[k]['status'] == 'blocked')
            if sample['source_blockers']:
                sample['conditional_net_annual_tuition_gbp'] = None
                sample['status'] = 'source_recheck_required'
    result['supported_fee_preparation_count'] = sum(not r['source_blockers'] and fresh(plan, today) for r in result['records'])
    result['funding_source_blockers'] = [k for k in checks if k not in ('policies/ug-applications', 'policies/pg-applications', 'policies/deposits', 'policies/payments') and k.startswith('policies/') and checks[k]['status'] == 'blocked']
    result['deposit_source_blockers'] = [k for k in ('policies/deposits', 'policies/payments') if checks[k]['status'] == 'blocked']
    result['new_eu_net_conflict_count'] = 2
    result['status'] = 'guarded_preparation_complete_import_pending' if result['supported_fee_preparation_count'] == 10 and not result['funding_source_blockers'] and not result['deposit_source_blockers'] else 'preparation_requires_source_recheck'
    return result
