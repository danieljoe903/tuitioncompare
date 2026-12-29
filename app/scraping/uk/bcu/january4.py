"""Documentary January 2027 fee review. Never imports, quotes or submits forms."""
import hashlib,json,re
from decimal import Decimal
from datetime import date,timedelta
from html.parser import HTMLParser
from pathlib import Path
REL='data/universities/uk/bcu/january4-fees'
REVIEW_SHA='5c15253fcae889f73b3b5c95b6d325f104f1a0dd096e1ca76d2880beea822e0c'
class Node:
    def __init__(self,tag='',attrs=()):self.tag=tag;self.attrs=dict(attrs);self.children=[]
    def walk(self):
        yield self
        for c in self.children:
            if isinstance(c,Node):yield from c.walk()
    def all(self,tag=None,cls=None,id=None):return [n for n in self.walk() if (tag is None or n.tag==tag) and (cls is None or cls in n.attrs.get('class','').split()) and (id is None or n.attrs.get('id')==id)]
    def text(self):
        if self.tag in {'script','style','noscript'}:return ''
        return ' '.join(' '.join(c.text() if isinstance(c,Node) else c for c in self.children).split())
class Tree(HTMLParser):
    VOID={'input','img','br','hr','meta','link','source','area','base','col','embed','param','track','wbr'}
    def __init__(self,html):super().__init__(convert_charrefs=True);self.root=Node();self.stack=[self.root];self.feed(html)
    def handle_starttag(self,tag,attrs):
        n=Node(tag,attrs);self.stack[-1].children.append(n)
        if tag not in self.VOID:self.stack.append(n)
    def handle_startendtag(self,tag,attrs):self.stack[-1].children.append(Node(tag,attrs))
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==tag:del self.stack[i:];break
    def handle_data(self,data):self.stack[-1].children.append(data)
def one(items,label):
    if len(items)!=1:raise ValueError('Missing or ambiguous '+label)
    return items[0]
def course_options(blob):
    root=Tree(blob.decode('utf-8-sig')).root;heading=one([n for n in root.all('h1') if 'footer-column__h1' not in n.attrs.get('class','').split()],'course heading').text();panel=one(root.all(id='int-students'),'international panel');options=[]
    if 'first year of study' not in panel.text().lower():raise ValueError('Annual entry-year fee basis is not explicit.')
    for group in panel.all(cls='table-rows'):
        award=start=''
        for row in group.children:
            if not isinstance(row,Node):continue
            classes=row.attrs.get('class','').split()
            if 'course-fees-table__summary' in classes:
                for n in row.all('p'):
                    t=n.text()
                    if t.startswith('Award:'):award=t.split(':',1)[1].strip()
                    if t.startswith('Starting:'):start=t.split(':',1)[1].strip()
            if 'course-fees-table__mode-row' not in classes:continue
            mode=one(row.all(cls='mode'),'study mode').text();duration=one(row.all(cls='duration'),'duration').text();fee=one(row.all(cls='fees'),'international fee').text()
            m=re.fullmatch(r'£([0-9,]+(?:\.[0-9]{2})?) in (\d{4}/\d{2})',fee)
            if not m:raise ValueError('Unrecognised or ambiguous international fee text.')
            form=one(row.all('form'),'application form');inputs=[n for n in form.all('input') if n.attrs.get('name')]
            if len({n.attrs['name'] for n in inputs})!=len(inputs):raise ValueError('Duplicate application identifier fields.')
            hidden={n.attrs['name']:n.attrs.get('value','') for n in inputs}
            options.append(dict(award=award,starting=start,mode=mode,duration=duration,amount=str(Decimal(m.group(1).replace(',','')).quantize(Decimal('.01'))),currency='GBP',academic_year=m.group(2),application_form=dict(action=form.attrs.get('action'),method=form.attrs.get('method'),hidden_fields=hidden)))
    return heading,options

def validate_course(spec,blob):
    heading,options=course_options(blob)
    if heading!=spec['source_heading']:raise ValueError('Exact course heading changed.')
    selected=[o for o in options if o['award']=='MSc' and o['starting']=='Jan 2027' and o['mode']=='Full Time' and re.fullmatch(r'(1 year|12 months)',o['duration'],re.I)]
    o=one(selected,'January MSc one-year full-time option')
    for k in ['amount','currency','academic_year','application_form']:
        if o[k]!=spec[k]:raise ValueError('Exact January international '+k+' changed.')
    if o['application_form']['action']!='/IppGateway/Apply' or not {'mcr','seq'}<=set(o['application_form']['hidden_fields']):raise ValueError('Missing exact course/application identifier.')
    return o

def load_review(root):
    folder=Path(root)/REL;blob=(folder/'review.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=REVIEW_SHA:raise ValueError('January4 manifest changed; re-review evidence and code together.')
    r=json.loads(blob)
    if r['assessed']!=4 or len({s['course_id'] for s in r['records']})!=4:raise ValueError('Expected exactly four reviewed routes.')
    for key,s in r['sources'].items():
        if s['error']:raise ValueError('Required official source unavailable: '+key)
        for f,h in [('file','sha256'),('text_file','text_sha256'),('ocr_text_file','ocr_text_sha256')]:
            if f not in s:continue
            p=folder/s[f]
            if folder.resolve() not in p.resolve().parents or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=s[h]:raise ValueError('January4 source checksum changed: '+key)
    funding_blob=(folder/'funding-review.json').read_bytes()
    if hashlib.sha256(funding_blob).hexdigest()!=r['funding_review_sha256']:raise ValueError('Funding review checksum changed.')
    funding=json.loads(funding_blob)
    for s in r['records']:validate_course(s,(folder/r['sources'][s['source_key']]['file']).read_bytes())
    if any(r[k] for k in ['actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','database_changes','api_changes','combined_register_changed']):raise ValueError('Read-only review cannot activate money or write records.')
    return r,funding

def application_status(r,group,today):
    if group is None:return 'applicant_domicile_category_confirmation_required'
    if group=='Sri_Lanka':return 'published_application_restriction'
    if group not in r['application_windows']:return 'unknown_category_confirmation_required'
    last=date.fromisoformat(r['application_windows'][group]['applications_close'])
    if today>last:return 'application_deadline_passed'
    checked=date.fromisoformat(r['assessment_date'])
    if not checked<=today<=checked+timedelta(days=r['evidence_max_age_days']):return 'source_evidence_recheck_required'
    if today==last:return 'deadline_today_confirm_time_and_capacity'
    return 'before_published_application_date_subject_to_exact_applicant_scope'

def dated_status(r,today):
    checked=date.fromisoformat(r['assessment_date']);fresh=checked<=today<=checked+timedelta(days=r['evidence_max_age_days'])
    return dict(run_date=today.isoformat(),evidence_recheck_required=not fresh,application_window_status={k:application_status(r,k,today) for k in r['application_windows']},individual_application_scope_confirmed=False,sources_rechecked_live_during_command=False,status='fee_and_funding_review_completed_import_pending' if fresh else 'fee_and_funding_review_needs_evidence_recheck')
