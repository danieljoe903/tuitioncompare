"""Transactional six-course import; exact evidence and previous universities protected."""
import hashlib,json
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from pathlib import Path
import requests
from django.conf import settings
from django.db import transaction
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.management.commands.audit_birkbeck_handoff import export_school,stable_state
from app.management.commands.import_bcu_january4 import protected
from app.scraping.uk.bcu.retirement_service import inspect as prior_inspect,require_atomic_tables
from app.scraping.uk.birkbeck import retirement_audit as A
from . import review126 as N,guarded6 as G,six_sources as Parser
from .guarded_connector import connected

def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(A.clean(value),indent=2,ensure_ascii=False)+'\n',encoding='utf-8');temp.replace(path)
def validate_scope():
    _,baseline,_,_=N.load_review(settings.BASE_DIR);current=export_school('UK013');normal=G.normalise_owned(current,baseline)
    if N.normalise_snapshot(normal)!=N.normalise_snapshot(baseline):raise ValueError('Newman inventory/export drift outside the exact owned six-course import.')
    return G.owned_ids()
def source_check(key,src,folder,use_reviewed):
    today=N.today_local();checked=today
    try:
        response=requests.get(src['url'],timeout=(10,35),headers={'User-Agent':'TuitionCompare bounded exact January PGT evidence check'});response.raise_for_status()
        if response.url!=src['final_url']:raise ValueError('Official Newman source redirected: '+src['url'])
        raw=response.content;facts=Parser.parse(src['kind'],raw)
        if facts!=src['facts']:raise ValueError('Exact Newman price, course, option, policy or portal selection changed: '+src['url'])
        sha=hashlib.sha256(raw).hexdigest();method='live_http_validated'
    except requests.RequestException as exc:
        status=getattr(getattr(exc,'response',None),'status_code',None)
        if not use_reviewed or not (isinstance(exc,(requests.Timeout,requests.ConnectionError)) or status in {403,429}):raise
        checked=date.fromisoformat(src['checked_on'])
        if not checked<=today<=checked+timedelta(days=14):raise ValueError('Reviewed source fact snapshot expired; live recheck required.') from exc
        facts=src['facts'];sha=src['raw_sha256'];method='reviewed_fact_snapshot_after_http_failure'
    receipt=dict(url=src['url'],final_url=src['final_url'],sha256=sha,facts_sha256=N.digest(facts),checked_on=checked.isoformat(),method=method)
    save(Path(folder)/(key+'.json'),dict(receipt=receipt,reviewed_facts=facts));return key,receipt

def collect_evidence(folder,use_reviewed):
    p=G.plan();folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    if N.today_local()>=date.fromisoformat(p['cutoff']):raise ValueError('30 November January conditions/deposit cutoff reached; no import or automatic extension.')
    with ThreadPoolExecutor(max_workers=4) as pool:receipts=dict(pool.map(lambda item:source_check(item[0],item[1],folder,use_reviewed),p['sources'].items()))
    checked=min(date.fromisoformat(x['checked_on']) for x in receipts.values());ev=dict(plan_sha256=G.PLAN_SHA,checked_on=checked.isoformat(),expires_on=min(checked+timedelta(days=14),date.fromisoformat(p['cutoff'])).isoformat(),sources=receipts)
    reason=G.evidence_error(ev)
    if reason:raise ValueError(reason)
    return ev

def execute(apply,folder,accept_intake=False,ack_cutoff=False,use_reviewed=False):
    root=Path(settings.BASE_DIR);folder=Path(folder);report=dict(database_changes=False,combined_register_changed=False,applied=False,scholarship_deductions_inferred=0,numeric_deposit_quotes_inferred=0,cutoff='2026-11-30',cutoff_scope='January deposits/conditions; not a confirmed separate application-submission deadline.')
    try:
        if not connected(root):raise ValueError('Install the guarded-six source hooks first.')
        owned=validate_scope();previous=prior_inspect(root);report['prior_fee_guards']=previous['fee_guards']
        if previous['journal']['state']!='retired':raise ValueError('BCU retirement state changed.')
        if owned==G.IDS:
            report.update(changed_records=0,state='already_imported',retained_newman_fee_receipts=6,pending_newman_fee_reviews=120,live_sources_refreshed=False,note='Ownership and historical receipts preserved; repeat does not renew evidence or extend application availability.');save(folder/'reconciliation.json',report);return report
        if apply and (not accept_intake or not ack_cutoff):raise ValueError('Apply requires --accept-intake-change and --acknowledge-november-cutoff.')
        if apply:require_atomic_tables()
        initial=stable_state();untouched=protected(G.IDS);ev=collect_evidence(folder/'sources',use_reviewed)
        if stable_state()!=initial:raise ValueError('Database changed during source checks; no import.')
        items=[]
        for cid,r in G.manifest().items():
            t=Tuition.objects.select_related('course').get(course_id=cid,residency='INTL');items.append(dict(course_id=cid,before=G.state(r,t,None),proposed_after=G.wanted(r,ev)))
        report.update(changed_records=6,state='preview',items=items,evidence=ev,exact_source_guards_passed=6,required_source_count=len(ev['sources']),retained_newman_fee_receipts=0,pending_newman_fee_reviews=126,projected_retained_fee_scopes=6,projected_active_pending=120,delivery_quote_rule='Current exact offer/site/delivery and remaining capacity must be confirmed. Public delivery not independently asserted for all six.')
        save(folder/'reconciliation.json',report)
        if not apply:return report
        with transaction.atomic():
            list(Course.objects.select_for_update().filter(university_id='UK013').order_by('pk'));list(Tuition.objects.select_for_update().filter(course__university_id='UK013').order_by('pk'));list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK013').order_by('pk'))
            if validate_scope() or stable_state()!=initial or protected(G.IDS)!=untouched:raise ValueError('Database changed before apply; retry.')
            prior_inspect(root);save(folder/'recovery-before.json',dict(owner=G.OWNER,plan_sha256=G.PLAN_SHA,items=items,protected_hashes=untouched))
            for item in items:
                r=G.manifest()[item['course_id']];t=Tuition.objects.select_related('course').get(course_id=r['course_id'],residency='INTL');fields=[k for k,v in G.expected_course(r).items() if getattr(t.course,k)!=v]
                for k in fields:setattr(t.course,k,G.expected_course(r)[k])
                if fields:t.course.save(update_fields=[*fields,'updated_at'])
                t.tuition_fee='13500.00';t.scholarship=0;t.tuition_deposit=None;t.scholarship_source_id=None;t.currency='GBP';t.save(update_fields=['tuition_fee','scholarship','tuition_deposit','scholarship_source','currency'])
                src=TuitionSource.objects.create(tuition=t,**G.source_defaults(r,ev));TuitionUpdateAudit.objects.create(tuition=t,course_identifier=r['course_id'],residency='INTL',before=item['before'],after=A.clean(item['proposed_after']))
                t.refresh_from_db()
                if G.fee_error(t,src):raise ValueError('Post-import exact scope failed; rolling back all six.')
            if validate_scope()!=G.IDS or protected(G.IDS)!=untouched:raise ValueError('Protected rows changed; rolling back all six.')
            prior_inspect(root);report.update(applied=True,database_changes=True,state='applied',retained_newman_fee_receipts=6,pending_newman_fee_reviews=120);save(folder/'reconciliation.json',report)
        return report
    except Exception as exc:report.update(applied=False,database_changes=False,state='blocked_or_rolled_back',error=str(exc));save(folder/'reconciliation.json',report);raise
