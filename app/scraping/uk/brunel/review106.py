"""Captured factual review; no importer, scholarship calculation or deadline renewal."""
import copy,hashlib,json,re
from collections import Counter
from datetime import date,timedelta,datetime,timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse
REL='data/universities/uk/brunel/review106'
PINS={'database-export.json': '3a04ef4d035aef5a239d2eaa2d554c9fcf1184e3e320e16358b21454ec098ccd', 'review.json': 'adc0e375c17dad6da038b6fd0921572eb56ac4f0a9a1ae8ca2887af7dbc2a85c', 'facts.json': '3d5fefab981728d09d119392faa1fa4f92e5d3f128010a20dd33cd29c0810e00'}
FACT_FIELDS=('title','courseStudyMode','startDate','studyMode','location','level','applicationLinks','tuitionFees','ucasPGCode','ucasPGPlacementCode','professionalStartDate','professionalCourseApplicationLinks','professionalFees')
def today_local():return datetime.now(timezone.utc).date()
def require(ok,reason):
    if not ok:raise ValueError(reason)
def parse_course(raw):
    text=raw.decode('utf-8');decoder=json.JSONDecoder();found=[]
    for m in re.finditer(r'"entry":',text):
        try:value,_=decoder.raw_decode(text[m.end():])
        except (ValueError,TypeError):continue
        if isinstance(value,dict) and 'title' in value and any(k in value for k in ('courseStudyMode','tuitionFees','applicationLinks')):found.append(value)
    require(len(found)==1,'Official course entry missing or ambiguous.')
    return {key:found[0].get(key) for key in FACT_FIELDS}
def normalise_snapshot(value):
    value=copy.deepcopy(value)
    for rows,fields in [([value['university']],['estimated_living_cost','acceptance_rate','graduation_rate','avg_ug_tuition','avg_pg_tuition']),(value['tuitions'],['tuition_fee','scholarship','tuition_deposit'])]:
        for row in rows:
            for field in fields:
                if row.get(field) is None:continue
                amount=Decimal(str(row[field]));require(amount.is_finite(),'Nonfinite monetary export.')
                row[field]=format(amount.normalize(),'f')
    # Preserve scholarship strings, including percentage/range values, literally.
    return value

def dated_status(review,today):
    checked=date.fromisoformat(review['assessment_date']);expiry=checked+timedelta(days=review['evidence_max_age_days'])
    return dict(run_date=today.isoformat(),evidence_expires_on=expiry.isoformat(),evidence_recheck_required=not checked<=today<=expiry,sources_refreshed_by_command=False,
                january_application_guidance_status='before_recommended_date_not_capacity_confirmation' if today<date(2026,11,13) else 'recommended_date_today_check_capacity' if today==date(2026,11,13) else 'recommended_date_passed_capacity_confirmation_required',
                status=review['status'] if checked<=today<=expiry else 'evidence_recheck_required')

def load_review(root):
    base=Path(root)/REL;loaded={}
    require(set(PINS)=={'database-export.json','review.json','facts.json'},'Incomplete review pins.')
    for name,sha in PINS.items():
        p=base/name;require(not p.is_symlink(),'Symlink evidence rejected: '+name);raw=p.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==sha,'Reviewed file changed: '+name)
        loaded[name]=json.loads(raw.decode('utf-8'))
    review=loaded['review.json'];baseline=loaded['database-export.json'];facts=loaded['facts.json']
    ids=[c['course_id'] for c in baseline['courses']]
    require(baseline['university_id']=='UK015' and len(ids)==len(set(ids))==106,'Exact106-course export required.')
    require(all(c['university_id']=='UK015' and c['is_active'] for c in baseline['courses']),'University/active scope changed.')
    require(len(baseline['tuitions'])==212 and Counter(t['residency'] for t in baseline['tuitions'])=={'INTL':106,'EU':106},'Initial tuition inventory changed.')
    require(not baseline['sources'] and not baseline['tuition_update_audits'],'Unexpected initial receipts.')
    require(len(baseline['scholarships'])==2 and not baseline['scholarship_rules'] and not baseline['deposit_policies'],'Initial funding inventory changed.')
    require({r['course_id'] for r in review['records']}==set(ids) and len(review['records'])==106,'Review partition changed.')
    require(dict(Counter(r['classification'] for r in review['records']))==review['classification_counts'],'Review counts changed.')
    require(len(review['catalogue'])==346,'Full reviewed catalogue required.')
    for key,src in review['sources'].items():
        redirects={'captures/undergraduate-pathway-in-business-and-management-brunel-pathway-college':'https://pathway.brunel.ac.uk/study/undergraduate/business-management/', 'captures/undergraduate-pathway-in-computer-science-brunel-pathway-college':'https://pathway.brunel.ac.uk/study/undergraduate/information-computer-science/'}
        require(src['status']==200 and src['final_url']==redirects.get(key,src['url']),'Source status or redirect changed: '+key)
        require(urlparse(src['url']).hostname in {'www.brunel.ac.uk','brunel.ac.uk','pathway.brunel.ac.uk'},'Unofficial evidence host.')
        p=base/src['file'];require(p.resolve().is_relative_to(base.resolve()) and not p.is_symlink(),'Unsafe source path.')
        raw=p.read_bytes();require(hashlib.sha256(raw).hexdigest()==src['sha256'],'Source bytes changed: '+key)
        if key in facts:require(parse_course(raw)==facts[key],'Course factual extraction differs: '+key)
    for row in review['records']:
        require(all(key in review['sources'] for key in row['source_keys']),'Missing linked source.')
        if row['current_source_key'] in facts:require(row['current_course']==facts[row['current_source_key']],'Record/course binding changed.')
        require(not any(row[k] for k in ('approved_for_import','eligible_for_current_comparison','retirement_authorized','applicant_award_confirmed','applicant_deposit_quote')),'Review cannot approve imports/quotes/retirement.')
        for fee in row['documentary_fee_observations']:
            require(not fee['applies_to_stored_intake'] and not fee['applicant_quote_approved'] and fee['basis']=='annual_tuition','Cross-intake or programme-total quote rejected.')
        candidate=row['documentary_next_intake_candidate']
        if candidate:
            require(candidate['academic_year']=='2027/28' and candidate['start_month']=='September' and candidate['start_year']==2027,'Candidate year/month changed.')
            require(candidate['requires_intake_change_approval'] and not candidate['scholarship_deduction_approved'] and not candidate['numeric_applicant_deposit_approved'],'Candidate cannot activate funding.')
            require(any(f['academic_year']=='2027/28' and f['amount_gbp']==candidate['gross_annual_tuition_gbp'] for f in row['documentary_fee_observations']),'Candidate exact fee mismatch.')
    require(sum(r['documentary_next_intake_candidate'] is not None for r in review['records'])==41,'Documentary41 partition changed.')
    require(not any(review[k] for k in ('actionable_import_proposals','retirements','database_changes','combined_register_changed','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','retained_brunel_fee_receipts')),'Read-only review flags changed.')
    return review,baseline
