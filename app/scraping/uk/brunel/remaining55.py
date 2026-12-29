"""Dated remaining55 review; no import, quote activation or receipt-date renewal."""
import copy,hashlib,json,re
from collections import Counter
from datetime import date,datetime,timedelta
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse,parse_qs
from zoneinfo import ZoneInfo
from app.scraping.uk.brunel import owned10 as N, owned41 as O, guarded10_preparation as G, remaining65 as Prior
REL='data/universities/uk/brunel/remaining55'
REVIEW_SHA='020c8b406caf2326cb94e289c54f734b2de0bd28fd21985f5529ad659416dfb9'
ALTERNATIVES={'C_UK015_46','C_UK015_47','C_UK015_72','C_UK015_100'}
JANUARY={'C_UK015_73','C_UK015_74','C_UK015_99'}
PORTAL_LABELS={'extra/medicine-direct':'MBBS (Honours) Medicine (Full-Time): Online Application Form','extra/data-january-portal':'MSc Data Science and Analytics (Full-Time): Online Application Form','extra/management-january-portal':'MSc Management (Full-Time): Online Application Form','extra/law-january-portal':'LLM Law (Full-Time): Online Application Form'}
ZERO=('actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','retirements','database_changes','api_changes','combined_register_changed')
require=G.require

def validate(review,base):
    require(review['university_id']=='UK015' and review['assessed']==55,'Wrong university or remaining count.')
    require(review['assessment_date']=='2026-11-09' and review['evidence_max_age_days']==7,'Review date/age changed.')
    rows=review['records'];ids=[r['course_id'] for r in rows];expected={r['course_id'] for r in base['courses']}-G.IDS-G.E.IDS
    require(len(ids)==len(set(ids))==55 and set(ids)==expected,'Exact remaining55 partition required.')
    require(review['classification_counts']==dict(Counter(r['classification'] for r in rows)),'Classification partition changed.')
    require(review['owned41_plan_sha256']==G.E.PLAN_SHA and review['owned10_plan_sha256']==G.PLAN_SHA and review['prior_remaining65_sha256']==Prior.REVIEW_SHA,'Ownership/review dependency changed.')
    require(review['retained_brunel_fee_receipts']==51 and review['pending_brunel_fee_reviews']==55 and not any(review[k] for k in ZERO),'Review cannot activate writes or funding.')
    before={c['course_id']:c for c in base['courses']}
    for r in rows:
        cid=r['course_id'];require(r['stored']=={k:before[cid][k] for k in r['stored']},'Stored remaining55 identity changed: '+cid)
        require(r['original_reason'] and r['prior_remaining65_reason'] and r['reason'],'Outstanding reason lost.')
        require(not any(r[k] for k in ('approved_for_import','eligible_for_current_comparison','retirement_authorized','applicant_award_confirmed','scholarship_deduction_approved','preparation_candidate')) and r['applicant_deposit_quote'] is None,'Held route cannot create a quote, award or retirement.')
        require('catalogue' in r['source_keys'] and all(k in review['sources'] for k in r['source_keys']),'Missing current row evidence.')
        course=review['facts'].get(r['current_source_key']);require(r['current_course']==course,'Wrong course/source factual binding.')
        require(r['documentary_fee_observations']==(Prior.fees(course) if course else []),'Wrong documentary amount/year/scope.')
        if r.get('alternative_source_key'):
            require(r['alternative_current_course']==review['facts'].get(r['alternative_source_key']),'Wrong alternative mapping source.')
        if cid in JANUARY:
            require(r['classification']=='january_named_route_duration_and_2026_27_fee_confirmation_required' and not r['review_lead'] and not r['alternative_september_option'],'January fee cannot be activated from a generic portal.')
            require(all(f['academic_year']=='2027/28' and not f['applies_to_stored_intake'] for f in r['documentary_fee_observations']),'Wrong January fee-year substitution.')
        alt=r['alternative_september_option']
        if cid in ALTERNATIVES:
            require(alt and alt['start_month']=='September' and alt['start_year']==2027 and alt['academic_year']=='2027/28' and alt['requires_explicit_month_change_approval'] and not alt['import_approved'],'Alternative month must remain an explicit separate proposal.')
            modes=[m for m in course['courseStudyMode'] if m['mode']=='full-time' and m['duration'].strip()==alt['duration'] and any(d['name']=='September' for d in m['startDates'])]
            require(len(modes)==1 and alt['mode']=='full-time' and alt['work_placement'] is False and alt['study_year']==1 and alt['qualification']==course['title'],'Alternative award/mode/duration changed.')
            apps=[a['value'] for a in course['applicationLinks'] if a['type']=='pgLinks' and a['value']['linkURL'].strip()==alt['application_url']]
            require(len(apps)==1 and apps[0]['title']==alt['application_title'],'Alternative application option changed.')
            require(any(f['academic_year']=='2027/28' and f['amount_gbp']==alt['gross_annual_tuition_gbp'] for f in r['documentary_fee_observations']),'Alternative exact fee-year changed.')
        else:require(alt is None,'Unexpected automatic month change.')
        lead=r['review_lead']
        if cid=='C_UK015_76':
            require(lead and lead['kind']=='exact_international_route_candidate' and lead['gross_annual_tuition_gbp']=='49395.00' and lead['academic_year']=='2027/28' and lead['start_month']=='September' and lead['start_year']==2027 and lead['study_year']==1 and lead['duration']=='5 Years' and lead['fee_basis']=='annual_tuition' and lead['international_apply_by']=='2027-06-30' and lead['home_apply_by']=='2026-10-15' and lead['requires_separate_guarded_preparation'] and not lead['import_approved'],'Medicine candidate/date scope changed.')
            require(lead['application_url']==review['sources']['extra/medicine-direct']['url'] and lead['application_code']=='MEDICINEMBBSFTD','Medicine direct binding changed.')
        else:require(lead is None,'Unexpected import candidate.')
    require(review['documentary_medicine_preparation_candidates']==1 and review['alternative_september_options']==4,'Lead counts changed.')
    require(review['source_recheck_record_count']==sum(r['source_recheck_required'] for r in rows),'Source recheck count changed.')
    require(set(review['portal_projections'])==set(PORTAL_LABELS) and review['source_capture_count']==len(review['sources'])==71,'Capture/projection partition differs.')
    for k,p in review['portal_projections'].items():
        require(p['course_label']==PORTAL_LABELS[k],'Portal course label mismatch.')
        require(p['dated_intake_confirmed_by_portal'] is False and p['fee_or_award_confirmed_by_portal'] is False and p['application_submitted'] is False,'Login page cannot confirm an intake, price, award or submission.')
        q=parse_qs(urlparse(p['source_url']).query);require(q['code1']==[p['application_code']] and q['code2']==[p['sequence']],'Wrong portal application code.')
    return review

