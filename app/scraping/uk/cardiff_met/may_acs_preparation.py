"""Exact May 2027 MSc preparation; no models or import/quote authority."""
import copy
import hashlib
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo
from .guarded7_preparation import DOM, fetch, project as undergraduate_project
from .may3_review import require

CID = 'C_UK018_93'
PLAN = 'data/universities/uk/cardiff_met/may-acs-preparation-20261208.json'
PLAN_SHA256 = 'b2e052c18c100ff00293993954d1f20fff82d99be3f9a2349a5fd269718ffac0'
COURSE = 'https://www.cardiffmet.ac.uk/courses/postgraduate/msc-advanced-computer-science/'
UCAS = 'https://www.ucas.com/explore/courses/8458ac9f-9ea5-2d86-9727-70016e5ba3a0/advanced-computer-science?optionId=bd09cfa5-0a7b-4e49-895d-54b5b9c1cd15&studyYear=2026'
OPTION = 'bd09cfa5-0a7b-4e49-895d-54b5b9c1cd15'
FEE = 'https://www.cardiffmet.ac.uk/support/fees-and-finance/tuition-fees/academic-year-202627/'
FEES = {'residency':'INTL','academic_year':'2026/27','amount':'17600.00','currency':'GBP',
    'fee_basis':'full_time_course_fee','duration_months':12,'study_mode':'full_time',
    'intake_year':2027,'intake_month':'May','qualification':'MSc','campus':'Llandaff Campus'}
KINDS = frozenset({'course','ucas','fees','calendar','funding','alumni','deposit','international_guide','public_portal'})


def project(raw, kind):
    dom = DOM(raw).root
    if kind == 'public_portal':
        title = dom.one('title').text()
        links = sorted({a.attrs.get('href','') for a in dom.all('a') if 'Applicant' in a.attrs.get('href','')})
        require(title and links, 'The public international applicant selector is missing.')
        # Never inspect/export hidden values, cookies or private application data.
        return {'title':title,'applicant_links':links}
    main = dom.one('main')
    title = main.one('h1').text()
    text = main.text()
    require(title and len(text) > 30, 'Blank/incomplete source page.')
    if kind == 'course':
        out = undergraduate_project(raw,'course')
        out['main_text_sha256'] = hashlib.sha256(text.encode()).hexdigest()
        out['msc_180_credits_stated'] = bool(re.search(r'obtain an MSc degree.{0,90}180 credits',text))
        return out
    if kind == 'ucas':
        dl = main.one('h1').parent.one('dl')
        facts = [n.text() for n in dl.one('ul').all('li')]
        require(len(facts) >= 4, 'The UCAS award, mode, duration or date is missing.')
        selected = []
        for select in main.all('select'):
            choices = [{'value':o.attrs.get('value'),'text':o.text()} for o in select.all('option') if 'selected' in o.attrs]
            selected.append({'label':select.attrs.get('aria-label'),'selected':choices})
        # Some UCAS PG pages mark both year links current. Bind the May
        # selection and option ID; URL query equality is enforced separately.
        return {'title':title,'award':facts[0],'duration':facts[1],'mode':facts[2],
            'start_date':facts[3],'campus':dl.all('dd')[-1].text(),'selected_options':selected,
            'international_fee_rows':[[c.text() for c in tr.all('td')] for tr in main.all('tr') if 'International' in tr.text()],
            'international_closure_observed':bool(re.search(r'not accepting.{0,60}international|closed to.{0,60}international',text,re.I))}
    require(kind in KINDS, 'Unknown source kind.')
    out = {'title':title,'main_text_sha256':hashlib.sha256(text.encode()).hexdigest()}
    if kind == 'fees':
        # The & DMan label is in the international full-time table, distinct
        # from the Home Masters and research tables with similar amounts.
        rows = [[c.text() for c in tr.all('td')] for tr in main.all('tr')
            if 'Postgraduate Masters (including MRes & DMan)' in tr.text()]
        out['international_masters_rows'] = rows
        out['international_full_time_heading_present'] = 'Full-Time Programmes' in text and 'International Students (including EU)' in text
    if kind == 'international_guide':
        out['iooa_links'] = sorted({a.attrs.get('href','') for a in main.all('a') if 'cis.cardiffmet.ac.uk/IOOA' in a.attrs.get('href','')})
    return out


