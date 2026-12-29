"""Pinned read-only intake review. No model or network operations."""
import copy,hashlib,json,re
from decimal import Decimal
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
REL='data/universities/uk/bcu/intakes184'
REVIEW_SHA='7437c3561079709bc38a50f8d0eb3ba4b72bbb8d6e1aa700b85a5a93ba155bf0'
def duration_months(text):
    m=re.search(r'(\d+)\s*(year|month)',text,re.I)
    return int(m.group(1))*(12 if m.group(2).lower()=='year' else 1) if m else None

def load_review(root):
    folder=Path(root)/REL;blob=(folder/'review.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=REVIEW_SHA:raise ValueError('BCU review manifest changed; review code/evidence together.')
    r=json.loads(blob);snapshot_blob=(folder/'database-export.json').read_bytes()
    if hashlib.sha256(snapshot_blob).hexdigest()!=r['original_export_sha256']:raise ValueError('BCU original export checksum changed.')
    snapshot=json.loads(snapshot_blob);records=r['records'];ids=[x['course_id'] for x in records]
    if len(ids)!=184 or len(set(ids))!=184 or set(ids)!={c['course_id'] for c in snapshot['courses']}:raise ValueError('Expected exactly 184 exported BCU identities.')
    if snapshot['university_id']!='UK012' or len(snapshot['tuitions'])!=358 or snapshot['sources']:raise ValueError('Unexpected original inventory/provenance scope.')
    if dict(Counter(x['classification'] for x in records))!=r['classification_counts']:raise ValueError('BCU classification counts disagree.')
    if sum(x['fee_review_candidate'] for x in records)!=75:raise ValueError('Expected 75 advertised candidates, not fee imports.')
    for key,s in r['sources'].items():
        if s['error']:continue
        for field,sha in [('html_file','sha256'),('text_file','text_sha256')]:
            p=folder/s[field]
            if folder.resolve() not in p.resolve().parents or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=s[sha]:raise ValueError('BCU source checksum changed: '+key)
    for x in records:
        if x['approved_for_import'] or x['eligible_for_current_comparison'] or x['retirement_authorized']:raise ValueError('Initial review cannot approve fees, quotes or retirement.')
        if any(k not in r['sources'] for k in x['source_keys']):raise ValueError('Missing course evidence dependency.')
        if x['fee_review_candidate']:
            if len(x['candidate_options'])!=1:raise ValueError('Ambiguous candidate option.')
            o=x['candidate_options'][0];s=r['sources'][o['source_key']]
            if s['error'] or o['mode']!='Full Time' or duration_months(o['duration'])!=duration_months(x['stored_intake']['duration']) or not (o['application_form'] or o['application_links']):raise ValueError('Candidate mode/duration/application evidence mismatch.')
            if o['starting'] not in {'Jan 2027','Sep 2027'}:raise ValueError('Wrong next-intake candidate.')
            # These remain unverified regardless of the presence of an application form.
            if x['stored_intake']['year']!=2026:raise ValueError('Original intake unexpectedly rolled forward.')
    if r['actionable_import_proposals'] or r['database_changes'] or r['combined_register_changed'] or r['api_changes']:raise ValueError('Initial review must remain read-only.')
    return r,snapshot

def dated_status(r,today):
    assessed=date.fromisoformat(r['assessment_date']);fresh=assessed<=today<=assessed+timedelta(days=r['evidence_max_age_days'])
    status={}
    for key,window in r['admissions']['january2027'].items():
        last=date.fromisoformat(window['applications_close']);status[key]='before_published_application_date' if today<last else 'deadline_today_confirm_time_and_capacity' if today==last else 'published_application_date_passed'
    return dict(run_date=today.isoformat(),evidence_recheck_required=not fresh,january2027_deadline_status=status,sources_rechecked_live_during_command=False,status='intake_review_in_progress' if fresh else 'intake_review_needs_evidence_recheck')

def normalise_snapshot(snapshot):
    """Compare exact numeric values across DB decimal-format representations.

    Do not round, rewrite or normalise arbitrary text/identity fields.
    """
    out=copy.deepcopy(snapshot)
    groups=[([out['university']],['estimated_living_cost','acceptance_rate','graduation_rate','avg_ug_tuition','avg_pg_tuition']),
            (out['tuitions'],['tuition_fee','scholarship','tuition_deposit']),
            (out['scholarships'],['award_value'])]
    for rows,fields in groups:
        for row in rows:
            for field in fields:
                if row.get(field) is None:continue
                number=Decimal(str(row[field]))
                if not number.is_finite():raise ValueError('Non-finite numeric value in original/current export.')
                row[field]=format(number.normalize(),'f')
    return out