def load(root):
    root=Path(root);folder=root/REL;p=folder/'review.json';require(not p.is_symlink(),'Symlink review rejected.')
    raw=p.read_bytes();require(hashlib.sha256(raw).hexdigest()==REVIEW_SHA,'Remaining55 review changed.')
    review=validate(json.loads(raw),O.baseline(root))
    for key,src in review['sources'].items():
        p=folder/src['file'];require(not p.is_symlink() and p.resolve().is_relative_to(folder.resolve()),'Unsafe source path.')
        raw=p.read_bytes();require(hashlib.sha256(raw).hexdigest()==src['sha256'],'Source capture changed: '+key)
        require(src['status']==200 and src['url']==src['final_url'] and urlparse(src['url']).hostname in {'www.brunel.ac.uk','evision.brunel.ac.uk','pathway.brunel.ac.uk'},'Unreviewed status/redirect/source host.')
        require(datetime.fromisoformat(src['captured_at']).astimezone(ZoneInfo('Africa/Lagos')).date()==date(2026,11,9),'Source assessment date changed.')
        if src['kind']=='course':require(Prior.clean(Prior.Initial.parse_course(raw))==review['facts'][key],'Course facts differ from source.')
        if src['kind']=='portal_projection':require(json.loads(raw)==review['portal_projections'][key] and all(t not in raw for t in [b'FORM_VERIFICATION_TOKEN',b'RUNTIME.DUMMY',b'formVerificationToken']),'Portal projection changed or retained hidden fields.')
    text=(folder/review['sources']['catalogue']['file']).read_text(encoding='utf-8');m=re.search(r'"currentNode":',text);require(m is not None,'Full catalogue missing.')
    node,_=json.JSONDecoder().raw_decode(text[m.end():]);require(len(node['children'])==346,'Catalogue scope changed.')
    medicine=next(r for r in review['records'] if r['course_id']=='C_UK015_76');raw=(folder/review['sources'][medicine['current_source_key']]['file']).read_bytes();projection=G.E.projection(raw,'course')['visible_text']
    require('How to apply - September 2027 entry' in projection and re.search(r'International fee status:.*?30 June 2027',projection),'Medicine international deadline heading/scope missing.')
    class Links(HTMLParser):
        def __init__(self):super().__init__(convert_charrefs=True);self.urls=[]
        def handle_starttag(self,tag,attrs):
            if tag=='a' and dict(attrs).get('href'):self.urls.append(dict(attrs)['href'])
    links=Links();links.feed(raw.decode('utf-8'))
    require(medicine['review_lead']['application_url'] in links.urls,'Medicine direct link absent from official course body.')
    return review

def dated(review,today):
    checked=date.fromisoformat(review['assessment_date']);expiry=checked+timedelta(days=review['evidence_max_age_days']);fresh=checked<=today<=expiry
    out=copy.deepcopy(review);out.update(run_date=today.isoformat(),evidence_expires_on=expiry.isoformat(),evidence_recheck_required=not fresh,sources_refreshed_by_command=False,owned51_evidence_dates_extended=False,january_application_guidance_status='before_recommended_date_not_capacity_confirmation' if today<date(2026,11,13) else 'recommended_date_today_check_capacity' if today==date(2026,11,13) else 'recommended_date_passed_capacity_confirmation_required')
    if not fresh:out['status']='evidence_recheck_required'
    return out