def validate_plan(plan, review):
    saved = next(r for r in review['records'] if r['course_id'] == CID)
    require(plan['course_id'] == CID and plan['university_id'] == 'UK018', 'Preparation must contain the one exact MSc record.')
    require(plan['before'] == saved['stored_snapshot'], 'The May review and preparation before-state differ.')
    expected_after = {**saved['stored_snapshot'],'start_year':2027,'course_url':COURSE,'intake_months':'May'}
    require(plan['after'] == expected_after and plan['prepared_fee'] == FEES, 'The exact May MSc, fee period, duration, campus or amount differs.')
    require(plan['reviewed_on'] == review['reviewed_on'] == '2026-12-08'
        and plan['expires_on'] == review['expires_on'] == '2026-12-15', 'Preparation must not extend the captured review.')
    require(plan['funding'] == saved['funding'] and plan['deposit'] == saved['deposit']
        and plan['funding_eligibility'] == review['funding_eligibility'], 'Conditional funding or offer-specific deposit scope changed.')
    require(Decimal(FEES['amount'])-Decimal(plan['funding']['eu']['deduction_gbp']) == Decimal('11000.00'), 'EU example arithmetic differs.')
    sources = plan['sources']
    require(len(sources) == len({s['url'] for s in sources}) == 9 and {s['kind'] for s in sources} == KINDS,
        'Expected nine distinct pinned source kinds and URLs.')
    expected_urls = {'course':COURSE,'ucas':UCAS,'fees':FEE,'calendar':review['calendar']['source_url'],
        'funding':review['funding_source_url'],'alumni':review['alumni_source_url'],'deposit':review['deposit_source_url'],
        'international_guide':review['international_how_to_apply_url'],'public_portal':review['public_international_route']}
    for src in sources:
        require(src['url'] == expected_urls[src['kind']] and src['reviewed_on'] == plan['reviewed_on']
            and src['expires_on'] == plan['expires_on'] and src['captured_status'] == 'ok', 'Source scope, URL or dates differ.')
    indexed = {s['kind']:s['projection'] for s in sources}
    u = indexed['ucas']
    require((u['award'],u['duration'],u['mode'],u['start_date'],u['campus']) ==
        ('MSc','1 Years','Full-time','May 2027','Cardiff Met - Llandaff') and not u['international_closure_observed'], 'Exact May UCAS option differs.')
    dates = [s['selected'] for s in u['selected_options'] if s['label'] == 'Starting date']
    require(dates == [[{'value':OPTION,'text':'May 2027'}]], 'The selected UCAS May date/option differs.')
    study = [s['selected'] for s in u['selected_options'] if s['label'] != 'Starting date' and any(o['value'] == OPTION for o in s['selected'])]
    require(len(study) == 1, 'The selected UCAS study option differs.')
    require(indexed['fees']['international_masters_rows'] == [['Postgraduate Masters (including MRes & DMan)','17,600']]
        and indexed['fees']['international_full_time_heading_present'], 'The international 2026/27 Masters row differs.')
    require(indexed['course']['msc_180_credits_stated'] and indexed['course']['fields_2027']['Location'] == 'Llandaff Campus', 'MSc course identity or campus differs.')
    require(plan['calendar'] == review['calendar'], 'The May general calendar differs.')
    require(all(plan[k] is False for k in ('imports_authorised','database_changes','comparison_changes','combined_register_changed',
        'application_open_confirmed','capacity_confirmed','exact_start_day_approved','receipt_dates_renewed')),
        'Preparation grants no import, application opening, personal quote or receipt renewal authority.')
    return plan


def load_plan(root, review):
    root = Path(root).resolve();path = root/PLAN
    require(not path.is_symlink() and root in path.resolve().parents, 'Preparation manifest path requires review.')
    raw = path.read_bytes().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n',b'\n')
    require(hashlib.sha256(raw).hexdigest() == PLAN_SHA256, 'The May MSc preparation manifest changed.')
    return validate_plan(json.loads(raw),review)


def check_source(source, today, use_reviewed=False, fetcher=fetch):
    result = {'url':source['url'],'kind':source['kind'],'supported':False,'attempts':[],
        'reviewed_at':source['captured_at'],'expires_on':source['expires_on'],
        'checked_at':datetime.now(timezone.utc).isoformat()}
    if not date.fromisoformat(source['reviewed_on']) <= today <= date.fromisoformat(source['expires_on']):
        return {**result,'status':'evidence_date_recheck_required'}
    observed = fetcher(source['url'])
    result.update({k:v for k,v in observed.items() if k != 'raw'})
    if observed['status'] == 'access_failed':
        attempts = observed.get('attempts',[])
        if use_reviewed and len(attempts) == 2 and all(a.get('status') == 'access_failed' for a in attempts):
            result.update(status='reviewed_capture_after_access_failure',supported=True)
        return result
    if observed['status'] != 'ok':
        return result
    if observed.get('final_url') != source['url']:
        return {**result,'status':'unexpected_redirect'}
    try:
        observed_projection = project(observed['raw'],source['kind'])
    except (ValueError,UnicodeError,IndexError,KeyError) as exc:
        return {**result,'status':'projection_invalid','reason':str(exc)}
    result.update(observed_sha256=hashlib.sha256(observed['raw']).hexdigest(),observed_projection=observed_projection)
    matches = observed_projection == source['projection']
    return {**result,'status':'live_projection_matched' if matches else 'source_changed','supported':matches}


