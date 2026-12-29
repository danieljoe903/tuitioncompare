"""All-or-nothing owned January4 import; preview is default."""
import copy,hashlib,json
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from pathlib import Path
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import transaction
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.management.commands.audit_birkbeck_handoff import export_school,stable_state
from app.scraping.uk.birkbeck import retirement_audit as A
from app.scraping.uk.bcu import guarded4 as G,january4 as J,intakes184 as I
from app.scraping.uk.bcu.guarded_connector import connected

def clean(v):return A.clean(v)
def policy_text(blob):return J.Tree(blob.decode('utf-8-sig')).root.text()
def source_check(k,src,spec,folder,use_reviewed):
    today=G.today_local();pin=Path(settings.BASE_DIR)/J.REL/src['file'];checked=today
    def validate(blob):
        if spec:J.validate_course(spec,blob)
        elif policy_text(blob)!=policy_text(pin.read_bytes()):raise ValueError('BCU funding/deadline/payment text changed; re-review before importing.')
    try:
        response=requests.get(src['url'],timeout=(10,40),headers={'User-Agent':'TuitionCompare exact January scope verification'});response.raise_for_status()
        if response.url!=src['url']:raise ValueError('Official BCU source redirected; exact scope requires review.')
        blob=response.content;validate(blob);method='live_http_validated'
    except requests.RequestException as exc:
        status=getattr(getattr(exc,'response',None),'status_code',None)
        if not use_reviewed or not (isinstance(exc,(requests.Timeout,requests.ConnectionError)) or status in (403,429)):raise
        r,_=G.review();checked=date.fromisoformat(r['assessment_date'])
        if not checked<=today<=checked+timedelta(days=r['evidence_max_age_days']):raise ValueError('Reviewed January evidence expired; refresh sources.') from exc
        blob=pin.read_bytes()
        if hashlib.sha256(blob).hexdigest()!=src['sha256']:raise ValueError('Reviewed source capture changed.')
        validate(blob);method='reviewed_capture_after_http_failure'
    sha=hashlib.sha256(blob).hexdigest();(folder/(k+'-'+sha+'.source')).write_bytes(blob)
    return k,dict(url=src['url'],sha256=sha,method=method,checked_on=checked.isoformat())

def collect_evidence(folder,use_reviewed):
    r,_=G.review();specs={s['source_key']:s for s in r['records']}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures=[pool.submit(source_check,k,s,specs.get(k),folder,use_reviewed) for k,s in G.required_sources(r).items()]
        sources=dict(f.result() for f in futures)
    checked=min(date.fromisoformat(x['checked_on']) for x in sources.values())
    if G.today_local()>=date(2026,12,4):raise ValueError('Latest published January application deadline reached; no automatic import or extension.')
    result={}
    for s in r['records']:
        ev=dict(checked_on=checked.isoformat(),expires_on=(checked+timedelta(days=r['evidence_max_age_days'])).isoformat(),proposal_sha256=G.digest(s),sources=sources)
        reason=G.evidence_error(s,ev)
        if reason:raise ValueError(reason)
        result[s['course_id']]=ev
    return result

def protected(ids):
    from django.apps import apps
    result={}
    for model in apps.get_models(include_auto_created=True):
        if model._meta.proxy or not model._meta.managed:continue
        q=model._base_manager.all()
        if model is Course:q=q.exclude(pk__in=ids)
        elif model is Tuition:q=q.exclude(course_id__in=ids,residency='INTL')
        elif model is TuitionSource:q=q.exclude(tuition__course_id__in=ids,tuition__residency='INTL')
        elif model is TuitionUpdateAudit:q=q.exclude(course_identifier__in=ids,residency='INTL')
        result[model._meta.label]=A.table_hash(q)
    return result

def prior_guards():
    b=A.fee_guards()
    from app.scraping.uk.bimm import core as M
    specs=M.comparison_manifest()
    # Dependencies can register extensions while loading; resolve again after all are loaded.
    specs=M.comparison_manifest()
    if len(specs)!=55:raise ValueError('Expected original 55 BIMM fee scopes.')
    for cid in specs:
        t=Tuition.objects.get(course_id=cid,residency='INTL');src=TuitionSource.objects.get(tuition=t)
        ev=src.raw_fees.get('evidence',{});checked=ev.get('checked_on')
        from unittest.mock import patch
        from app.scraping.uk.bimm import intake_availability as V
        # Receipt validation is historical only; live comparison keeps its own date checks.
        with patch.object(V,'today_local',return_value=date(2026,10,31)):
            reason=M.fee_error(t,src)
        if reason:raise ValueError(cid+': preserved BIMM guard failed: '+reason)
    return dict(birkbeck_receipt_guards=b['receipt_guards_passed'],bimm_receipt_guards=55,prior_live_quotes_refreshed=False)

