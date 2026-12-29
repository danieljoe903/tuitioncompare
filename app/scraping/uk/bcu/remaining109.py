"""Read-only exact identity/admissions observations. No imports, pricing or retirement."""
import hashlib,json,re
from pathlib import Path
from datetime import date,timedelta
from .january4 import Tree,Node,one
REL='data/universities/uk/bcu/remaining109-review'
REVIEW_SHA='4e698eae3376dd215f8fa09d58aee878fdb3655a212ddb8f22c46a125f19f553'
def observe(blob):
    root=Tree(blob.decode('utf-8-sig')).root
    heading=one([n for n in root.all('h1') if 'footer-column__h1' not in n.attrs.get('class','').split()],'course heading').text()
    facts={}
    for box in root.all(cls='course__key-info__list'):
        for li in box.children:
            if not isinstance(li,Node) or li.tag!='li':continue
            title=li.all(cls='title');value=li.all(cls='value')
            if len(title)==1 and len(value)==1:facts[title[0].text()]=value[0].text()
    extras=' '.join(n.text() for n in root.all(id='courseKeyInfoExtras'))
    panels=root.all(id='int-students');options=[]
    if len(panels)>1:raise ValueError('Ambiguous international fee/application panel.')
    for panel in panels:
        for group in panel.all(cls='table-rows'):
            award=start=''
            for row in group.children:
                if not isinstance(row,Node):continue
                cls=row.attrs.get('class','').split()
                if 'course-fees-table__summary' in cls:
                    for n in row.all('p'):
                        t=n.text()
                        if t.startswith('Award:'):award=t.split(':',1)[1].strip()
                        if t.startswith('Starting:'):start=t.split(':',1)[1].strip()
                if 'course-fees-table__mode-row' not in cls:continue
                mode=one(row.all(cls='mode'),'mode').text();duration=one(row.all(cls='duration'),'duration').text();form=None;forms=row.all('form')
                if len(forms)>1:raise ValueError('Ambiguous application forms.')
                if forms:
                    f=forms[0];inputs=[n for n in f.all('input') if n.attrs.get('name')]
                    if len({n.attrs['name'] for n in inputs})!=len(inputs):raise ValueError('Duplicate application identifier.')
                    form=dict(action=f.attrs.get('action'),method=f.attrs.get('method'),hidden_fields={n.attrs['name']:n.attrs.get('value','') for n in inputs})
                links=[dict(label=n.text(),url=n.attrs['href']) for n in row.all('a') if n.attrs.get('href')]
                options.append(dict(award=award,starting=start,mode=mode,duration=duration,application_form=form,application_links=links))
    phrases=[]
    for n in root.all('p'):
        t=n.text()
        if len(t)<1000 and re.search(r'not (?:currently )?(?:accept|available|open)|suspend|previously known|formerly|renamed|international students.*contact|supervis|late application|application deadline',t,re.I) and t not in phrases:phrases.append(t)
    return dict(heading=heading,facts=facts,international_label='open to international students' in extras.casefold(),international_restriction_explicit=any('not available to international students' in p.text().casefold() for p in panels),key_info_extras=extras,international_options=options,review_phrases=phrases)

def load_review(root):
    folder=Path(root)/REL;blob=(folder/'review.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=REVIEW_SHA:raise ValueError('Remaining109 manifest changed; re-review evidence and code together.')
    r=json.loads(blob)
    if r['assessed']!=109 or len(r['records'])!=109 or len({x['course_id'] for x in r['records']})!=109:raise ValueError('Expected exactly109 original unresolved identities.')
    for key,s in r['sources'].items():
        if s['error']:continue
        for f,h in [('file','sha256'),('text_file','text_sha256')]:
            p=folder/s[f]
            if folder.resolve() not in p.resolve().parents or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=s[h]:raise ValueError('Remaining109 source changed/missing: '+key)
    for x in r['records']:
        if any(x[k] for k in ['approved_for_import','eligible_for_current_comparison','retirement_authorized','exact_stored_intake_confirmed_open']):raise ValueError('Review cannot activate imports, quotes or retirement.')
        for ev in x['current_course_observations']:
            s=r['sources'][ev['source_key']]
            if s['error'] or observe((folder/s['file']).read_bytes())!=ev['observation']:raise ValueError('Current course observation changed: '+x['course_id'])
    if any(r[k] for k in ['actionable_import_proposals','retirements','database_changes','api_changes','combined_register_changed']):raise ValueError('Remaining109 review must stay read-only.')
    return r

def dated_status(r,today):
    checked=date.fromisoformat(r['assessment_date']);fresh=checked<=today<=checked+timedelta(days=r['evidence_max_age_days'])
    return dict(run_date=today.isoformat(),evidence_recheck_required=not fresh,status='reviewed_with_outstanding_cases' if fresh else 'evidence_recheck_required',sources_rechecked_live_during_command=False)
