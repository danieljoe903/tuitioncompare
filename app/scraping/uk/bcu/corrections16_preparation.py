"""Pinned before/after proposals only. This module never writes to a database."""
import hashlib,json
from datetime import date,timedelta
from pathlib import Path
from . import remaining109 as R,september71 as S
REL='data/universities/uk/bcu/corrections16-preparation'
PLAN_SHA='561ac32165882dc74258e480054b572f862534ad14aac89927ef57cbf1657069'
ALLOWED={'title','course_url','start_year','start_month','intake_months','duration'}
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def validate_course(s,blob):
    current=R.observe(blob)
    if current!=s['course_observation']:raise ValueError('Exact identity, intake, mode, duration or application source changed.')
    heading,opts=S.options(blob)
    matches=[o for o in opts if o['award']==s['selected_option']['award'] and o['starting']==s['selected_option']['starting'] and o['mode']==s['selected_option']['mode'] and o['duration']==s['selected_option']['duration']]
    if len(matches)!=1 or matches[0]!=s['selected_option']:raise ValueError('Exact course option, fee or application mapping changed.')
    return matches[0]
def load_plan(root):
    folder=Path(root)/REL;blob=(folder/'plan.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=PLAN_SHA:raise ValueError('Corrections16 plan changed; re-review code/evidence together.')
    p=json.loads(blob)
    if p['assessed']!=16 or len(p['records'])!=16 or len({s['course_id'] for s in p['records']})!=16:raise ValueError('Expected exact16 candidate IDs.')
    for k,s in p['sources'].items():
        if s['error']:raise ValueError('Required preparation source unavailable: '+s['url'])
        for field,sha in [('file','sha256'),('text_file','text_sha256')]:
            f=folder/s[field]
            if folder.resolve() not in f.resolve().parents or f.is_symlink() or hashlib.sha256(f.read_bytes()).hexdigest()!=s[sha]:raise ValueError('Corrections16 evidence changed/missing: '+k)
    for s in p['records']:
        check={k:v for k,v in s.items() if k!='proposal_sha256'}
        if digest(check)!=s['proposal_sha256']:raise ValueError('Candidate proposal binding changed.')
        changes=s['proposed_course_changes']
        if not set(changes)<=ALLOWED or s['before_course']['course_id']!=s['course_id']:raise ValueError('Proposal attempts another identity or non-course mutation.')
        if {**s['before_course'],**changes}!=s['after_course']:raise ValueError('Course proposal before/after differs from its reviewed changes.')
        validate_course(s,(folder/p['sources'][s['course_source_key']]['file']).read_bytes())
        for key,expected in s['required_redirects'].items():
            if p['sources'][key]['final_url']!=expected:raise ValueError('Official legacy URL no longer maps to the reviewed target.')
        if s['approved_for_import'] or s['eligible_for_current_comparison'] or s['scholarship_deduction_approved'] or s['numeric_deposit_approved']:raise ValueError('Preparation cannot activate quotes or imports.')
    return p

def dated_status(p,today):
    checked=date.fromisoformat(p['assessment_date']);fresh=checked<=today<=checked+timedelta(days=p['evidence_max_age_days'])
    from .january4 import application_status
    # Same published January table; this never supplies a May/September deadline.
    windows={'assessment_date':p['assessment_date'],'evidence_max_age_days':p['evidence_max_age_days'],'application_windows':p['january_application_windows']}
    return dict(run_date=today.isoformat(),evidence_recheck_required=not fresh,january_MBA_deadline_status={k:application_status(windows,k,today) for k in windows['application_windows']},May2027_individual_application_window_confirmed=False,September2027_individual_application_window_confirmed=False,sources_rechecked_live_during_command=False,status='guarded_preparation_completed_no_imports' if fresh else 'preparation_evidence_recheck_required')