def validate_scope(specs):
    _,baseline=I.load_review(Path(settings.BASE_DIR));current=export_school('UK012');wanted=copy.deepcopy(baseline)
    byid={s['course_id']:s for s in specs};owned=set()
    for s in specs:
        cid=s['course_id'];t=Tuition.objects.get(course_id=cid,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first()
        if src:
            if not isinstance(src.raw_fees,dict) or src.raw_fees.get('importer')!=G.OWNER:raise ValueError(cid+': provenance belongs to another workflow.')
            checked=date.fromisoformat(src.raw_fees['evidence']['checked_on'])
            if checked>G.today_local() or G.fee_error(t,src,today=checked):raise ValueError(cid+': imported scope/receipt changed; refusing overwrite.')
            owned.add(cid)
    # Preserve every exported field/row. Owned candidate rows are checked above, then
    # projected back to their original values for a full inventory equality check.
    normalized=copy.deepcopy(current)
    original_courses={x['course_id']:x for x in baseline['courses']};original_ts={x['id']:x for x in baseline['tuitions']}
    normalized['courses']=[copy.deepcopy(original_courses[x['course_id']]) if x['course_id'] in owned else x for x in current['courses']]
    for x in normalized['tuitions']:
        if x['course_id'] in owned and x['residency']=='INTL':
            old=original_ts.get(x['id'])
            if not old or old['course_id']!=x['course_id'] or old['residency']!='INTL':raise ValueError('Owned tuition identity changed.')
            x.clear();x.update(copy.deepcopy(old))
    owned_tids=set(Tuition.objects.filter(course_id__in=owned,residency='INTL').values_list('pk',flat=True))
    normalized['sources']=[x for x in current['sources'] if x['tuition_id'] not in owned_tids]
    kept=[];audited=set()
    for x in current['tuition_update_audits']:
        is_owned=(x['course_identifier'] in owned and x['residency']=='INTL' and x.get('after',{}).get('source',{}).get('raw_fees',{}).get('importer')==G.OWNER and x.get('tuition_id') in owned_tids)
        if is_owned:
            if semantic(x['after'])!=semantic(wanted_state(byid[x['course_identifier']],{})):raise ValueError('Owned audit history changed.')
            audited.add(x['course_identifier'])
        else:kept.append(x)
    if audited!=owned:raise ValueError('Owned import audit history is missing.')
    normalized['tuition_update_audits']=kept
    for x in current['courses']:
        if x['course_id'] in owned and x['created_at']!=original_courses[x['course_id']]['created_at']:raise ValueError('Owned course creation history changed.')
    # BCU supported MBA owned-state normalization v1
    from app.scraping.uk.bcu.mba_supported import normalize_owned
    normalized=normalize_owned(normalized,current,baseline)
    # BCU reversible duplicate retirement ownership v1
    from app.scraping.uk.bcu.retirement_journal import normalize_owned as normalize_retirement
    normalized=normalize_retirement(normalized,current,baseline)
    if I.normalise_snapshot(normalized)!=I.normalise_snapshot(wanted):raise ValueError('BCU database/export drift outside the exact owned import state; re-export and review. Nothing overwritten.')
    return owned

def state(s,t,src):
    return clean(dict(course={k:getattr(t.course,k) for k in G.expected_course(s)},tuition_fee=G.money(t.tuition_fee),scholarship=G.money(t.scholarship),tuition_deposit=None if t.tuition_deposit is None else G.money(t.tuition_deposit),currency=t.currency,scholarship_source_id=t.scholarship_source_id,source={k:getattr(src,k) for k in G.source_defaults(s,{})} if src else None))
def wanted_state(s,ev):return dict(course=G.expected_course(s),tuition_fee=s['amount'],scholarship='0.00',tuition_deposit=None,currency='GBP',scholarship_source_id=None,source=G.source_defaults(s,ev))
def semantic(v):
    v=copy.deepcopy(v)
    if v.get('source'):v['source']['raw_fees'].pop('evidence',None)
    return v

class Command(BaseCommand):
    help='Preview/apply four atomic January 2027 BCU annual-fee corrections with owned provenance. No inferred funding.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true');p.add_argument('--accept-intake-change',action='store_true')
        p.add_argument('--use-reviewed-source-review',action='store_true',help='Only network failure/403/429: retain original captured date. Cannot bypass changed price, policy, deadline, redirect or 404.')
    def handle(self,*args,**o):
        root=Path(settings.BASE_DIR);folder=root/'logs/bcu'/('january4-import-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);captures=folder/'sources';captures.mkdir();target=folder/'reconciliation.json'
        report=dict(database_changes=False,combined_register_changed=False,applied=False,items=[],scholarship_deductions_inferred=0,applicant_deposit_quotes_inferred=0)
        def output():target.write_text(json.dumps(clean(report),indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        try:
            if o['apply'] and not o['accept_intake_change']:raise ValueError('Apply requires --accept-intake-change for four January 2026 to January 2027 corrections; review preview first.')
            if not connected(root):raise ValueError('Install the BCU guarded adapter first: python scripts/universities/uk/bcu/connect_guarded4.py --apply')
            r,_=G.review();specs=r['records'];ids={s['course_id'] for s in specs};before=stable_state();validate_scope(specs);report.update(prior_guards());evs=collect_evidence(captures,o['use_reviewed_source_review'])
            report.update(exact_source_guards_passed=4,required_source_count=9,evidence=evs,run_date=G.today_local().isoformat())
            if stable_state()!=before:raise ValueError('Database changed during source checks; retry against current state.')
            with transaction.atomic():
                list(Course.objects.select_for_update().filter(university_id='UK012'));list(Tuition.objects.select_for_update().filter(course__university_id='UK012'));list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK012'))
                validate_scope(specs);untouched=protected(ids);todo=[]
                for s in specs:
                    cid=s['course_id'];t=Tuition.objects.select_related('course').get(course_id=cid,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first();old=state(s,t,src);new=wanted_state(s,evs[cid]);changed=semantic(old)!=semantic(new) or bool(src and src.raw_fees['evidence']['checked_on']!=evs[cid]['checked_on'])
                    item=dict(course_id=cid,changed=changed,before=old,after=new);report['items'].append(item);todo.append((s,t,src,new,item))
                if o['apply']:
                    for s,t,src,new,item in todo:
                        if item['changed']:
                            fields=[k for k,v in G.expected_course(s).items() if getattr(t.course,k)!=v]
                            for k in fields:setattr(t.course,k,G.expected_course(s)[k])
                            if fields:t.course.save(update_fields=[*fields,'updated_at'])
                            t.tuition_fee=s['amount'];t.scholarship=0;t.tuition_deposit=None;t.currency='GBP';t.scholarship_source_id=None;t.save(update_fields=['tuition_fee','scholarship','tuition_deposit','currency','scholarship_source'])
                            src=TuitionSource.objects.update_or_create(tuition=t,defaults=new['source'])[0]
                            TuitionUpdateAudit.objects.create(tuition=t,course_identifier=s['course_id'],residency='INTL',before=item['before'],after=clean(item['after']))
                        t.refresh_from_db()
                        if G.fee_error(t,src):raise ValueError(s['course_id']+': post-import scope failed; rolling back all four.')
                    validate_scope(specs);prior_guards()
                    if protected(ids)!=untouched:raise ValueError('Protected database rows changed; rolling back all four.')
                    report['applied']=True;report['database_changes']=any(x['changed'] for x in report['items'])
                report.update(changed_records=sum(x['changed'] for x in report['items']),protected_record_hashes=untouched,verified_bcu_fee_scopes=TuitionSource.objects.filter(tuition__course__university_id='UK012',raw_fees__importer=G.OWNER).count(),quote_scope='Requires confirmed current applicant domicile category; no public default deadline.')
        except Exception as exc:report.update(error=str(exc),database_changes=False,applied=False);output();raise CommandError(str(exc)+' Report: '+str(target)) from exc
        output();self.stdout.write('BCU January4 changed records: '+str(report['changed_records'])+'; exact source guards: 4/4; previous receipts: 74 Birkbeck / 55 BIMM.');self.stdout.write('GBP18,970 annual 2026/27 entry-year tuition, standard full-time January 2027 MSc only. Conditional scholarships and regional deposits saved; no applicant deduction or numeric deposit inferred. Other 180 BCU routes remain held.');self.stdout.write('Report: '+str(target));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database writes.')
