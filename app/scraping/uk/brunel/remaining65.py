"""Dated, read-only remaining65 evidence. Never activates a quote or renews receipts."""
import copy,hashlib,json,re
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
from urllib.parse import urlparse
from app.scraping.uk.brunel import review106 as Initial,owned41 as O,september41 as E
REL='data/universities/uk/brunel/remaining65'
REVIEW_SHA='dd6fe3de5bb520500bc1f359d75f5b1c9e69b7e8588dd9718f4fecff5903114c'
PLACEMENT_IDS={'C_UK015_'+str(n) for n in [42,43,44,84,85,86,96,97,98]}
CANDIDATE_IDS=PLACEMENT_IDS|{'C_UK015_63'}
ZERO_FIELDS=('actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','retirements','database_changes','api_changes','combined_register_changed','owned41_evidence_dates_extended')
def require(ok,reason):
    if not ok:raise ValueError(reason)
def clean(value):
    if isinstance(value,list):return [clean(v) for v in value]
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items() if k not in {'sys','entryTitle'}}
    return value
def fees(course):
    return [dict(academic_year=f['academicYear'],fee_type=v['feeType'],amount_gbp=format(__import__('decimal').Decimal(str(v['fee'])),'.2f'),basis='annual_tuition',applies_to_stored_intake=False,applicant_quote_approved=False) for f in course.get('tuitionFees') or [] for v in f.get('fees',[]) if v.get('feeType') in {'UG International','PG International'}]
def validate(review,base,owned_ids):
    require(review['university_id']=='UK015' and review['assessed']==65,'Wrong university or count.')
    require(review['assessment_date']=='2026-11-08' and review['evidence_max_age_days']==7,'Review date/expiry altered.')
    rows=review['records'];ids=[r['course_id'] for r in rows];expected={r['course_id'] for r in base['courses']}-owned_ids
    require(len(ids)==len(set(ids))==65 and set(ids)==expected,'Exact remaining65 partition required.')
    require(review['classification_counts']==dict(Counter(r['classification'] for r in rows)),'Classification count differs.')
    require({r['course_id'] for r in rows if r['preparation_candidate']}==CANDIDATE_IDS and review['preparation_candidate_count']==10,'Exact ten documentary candidates required.')
    require(review['retained_brunel_fee_receipts']==41 and review['pending_brunel_fee_reviews']==65,'Receipt/pending counts differ.')
    require(not any(review[k] for k in ZERO_FIELDS),'Read-only review cannot activate imports, funding or retirement.')
    before={r['course_id']:r for r in base['courses']}
    for row in rows:
        cid=row['course_id'];require(row['stored']=={k:before[cid][k] for k in row['stored']},'Stored identity drift: '+cid)
        require(row['original_classification'] and row['original_reason'] and row['reason'],'Original/current outstanding reasons required.')
        require(not any(row[k] for k in ['approved_for_import','eligible_for_current_comparison','retirement_authorized','applicant_award_confirmed','scholarship_deduction_approved']) and row['applicant_deposit_quote'] is None,'Pending route cannot create an applicant quote.')
        require('catalogue' in row['source_keys'] and all(k in review['sources'] for k in row['source_keys']),'Missing row evidence.')
        key=row['current_source_key'];course=review['facts'].get(key)
        require(row['current_course']==course,'Course/source facts binding changed: '+cid)
        require(row['documentary_fee_observations']==(fees(course) if course else []),'Observed fee/year/type changed: '+cid)
        option=row['candidate_option']
        if row['preparation_candidate']:
            require(option and option['source_key']==key and option['start_month']=='September' and option['start_year']==2027 and option['academic_year']=='2027/28' and not option['import_approved'],'Candidate scope changed: '+cid)
            matches=[m for m in course['courseStudyMode'] if m['duration']==option['duration'] and m['mode']==option['mode'] and any(d['name']=='September' for d in m['startDates'])]
            require(len(matches)==1,'Ambiguous candidate mode/duration: '+cid)
            require(any(f['academic_year']=='2027/28' for f in row['documentary_fee_observations']),'Exact candidate fee year missing.')
            links=[]
            for a in course['applicationLinks']:
                if a['type']=='agentLinks':links.extend(v for v in a['value'].values() if isinstance(v,str))
                elif a['type']=='pgLinks':links.append(a['value']['linkURL'])
            require(option['application_link'] in links and urlparse(option['application_link']).hostname=='evision.brunel.ac.uk','Candidate application binding changed.')
            if cid in PLACEMENT_IDS:require(before[cid]['work_placement'] is False and option['work_placement'] is True and option['mode']=='full-time thick-sandwich','Placement conflict was silently erased.')
            else:require(option['duration']=='1 year' and option['mode']=='full-time' and option['work_placement'] is False and 'code1=AUMOEN22FTD&' in option['application_link'],'Standard Automotive option substituted.')
        else:require(option is None,'Unexpected candidate option.')
    require(all(v.get('status')!=200 for v in review['failed_exploratory_requests'].values()),'Failed exploratory URLs must not support a route.')
    return review

def load(root):
    root=Path(root);folder=root/REL;p=folder/'review.json';require(not p.is_symlink(),'Symlink review rejected.');raw=p.read_bytes();require(hashlib.sha256(raw).hexdigest()==REVIEW_SHA,'Remaining65 review changed.')
    review=json.loads(raw);validate(review,O.baseline(root),E.IDS)
    for k,v in review['sources'].items():
        p=folder/v['file'];require(not p.is_symlink() and p.resolve().is_relative_to(folder.resolve()),'Unsafe source path.')
        raw=p.read_bytes();require(hashlib.sha256(raw).hexdigest()==v['sha256'],'Source bytes changed: '+k)
        require(v['status']==200 and urlparse(v['url']).hostname in {'www.brunel.ac.uk','pathway.brunel.ac.uk'} and urlparse(v['final_url']).hostname in {'www.brunel.ac.uk','pathway.brunel.ac.uk'},'Unapproved source status/host.')
        require(date.fromisoformat(v['captured_at'][:10])==date(2026,11,8),'Source capture date changed.')
        if k in review['facts']:require(clean(Initial.parse_course(raw))==review['facts'][k],'Parsed course facts changed: '+k)
    raw=(folder/review['sources']['catalogue']['file']).read_text(encoding='utf-8');m=re.search(r'"currentNode":',raw);require(m is not None,'Full catalogue missing.');node,_=json.JSONDecoder().raw_decode(raw[m.end():]);require(len(node['children'])>=346,'Incomplete catalogue capture.')
    return review

def dated(review,today):
    checked=date.fromisoformat(review['assessment_date']);expiry=checked+timedelta(days=review['evidence_max_age_days']);fresh=checked<=today<=expiry
    result=copy.deepcopy(review);result.update(run_date=today.isoformat(),evidence_expires_on=expiry.isoformat(),evidence_recheck_required=not fresh,sources_refreshed_by_command=False,january_application_guidance_status='before_recommended_date_not_capacity_confirmation' if today<date(2026,11,13) else 'recommended_date_today_check_capacity' if today==date(2026,11,13) else 'recommended_date_passed_capacity_confirmation_required')
    if not fresh:result['status']='evidence_recheck_required'
    return result
