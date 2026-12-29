"""Pinned documentary assessment only. This module cannot import course/fee data."""
import hashlib,json
from pathlib import Path
from collections import Counter
from datetime import date,timedelta
REL='data/universities/uk/birkbeck/remaining32-review'
REVIEW_SHA='75e65f76f6d90d78f50d165e4cd7a24e26d204ea8b7cb1c975e1504042f5be27'
def load_review(root):
    folder=Path(root)/REL;blob=(folder/'review.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=REVIEW_SHA:raise ValueError('Remaining32 review manifest changed; review evidence and code together.')
    r=json.loads(blob);ids=[x['course_id'] for x in r['records']]
    if len(ids)!=32 or len(set(ids))!=32 or set(ids)!={x['course_id'] for x in r['baseline']}:raise ValueError('Expected exactly 32 distinct pending identities.')
    if any(x['is_active'] is not True for x in r['baseline']):raise ValueError('Inactive baseline course present in active pending scope.')
    if dict(Counter(x['assessment'] for x in r['records']))!=r['assessment_counts'] or dict(Counter(x['group'] for x in r['records']))!=r['group_counts']:raise ValueError('Review counts disagree.')
    if r['actionable_import_proposals'] or r['database_changes'] or r['combined_register_changed']:raise ValueError('Read-only review cannot authorize imports or register changes.')
    for key,s in r['sources'].items():
        if s['error']:continue
        for f,sha in [('file','sha256'),('text_file','text_sha256')]:
            if f not in s:continue
            p=folder/s[f]
            if folder.resolve() not in p.resolve().parents or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=s[sha]:raise ValueError('Source checksum changed: '+key)
    for x in r['records']:
        if x['approved_for_import'] or x['eligible_for_current_comparison'] or x['retirement_authorized']:raise ValueError('Unresolved route cannot become eligible through review.')
        if any(k not in r['sources'] for k in x['source_keys']):raise ValueError('Missing record evidence dependency.')
        if x.get('candidate_intake'):
            c=x['candidate_intake'];s=r['sources'][c['source_key']]
            if s['error']:raise ValueError('Research fee observation lacks successful capture.')
            text=(folder/s['text_file']).read_text(encoding='utf-8')
            if ' '.join(c['fee_block'].split()) not in ' '.join(text.split()) or 'To be confirmed' not in c['fee_block'] or 'Academic year 2027-28' not in c['fee_block'] or 'October 2027' not in c['fee_block']:raise ValueError('Exact research fee block mismatch.')
            if not c['application_links'] or any(a not in s['application_links'] for a in c['application_links']):raise ValueError('Research application link mismatch.')
    return r

def window_status(window,today):
    if today<date.fromisoformat(window['applications_open']):return 'not_yet_open'
    if today>date.fromisoformat(window['applications_close']):return 'application_deadline_passed'
    return 'within_published_application_window'

def dated_status(r,today):
    assessed=date.fromisoformat(r['assessment_date']);fresh=assessed<=today<=assessed+timedelta(days=r['evidence_max_age_days'])
    return dict(run_date=today.isoformat(),evidence_recheck_required=not fresh,
        partner_application_status={k:window_status(r['partner_scope'][k],today) for k in ['april2027','october2027']},
        january_deadline_status={k:('application_deadline_passed' if today>date.fromisoformat(r['january_deadline_policy'][k]['applications_close']) else 'before_published_application_deadline') for k in ['student_visa_main','student_visa_pre_cas_checks']},
        sources_rechecked_live_during_command=False,
        scope_note='Published windows concern candidate routes; no stored course is rolled into another intake. Evidence age remains separate from calendar deadlines.')