def check_sources(plan, today, use_reviewed=False, fetcher=fetch):
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda s:check_source(s,today,use_reviewed,fetcher),plan['sources']))


def prepare(plan, review, assessment, checks, now):
    validate_plan(plan,review)
    require(len(checks) == 9 and {c['url'] for c in checks} == {s['url'] for s in plan['sources']}, 'Missing, duplicate or substituted source checks.')
    require(all(c['kind'] == next(s['kind'] for s in plan['sources'] if s['url'] == c['url']) for c in checks), 'Source kind substitution requires review.')
    by_kind = {c['kind']:c for c in checks}
    require(len(by_kind) == 9, 'Duplicate source kinds require review.')
    today = now.astimezone(ZoneInfo('Africa/Lagos')).date()
    dated = date.fromisoformat(plan['reviewed_on']) <= today <= date.fromisoformat(plan['expires_on'])
    original = next(r for r in assessment['records'] if r['course_id'] == CID)
    drift = original['stored_fields_changed']
    fee_blockers = [by_kind[k]['url'] for k in ('course','ucas','fees','calendar') if not by_kind[k]['supported']]
    fee_supported = bool(dated and not drift and not fee_blockers)
    funding_supported = dated and by_kind['funding']['supported'] and by_kind['alumni']['supported']
    deposit_supported = dated and by_kind['deposit']['supported'] and by_kind['calendar']['supported']
    route_supported = dated and by_kind['international_guide']['supported'] and by_kind['public_portal']['supported']
    row = {'course_id':CID,'before':plan['before'],'proposed_course_details':plan['after'] if fee_supported else None,
        'current_course':original['current_course'],'stored_fields_changed':drift,'prepared_fee':copy.deepcopy(plan['prepared_fee']) if fee_supported else None,
        'fee_source_blockers':fee_blockers,'fee_preparation_supported':fee_supported,
        'conditional_funding':copy.deepcopy(plan['funding']) if funding_supported and fee_supported else None,
        'deposit_guidance':copy.deepcopy(plan['deposit']) if deposit_supported else None,
        'public_international_route_supported':bool(route_supported),'exact_may_portal_option_confirmed':False,
        'application_open_confirmed':False,'capacity_confirmed':False,'exact_start_day_approved':False,
        'confirmed_applicant_scholarship_gbp':None,'confirmed_applicant_net_tuition_gbp':None,
        'confirmed_applicant_deposit_gbp':None,'applicant_deposit_deadline':None,
        'legacy_funding_and_deposit_values_are_unverified':True,'actionable_import_proposals':0}
    others = [r for r in assessment['records'] if r['course_id'] != CID] + assessment['other_pending_records']
    require(len(others) == 160 and len({r['course_id'] for r in others}) == 160, 'Expected 160 other pending records and original reasons.')
    complete = fee_supported and funding_supported and deposit_supported and route_supported
    return {'assessed':1,'records':[row],'supported_fee_preparation_count':int(fee_supported),
        'prepared_course_ids':[CID] if fee_supported else [],'other_pending_count':160,'other_pending_records':others,
        'retained_cardiff_met_fee_receipts':47,'pending_fee_reviews':161,'source_checks':checks,
        'source_status_counts':dict(Counter(c['status'] for c in checks)),
        'funding_source_blockers':[by_kind[k]['url'] for k in ('funding','alumni') if not by_kind[k]['supported']],
        'deposit_source_blockers':[by_kind[k]['url'] for k in ('deposit','calendar') if not by_kind[k]['supported']],
        'application_route_blockers':[by_kind[k]['url'] for k in ('international_guide','public_portal') if not by_kind[k]['supported']],
        'application_route_confirmation_required':True,'scholarship_page_questions':plan['scholarship_page_questions'],
        'funding_eligibility':plan['funding_eligibility'],'reviewed_on':plan['reviewed_on'],'expires_on':plan['expires_on'],
        'evidence_recheck_required':not dated or any(not c['supported'] for c in checks),
        'general_application_deadline_reached':now >= datetime.fromisoformat(plan['calendar']['application_deadline_uk']),
        'calendar':plan['calendar'],'actionable_import_proposals':0,'imports_authorised':False,
        'database_changes':False,'comparison_changes':False,'combined_register_changed':False,
        'status':'guarded_preparation_complete_import_pending_application_confirmation' if complete else 'guarded_preparation_blocked_or_partial'}
