"""Exact41 owned receipts, complete106-row reconciliation and historical normalization."""
import copy,json,hashlib
from pathlib import Path
from datetime import date,datetime
from zoneinfo import ZoneInfo
from app.scraping.uk.brunel import september41 as E,review106 as Initial
OWNER='brunel_september41_v1'
INTAKE=date(2027,9,1)
SOURCE_FIELDS=('academic_year','source_url','source_course_code','source_course_name','fee_basis','student_contribution','published_total','raw_fees')
COURSE_FIELDS=('start_year','start_month','intake_months','duration','course_url')
METHODS={'live_projection_matched','reviewed_capture_after_network_failure','reviewed_capture_after_http_403','reviewed_capture_after_http_429'}
def today_local():return datetime.now(ZoneInfo('Africa/Lagos')).date()
def load_plan(root):
    raw=(Path(root)/E.REL/'plan.json').read_bytes();E.require(hashlib.sha256(raw).hexdigest()==E.PLAN_SHA,'Brunel41 plan changed.')
    return E.validate_plan(json.loads(raw.decode('utf-8')))
def baseline(root):
    raw=(Path(root)/Initial.REL/'database-export.json').read_bytes();E.require(hashlib.sha256(raw).hexdigest()==Initial.PINS['database-export.json'],'Original106 export changed.')
    return json.loads(raw.decode('utf-8'))
def initial_tuition(base,cid):
    rows=[r for r in base['tuitions'] if r['course_id']==cid and r['residency']=='INTL'];E.require(len(rows)==1,'Expected exact international tuition row: '+cid)
    return rows[0]
def before_state(row,base):return dict(course=row['before_course'],tuition=initial_tuition(base,row['course_id']))
def wanted_tuition(row,base):return dict(initial_tuition(base,row['course_id']),tuition_fee=row['gross_annual_tuition_gbp'],currency='GBP',scholarship='0.00',tuition_deposit=None,scholarship_source_id=None)
def stamp(plan,checks):
    return dict(checked_on=plan['assessment_date'],expires_on=plan['expires_on'],sources={k:dict(url=plan['sources'][k]['url'],sha256=plan['sources'][k]['sha256'],method=v['status']) for k,v in checks.items()})
def evidence_valid(plan,evidence,today,fresh=False):
    try:
        if evidence['checked_on']!=plan['assessment_date'] or evidence['expires_on']!=plan['expires_on'] or set(evidence['sources'])!=set(plan['sources']):return False
        if date.fromisoformat(evidence['checked_on'])>today:return False
        for k,v in evidence['sources'].items():
            if v!={'url':plan['sources'][k]['url'],'sha256':plan['sources'][k]['sha256'],'method':v['method']} or v['method'] not in METHODS:return False
        return not fresh or E.fresh(plan,today) and today<INTAKE
    except (KeyError,TypeError,ValueError):return False

def source_defaults(plan,row,evidence):
    return dict(academic_year='2027/28',source_url=plan['sources'][row['source_key']]['url'],source_course_code=row['course_id'],source_course_name=row['qualification'],fee_basis='tuition_year_1',student_contribution=None,published_total=None,raw_fees=dict(importer=OWNER,plan_sha256=E.PLAN_SHA,initial_export_sha256=Initial.PINS['database-export.json'],proposal_sha256=E.digest(row),course_id=row['course_id'],intake_year=2027,intake_month='September',academic_year='2027/28',study_mode='full_time',delivery='on_campus',duration=row['proposed_course']['duration'],study_year=1,work_placement=False,gross_annual_tuition_gbp=row['gross_annual_tuition_gbp'],exact_application_link=row['exact_application_link'],scholarship_schemes=[s['scheme'] for s in row['conditional_net_previews']],scholarship_questions_sha256=E.QUESTIONS_SHA,funding_holds=plan['funding_holds'],evidence=evidence))
def after_state(plan,row,base,evidence):return dict(course=row['proposed_course'],tuition=wanted_tuition(row,base),source=source_defaults(plan,row,evidence))
def without_time(c):return {k:v for k,v in c.items() if k!='updated_at'}
def norm_tuition(t):
    holder={'university':{},'tuitions':[t],'scholarships':[]}
    return Initial.normalise_snapshot(holder)['tuitions'][0]
def inspect(snapshot,plan,base,today):
    """Return state and an exact reconstructed initial export; never conceal drift."""
    normal=copy.deepcopy(snapshot);sources=normal['sources'];audits=normal['tuition_update_audits']
    if not sources and not audits:
        E.require(Initial.normalise_snapshot(normal)==Initial.normalise_snapshot(base),'Brunel initial database/export scope drift; refusing overwrite.')
        return 'ready',normal
    E.require(len(sources)==len(audits)==41,'Partial/foreign Brunel ownership or audit scope; no overwrite.')
    courses={c['course_id']:c for c in normal['courses']};tuitions={t['id']:t for t in normal['tuitions']};owned_ids=set()
    for row in plan['records']:
        cid=row['course_id'];tid=initial_tuition(base,cid)['id'];ss=[s for s in sources if s['tuition_id']==tid];aa=[a for a in audits if a['tuition_id']==tid and a['course_identifier']==cid and a['residency']=='INTL']
        E.require(len(ss)==len(aa)==1,cid+': ownership/audit missing or ambiguous.')
        src=ss[0];ev=src.get('raw_fees',{}).get('evidence')
        E.require(evidence_valid(plan,ev,today),cid+': receipt provenance/evidence changed.')
        wanted=after_state(plan,row,base,ev)
        E.require(without_time(courses[cid])==without_time(wanted['course']),cid+': imported course changed.')
        E.require(norm_tuition(tuitions[tid])==norm_tuition(wanted['tuition']),cid+': imported tuition changed.')
        E.require({k:src[k] for k in SOURCE_FIELDS}==wanted['source'],cid+': owned source changed.')
        E.require(aa[0]['before']==before_state(row,base) and aa[0]['after']==wanted,cid+': import audit differs.')
        owned_ids.add(cid);courses[cid].update(row['before_course']);tuitions[tid].update(initial_tuition(base,cid))
    E.require(owned_ids==E.IDS,'Owned41 IDs differ.')
    normal['sources']=[];normal['tuition_update_audits']=[]
    E.require(Initial.normalise_snapshot(normal)==Initial.normalise_snapshot(base),'Protected Brunel scope changed, including remaining65/EU/funding/history.')
    return 'already_imported',normal

def read_state(root,today):
    from app.management.commands.audit_birkbeck_handoff import export_school
    from django.db import connection
    from app.scraping.uk.bcu.duplicate_references import readonly
    plan=load_plan(root);base=baseline(root)
    with connection.execute_wrapper(readonly):
        snapshot=export_school('UK015')
        from app.scraping.uk.brunel.owned10 import normalize_to41
        state,_=inspect(normalize_to41(root,snapshot,today),plan,base,today)
    return snapshot,state

def normalize_snapshot(root,snapshot,today):
    from app.scraping.uk.brunel.owned10 import normalize_to41
    return inspect(normalize_to41(root,snapshot,today),load_plan(root),baseline(root),today)[1]
def retained_count(root,today):
    snapshot,state=read_state(root,today)
    return len(snapshot['sources']) if state=='already_imported' else 0
