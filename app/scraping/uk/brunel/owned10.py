"""Ten exact receipts layered over41 existing owned receipts; no hidden scope drift."""
import copy
import hashlib
import json
from datetime import date
from pathlib import Path
from app.scraping.uk.brunel import guarded10_preparation as G, owned41 as Prior

OWNER='brunel_guarded10_v1'
IDS=G.IDS
INTAKE=date(2027,9,1)
SOURCE_FIELDS=Prior.SOURCE_FIELDS
COURSE_FIELDS=(*Prior.COURSE_FIELDS,'work_placement')
METHODS=Prior.METHODS
today_local=Prior.today_local

def load_plan(root):
    # Receipt/API checks verify pinned JSON without reparsing public HTML on each request.
    root=Path(root);folder=root/G.REL;path=folder/'plan.json'
    G.require(not path.is_symlink(),'Symlink ten-option plan rejected.')
    raw=path.read_bytes();G.require(hashlib.sha256(raw).hexdigest()==G.PLAN_SHA,'Ten-option plan changed.')
    plan=json.loads(raw);rp=root/G.R.REL/'review.json';review_raw=rp.read_bytes()
    G.require(not rp.is_symlink() and hashlib.sha256(review_raw).hexdigest()==G.R.REVIEW_SHA,'Remaining65 review changed.')
    q=folder/'scholarship_questions.json';G.require(not q.is_symlink() and hashlib.sha256(q.read_bytes()).hexdigest()==plan['questions_sha256'],'Saved ten-option scholarship questions changed.')
    return G.validate(plan,Prior.baseline(root),json.loads(review_raw),Prior.load_plan(root))

def before_state(row,base):
    return dict(course=row['before_course'],tuition=Prior.initial_tuition(base,row['course_id']))

def wanted_tuition(row,base):
    return dict(Prior.initial_tuition(base,row['course_id']),tuition_fee=row['gross_annual_tuition_gbp'],currency='GBP',scholarship='0.00',tuition_deposit=None,scholarship_source_id=None)

def stamp(plan,checks):
    return dict(checked_on=plan['assessment_date'],expires_on=plan['expires_on'],sources={k:dict(url=plan['sources'][k]['url'],sha256=plan['sources'][k]['sha256'],captured_on=plan['sources'][k]['captured_at'][:10],method=v['status']) for k,v in checks.items()})

def evidence_valid(plan,evidence,today,fresh=False):
    try:
        if evidence['checked_on']!=plan['assessment_date'] or evidence['expires_on']!=plan['expires_on'] or set(evidence['sources'])!=set(plan['sources']):return False
        if date.fromisoformat(evidence['checked_on'])>today:return False
        for k,v in evidence['sources'].items():
            if v!={'url':plan['sources'][k]['url'],'sha256':plan['sources'][k]['sha256'],'captured_on':plan['sources'][k]['captured_at'][:10],'method':v['method']} or v['method'] not in METHODS:return False
        return not fresh or G.fresh(plan,today) and today<INTAKE
    except (KeyError,TypeError,ValueError):return False

def source_defaults(plan,row,evidence):
    return dict(academic_year='2027/28',source_url=plan['sources'][row['source_key']]['url'],source_course_code=row['course_id'],source_course_name=row['qualification'],fee_basis='tuition_year_1',student_contribution=None,published_total=None,
                raw_fees=dict(importer=OWNER,plan_sha256=G.PLAN_SHA,prior41_plan_sha256=plan['owned41_plan_sha256'],proposal_sha256=G.E.digest(row),course_id=row['course_id'],intake_year=2027,intake_month='September',academic_year='2027/28',study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],study_year=1,work_placement=row['work_placement'],gross_annual_tuition_gbp=row['gross_annual_tuition_gbp'],exact_application_link=row['exact_application_link'],scholarship_schemes=[s['scheme'] for s in row['conditional_net_previews']],scholarship_questions_sha256=plan['questions_sha256'],funding_holds=plan['funding_holds'],evidence=evidence))

def after_state(plan,row,base,evidence):
    return dict(course=row['proposed_course'],tuition=wanted_tuition(row,base),source=source_defaults(plan,row,evidence))

def normalize_to41(root,snapshot,today):
    """Validate Medicine and ten-option receipts before checking the original 41."""
    from .owned_medicine import normalize_to51
    snapshot = normalize_to51(root, snapshot, today)
    sources=[s for s in snapshot['sources'] if s.get('raw_fees',{}).get('importer')==OWNER]
    audits=[a for a in snapshot['tuition_update_audits'] if a.get('course_identifier') in IDS]
    if not sources and not audits:return copy.deepcopy(snapshot)
    G.require(len(sources)==len(audits)==10,'Partial/foreign ten-option receipt scope; no overwrite.')
    plan=load_plan(root);base=Prior.baseline(root);normal=copy.deepcopy(snapshot)
    courses={c['course_id']:c for c in normal['courses']};tuitions={t['id']:t for t in normal['tuitions']}
    source_ids=set();audit_tuitions=set()
    for row in plan['records']:
        cid=row['course_id'];tid=Prior.initial_tuition(base,cid)['id']
        ss=[s for s in sources if s['tuition_id']==tid];aa=[a for a in audits if a['tuition_id']==tid and a['course_identifier']==cid and a['residency']=='INTL']
        G.require(len(ss)==len(aa)==1,'Missing/ambiguous ten-option receipt: '+cid)
        src=ss[0];ev=src['raw_fees'].get('evidence');G.require(evidence_valid(plan,ev,today),'Ten-option evidence provenance changed: '+cid)
        expected=after_state(plan,row,base,ev)
        G.require(Prior.without_time(courses[cid])==Prior.without_time(expected['course']),'Imported ten-option course changed: '+cid)
        G.require(Prior.norm_tuition(tuitions[tid])==Prior.norm_tuition(expected['tuition']),'Imported ten-option tuition changed: '+cid)
        G.require({k:src[k] for k in SOURCE_FIELDS}==expected['source'],'Imported ten-option source changed: '+cid)
        G.require(aa[0]['before']==before_state(row,base) and aa[0]['after']==expected,'Imported ten-option audit changed: '+cid)
        source_ids.add(src['id']);audit_tuitions.add(tid);courses[cid].update(row['before_course']);tuitions[tid].update(Prior.initial_tuition(base,cid))
    normal['sources']=[s for s in normal['sources'] if s['id'] not in source_ids]
    normal['tuition_update_audits']=[a for a in normal['tuition_update_audits'] if a.get('tuition_id') not in audit_tuitions]
    return normal

def inspect(root,snapshot,today):
    stripped=normalize_to41(root,snapshot,today)
    state,_=Prior.inspect(stripped,Prior.load_plan(root),Prior.baseline(root),today)
    G.require(state=='already_imported','Original41 Brunel receipts must be imported first.')
    return 'already_imported' if len(snapshot['sources']) in (51, 52, 53, 54, 55, 56) else 'ready'

def read_state(root,today):
    from django.db import connection
    from app.management.commands.audit_birkbeck_handoff import export_school
    from app.scraping.uk.bcu.duplicate_references import readonly
    with connection.execute_wrapper(readonly):snapshot=export_school('UK015')
    return snapshot,inspect(root,snapshot,today)
