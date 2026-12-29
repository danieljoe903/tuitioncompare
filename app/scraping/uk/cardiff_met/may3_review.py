"""Captured May 2027 findings: review only, with no fee/import authority."""
import copy
import hashlib
import json
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

MANIFEST = 'data/universities/uk/cardiff_met/may3-review-20261208.json'
MANIFEST_SHA256 = '7a806e986b8b75b8ca693212a309df98cf6841760a3207d0d2b5d342c32c866e'
IDS = frozenset({'C_UK018_93', 'C_UK018_192', 'C_UK018_193'})
SEPTEMBER7 = frozenset({'C_UK018_11','C_UK018_17','C_UK018_26','C_UK018_51','C_UK018_52','C_UK018_53','C_UK018_56'})
FIELDS = ('title','level','location','duration','start_year','start_month','work_placement')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_review(review):
    rows = review['records']
    require(len(rows) == 3 and {r['course_id'] for r in rows} == IDS, 'Expected the exact three distinct May records.')
    require(review['university_id'] == 'UK018' and review['reviewed_on'] == '2026-12-08'
        and review['expires_on'] == '2026-12-15', 'The May review dates or university differ.')
    sources = {s['url']:s for s in review['source_captures']}
    require(len(sources) == len(review['source_captures']) == 17, 'Source observations differ.')
    for row in rows:
        acs = row['course_id'] == 'C_UK018_93'
        expected = ('MSc',12,'17600.00','6600.00','11000.00','3500.00','14100.00') if acs else ('MBA',16,'19500.00','6500.00','13000.00','4000.00','15500.00')
        observed = (row['qualification'],row['documentary_duration_months'],row['documentary_gross_fee_band_gbp'],
            row['funding']['eu']['deduction_gbp'],row['funding']['eu']['example_net_gbp'],
            row['funding']['general_international']['published_maximum_gbp'],row['funding']['general_international']['maximum_example_net_gbp'])
        require(observed == expected, 'The exact May duration, fee or conditional funding facts differ.')
        require((row['intake_month'],row['intake_year'],row['academic_year'],row['campus'],row['study_mode'],row['work_placement'])
            == ('May',2027,'2026/27','Llandaff Campus','full_time',False), 'May option scope differs.')
        require(row['fee_source_url'].endswith('/academic-year-202627/'), 'May fees cannot inherit a September fee year.')
        option = 'bd09cfa5-0a7b-4e49-895d-54b5b9c1cd15' if acs else 'a2350cb8-9dc9-48d3-99b8-deab16d55590'
        query = parse_qs(urlsplit(row['ucas_option_url']).query)
        require(query == {'optionId':[option],'studyYear':['2026']} and row['ucas_option_id'] == option, 'Exact UCAS May option differs.')
        source = sources[row['ucas_option_url']]
        projection = source['projection']
        facts = ['MSc','1 Years','Full-time','May 2027'] if acs else ['MBA','16 Months','Full-time','21 May 2027']
        selected = [o for s in projection['selectors'] if s['label'] == 'Starting date' for o in s['choices'] if o['selected']]
        require(source['status'] == 'ok' and projection['facts'][:4] == facts and projection['requested_academic_cycle'] == ['2026']
            and len(selected) == 1 and selected[0]['value'] == option and selected[0]['text'] == facts[3], 'The captured selected May projection differs.')
        require(row['documentary_preparation_candidate'] is acs, 'MBA pathway holds cannot become fee preparation authority.')
        require(not row['pathway_specific_may_application_binding_confirmed'] and not row['application_open_confirmed']
            and not row['capacity_confirmed'] and not row['exact_start_day_import_authorised'], 'A route, start day or opening was inferred.')
        require(row['deposit']['amount_gbp'] is None and row['deposit']['personal_deadline'] is None
            and row['deposit']['balance_gbp'] is None and not row['deposit']['percentage_is_personal_quote'], 'No applicant deposit quote is authorised.')
        funding = row['funding']
        require(funding['confirmed_applicant_deduction_gbp'] is None and funding['confirmed_applicant_net_gbp'] is None
            and funding['general_international']['guaranteed_deduction_gbp'] is None
            and not funding['eu']['confirmed_applicant_award'], 'Conditional examples cannot become applicant awards.')
        require(funding['alumni']['deduction_gbp'] is None and not funding['alumni']['may2027_application_confirmed']
            and funding['full_fee_discount']['deduction_applied_gbp'] is None, 'Alumni or full-payment deductions were inferred.')
        require(not row['quote_authority_granted'] and row['actionable_import_proposals'] == 0, 'This review grants no quote/import authority.')
    require(review['calendar']['deposit_deadline_uk'] == '2027-04-02T12:00:00+01:00'
        and review['calendar']['application_deadline_uk'] == '2027-03-15T12:00:00+00:00', 'May deadlines or UK clock offset differ.')
    require(all(not review[k] for k in ('source_refresh_by_command','imports_authorised','database_changes','comparison_changes',
        'combined_register_changed','existing_47_receipt_dates_renewed')) and review['actionable_import_proposals'] == 0,
        'The May review must remain read only and cannot renew receipts.')
    return review


