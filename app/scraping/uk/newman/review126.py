"""Pinned factual review only. Never imports, rolls intakes or activates quotes."""
import copy,hashlib,json,re
from collections import Counter
from datetime import date,timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse
REL='data/universities/uk/newman/review126'
PINS={'database-export.json': 'e9a1f6c2677fdc92391ea614f58db6666af9f48560580fe65dea5cc1de78d1db', 'funding-review.json': '595ea7430332e7db759838e12f28734955edd0c571bcd698f8a8dcd52183b6a2', 'observations.json': '938f093dcdc126cd134744ecabd1a3d941ee3794ee28db210f7987fae6b17609', 'review.json': '7be3eaf3814770ad6a6b2e30376f2c7fd7ded01f4acac73b5d03cd212ddfdce6'}
PGT_IDS=frozenset({'C_UK013_34','C_UK013_38','C_UK013_40','C_UK013_41','C_UK013_47','C_UK013_49'})
def today_local():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo('Africa/Lagos')).date()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def policy_terms(funding,year,mode,category,residency='INTL'):
    if year!='2026/27' or mode!='full_time' or residency!='INTL' or category not in {'postgraduate_taught','undergraduate_taught'}:return None
    # Scheme-level facts only. This never creates a confirmed applicant award.
    return copy.deepcopy(funding['automatic_excellence_scholarship'][category])
def international_links(option):
    return [x for x in option.get('apply-links',[]) if x.get('type')=='intl' and urlparse(x.get('url','')).scheme=='https' and urlparse(x.get('url','')).hostname=='my.newman.ac.uk']
def valid_january_proposal(p,observations):
    try:
        page=observations['course_pages'][p['course_url']];m=next(x for x in page['modes'] if x['mode_id']==p['mode_id']);raw=observations['public_modes'][p['mode_id']]['data']
        if m['option']!=raw or raw['start-date']!='January 2027' or raw['study-mode']!='Full-time' or raw['course-length']!=p['duration'] or p['academic_year']!='2026/27':return False
        if not international_links(raw) or p['international_apply_links']!=international_links(raw):return False
        if Decimal(page['international_fee_field'].replace('£','').replace(',',''))!=Decimal(p['published_tuition']) or Decimal(p['published_tuition'])!=Decimal('13500'):return False
        qualification='MBA' if page['heading']=='Master of Business Administration' else 'MA' if page['heading']=='Education MA' else 'MSc' if re.search(r'\bMSc\b',page['heading']) else None
        return p['qualification']==qualification and p['automatic_excellence_award_policy']=='5500.00' and p['published_policy_net_if_eligible']=='8000.00' and p['applicant_quote_approved'] is False and p['applicant_award_confirmed'] is False and p['deposit_amount'] is None and p['requires_separate_intake_approval'] is True
    except (KeyError,ValueError,TypeError,ArithmeticError,StopIteration):return False
def load_review(root):
    root=Path(root);loaded={}
    for name,sha in PINS.items():
        p=root/REL/name;raw=p.read_bytes()
        if p.is_symlink() or hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('Reviewed Newman evidence/export changed: '+name)
        loaded[name]=json.loads(raw.decode('utf-8-sig'))
    r=loaded['review.json'];baseline=loaded['database-export.json'];funding=loaded['funding-review.json'];observations=loaded['observations.json']
    ids=[x['course_id'] for x in baseline['courses']]
    if baseline['university_id']!='UK013' or len(ids)!=126 or len(set(ids))!=126 or any(x['university_id']!='UK013' or not x['is_active'] for x in baseline['courses']):raise ValueError('Expected exact 126 active Newman rows.')
    if len(baseline['tuitions'])!=252 or baseline['sources'] or baseline['tuition_update_audits']:raise ValueError('Initial Newman financial/source inventory changed.')
    if any(x['course_id'] not in set(ids) for x in baseline['tuitions']):raise ValueError('Orphan Newman tuition row.')
    if Counter(x['residency'] for x in baseline['tuitions'])!={'INTL':126,'EU':126}:raise ValueError('Initial fee residency partition changed.')
    if len(r['records'])!=126 or {x['course_id'] for x in r['records']}!=set(ids) or Counter(x['classification'] for x in r['records'])!=r['classification_counts']:raise ValueError('Reviewed 126-record partition changed.')
    if {x['course_id'] for x in r['records'] if x['documentary_fee_proposals']}!=PGT_IDS:raise ValueError('The exact six documentary January PGT candidates changed.')
    for src in r['source_receipts'].values():
        if urlparse(src['url']).hostname not in {'newman.ac.uk','www.newman.ac.uk'} or src.get('error') or src.get('status')!=200 or not re.fullmatch('[0-9a-f]{64}',src['sha256']):raise ValueError('Official source receipt unavailable or from a different institution.')
    for record in r['records']:
        if any(record[k] for k in ['approved_for_import','eligible_for_current_comparison','retirement_authorized']):raise ValueError('A review cannot activate an import, quote or retirement.')
        for proposal in record['documentary_fee_proposals']:
            if not valid_january_proposal(proposal,observations):raise ValueError('January exact option/year/price/application binding changed.')
        for page in record['current_candidates']:
            if any(m['option']!=observations['public_modes'][m['mode_id']]['data'] for m in page['modes']):raise ValueError('Current option observation differs from its public JSON snapshot.')
    if any(r[k] for k in ['actionable_import_proposals','verified_international_fee_receipts','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','retirements','database_changes','api_changes','combined_register_changed']):raise ValueError('Newman documentary review must remain read-only.')
    return r,baseline,funding,observations
def dated_status(r,today):
    checked=date.fromisoformat(r['assessment_date']);expiry=checked+timedelta(days=r['evidence_max_age_days']);fresh=checked<=today<=expiry
    return dict(run_date=today.isoformat(),evidence_expires_on=expiry.isoformat(),evidence_recheck_required=not fresh,status=r['status'] if fresh else 'evidence_recheck_required',sources_refreshed_by_command=False)
def normalise_snapshot(value):
    value=copy.deepcopy(value)
    groups=[([value['university']],['estimated_living_cost','acceptance_rate','graduation_rate','avg_ug_tuition','avg_pg_tuition']),(value['tuitions'],['tuition_fee','scholarship','tuition_deposit'])]
    for rows,fields in groups:
        for row in rows:
            for field in fields:
                if row.get(field) is None:continue
                v=Decimal(str(row[field]))
                if not v.is_finite():raise ValueError('Non-finite exported monetary value.')
                row[field]=format(v.normalize(),'f')
    # Scholarship award_value may be a range or text. Preserve it literally.
    return value
