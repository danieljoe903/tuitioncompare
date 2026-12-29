"""Documentary September review only. No imports and no application-window inference."""
import hashlib,json,re
from pathlib import Path
from datetime import date,timedelta
from decimal import Decimal
from .january4 import Tree,Node,one
REL='data/universities/uk/bcu/september71-fees'
REVIEW_SHA='97e4a55aab41216e5acef9afe446a475c20183fab57a15a51b541e5490e72ded'
def months(text):
    m=re.fullmatch(r'(\d+)\s*(year|years|month|months)',text.strip(),re.I)
    if not m:raise ValueError('Ambiguous standard duration.')
    return int(m[1])*(12 if m[2].lower().startswith('year') else 1)
def options(blob):
    root=Tree(blob.decode('utf-8-sig')).root;heading=one([n for n in root.all('h1') if 'footer-column__h1' not in n.attrs.get('class','').split()],'course heading').text();panel=one(root.all(id='int-students'),'international panel')
    if 'first year of study' not in panel.text().lower():raise ValueError('Annual first-year fee basis missing.')
    result=[]
    for group in panel.all(cls='table-rows'):
        award=start=''
        for row in group.children:
            if not isinstance(row,Node):continue
            cls=row.attrs.get('class','').split()
            if 'course-fees-table__summary' in cls:
                for n in row.all('p'):
                    text=n.text()
                    if text.startswith('Award:'):award=text.split(':',1)[1].strip()
                    if text.startswith('Starting:'):start=text.split(':',1)[1].strip()
            if 'course-fees-table__mode-row' not in cls:continue
            mode=one(row.all(cls='mode'),'mode').text();duration=one(row.all(cls='duration'),'duration').text();fee=one(row.all(cls='fees'),'fee').text();m=re.fullmatch(r'£([0-9,]+(?:\.[0-9]{2})?) in (\d{4}/\d{2})',fee)
            forms=row.all('form');form=None
            if len(forms)>1:raise ValueError('Ambiguous application forms.')
            if forms:
                inputs=[n for n in forms[0].all('input') if n.attrs.get('name')]
                if len({n.attrs['name'] for n in inputs})!=len(inputs):raise ValueError('Duplicate application identifiers.')
                form=dict(action=forms[0].attrs.get('action'),method=forms[0].attrs.get('method'),hidden_fields={n.attrs['name']:n.attrs.get('value','') for n in inputs})
            links=[dict(label=n.text(),url=n.attrs['href']) for n in row.all('a') if n.attrs.get('href')]
            result.append(dict(award=award,starting=start,mode=mode,duration=duration,amount=str(Decimal(m[1].replace(',','')).quantize(Decimal('.01'))) if m else None,currency='GBP' if m else None,academic_year=m[2] if m else None,fee_text=fee,application_form=form,application_links=links))
    return heading,result

def route_status(o):
    if o['application_form']:
        f=o['application_form']
        if f['action']!='/IppGateway/Apply' or f['method'].lower()!='post' or not {'mcr','seq'}<=set(f['hidden_fields']):raise ValueError('Unreviewed direct application endpoint.')
        return 'direct_application_option_advertised_international_dates_unpublished'
    labels=' '.join(x['label'].lower() for x in o['application_links'])
    if 'register interest' in labels:return 'register_interest_only_not_application_open_evidence'
    if o['application_links'] and all(x['url'].startswith('https://www.ucas.com/') and 'studyYear=2027' in x['url'] and 'apply' in x['label'].lower() for x in o['application_links']):return 'ucas_2027_link_advertised_individual_international_window_unconfirmed'
    return 'exact_application_route_unconfirmed'

def validate_record(s,blob):
    heading,rows=options(blob)
    if heading!=s['source_heading']:raise ValueError('Course identity heading changed.')
    selected=one([o for o in rows if o['award']==s['qualification'] and o['starting']=='Sep 2027' and o['mode']=='Full Time' and months_safe(o['duration'])==s['duration_months']],'exact September international option')
    for k in ['amount','currency','academic_year','application_form','application_links']:
        if selected[k]!=s['exact_option'][k]:raise ValueError('Exact September fee/application '+k+' changed.')
    if s['documentary_fee_status']=='exact_annual_fee_observed':
        if selected['amount'] is None or selected['academic_year']!='2027/28':raise ValueError('Exact 2027/28 annual fee is unpublished or different.')
    elif selected['amount'] is not None or selected['fee_text']!=s['exact_option']['fee_text']:raise ValueError('Unpublished fee scope changed; re-review before quoting.')
    if route_status(selected)!=s['application_status']:raise ValueError('Application mechanism changed.')
    return selected

def months_safe(text):
    try:return months(text)
    except ValueError:return None

def load_review(root):
    folder=Path(root)/REL;blob=(folder/'review.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=REVIEW_SHA:raise ValueError('September71 manifest changed; re-review evidence and code together.')
    r=json.loads(blob)
    if r['assessed']!=71 or len(r['records'])!=71 or len({s['course_id'] for s in r['records']})!=71:raise ValueError('Expected exactly 71 reviewed identities.')
    for key,s in r['sources'].items():
        if s['error']:continue
        for f,h in [('file','sha256'),('text_file','text_sha256')]:
            p=folder/s[f]
            if folder.resolve() not in p.resolve().parents or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=s[h]:raise ValueError('September source changed/missing: '+key)
    funding=(folder/'funding-review.json').read_bytes()
    if hashlib.sha256(funding).hexdigest()!=r['funding_review_sha256']:raise ValueError('September funding review changed.')
    for s in r['records']:
        validate_record(s,(folder/r['sources'][s['source_key']]['file']).read_bytes())
        if s['approved_for_import'] or s['eligible_for_current_comparison']:raise ValueError('Read-only review cannot activate imports/quotes.')
    if any(r[k] for k in ['actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','database_changes','api_changes','combined_register_changed']):raise ValueError('September review must remain read-only.')
    return r,json.loads(funding)

def dated_status(r,today):
    checked=date.fromisoformat(r['assessment_date']);fresh=checked<=today<=checked+timedelta(days=r['evidence_max_age_days'])
    return dict(run_date=today.isoformat(),evidence_recheck_required=not fresh,international_deadline_publication_recheck_due=today>=date(2027,2,1),sources_rechecked_live_during_command=False,status='fees_reviewed_with_application_and_funding_holds' if fresh else 'evidence_recheck_required',individual_application_scope_confirmed=False)