def load_review(root):
    root = Path(root).resolve()
    path = root / MANIFEST
    require(not path.is_symlink() and root in path.resolve().parents, 'Review manifest path requires inspection.')
    raw = path.read_bytes().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n',b'\n')
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA256, 'The captured May review changed; restore the reviewed manifest.')
    return validate_review(json.loads(raw.decode('utf-8')))


def reconcile(review, prior, current, owned, today):
    validate_review(review)
    expected = {r['course_id'] for r in prior['records']} - SEPTEMBER7
    require(len(expected) == 161 and set(current) == expected and len(owned) == 47 and not expected & set(owned),
        'Expected the exact 161 active pending / 47 verified partition.')
    require(IDS <= expected, 'May scope is missing from the pending partition.')
    expired = not date.fromisoformat(review['reviewed_on']) <= today <= date.fromisoformat(review['expires_on'])
    prior_rows = {r['course_id']:r for r in prior['records']}
    records, drift = [], []
    for saved in review['records']:
        row = copy.deepcopy(saved)
        actual = current[row['course_id']]
        require(actual.get('is_active') is True, 'A May candidate is no longer active.')
        changes = [k for k in FIELDS if actual.get(k) != row['stored_snapshot'][k]]
        row['current_course'] = actual
        row['stored_fields_changed'] = changes
        row['documentary_classification'] = row['classification']
        if changes:
            drift.append(row['course_id'])
            row['classification'] = 'stored_data_drift_recheck_required'
        elif expired:
            row['classification'] = 'dated_review_source_recheck_required'
        row['documentary_preparation_supported'] = bool(not expired and not changes and row['documentary_preparation_candidate'])
        records.append(row)
    others = []
    for cid in sorted(expected - IDS):
        saved = prior_rows[cid]
        actual = current[cid]
        require(actual.get('is_active') is True, 'An expected pending record is inactive.')
        others.append({'course_id':cid,'prior_review_category':saved['prior_review_category'],
            'prior_review_classification':saved['review_classification'],'finding':saved['finding'],
            'stored_fields_changed':[k for k in FIELDS if actual.get(k) != saved['stored_snapshot'][k]],
            'reviewed_on':prior['reviewed_on'],'expires_on':prior['expires_on'],'evidence_renewed':False})
    return {'records':records,'assessed':3,'other_pending_records':others,'other_pending_count':len(others),
        'stored_course_drift_ids':drift,'evidence_recheck_required':expired,
        'documentary_preparation_candidate_ids':[r['course_id'] for r in records if r['documentary_preparation_supported']],
        'mba_pathway_hold_ids':sorted(IDS - {'C_UK018_93'}),
        'retained_fee_receipts':47,'active_pending_records':161,'actionable_import_proposals':0,
        'general_application_deadline_date_passed':today > datetime.fromisoformat(review['calendar']['application_deadline_uk']).date()}
