"""All 108 reviewed; apply independently supported exact fee proposals only."""
import copy,hashlib,json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse
from decimal import Decimal
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bath_spa.evidence import digest,validate_notice
from app.scraping.uk.bath_spa.corrected import OWNER,validate as validate_sources
from app.scraping.uk.bath_spa.calculation import comparison_manifest as original_manifest
from app.scraping.uk.bath_spa.policies import AWARD_SOURCE,PAYMENT_SOURCE,FINANCE_SOURCE,NAME,YEAR,accepted_rules,accepted_policies,make_rule,make_policy,validate_policy_sources
from app.scraping.uk.bath_spa.calculation import fee_error
FIELDS=['title','level','is_active','course_url','start_month','start_year','intake_months','duration','location','work_placement','ucas_cao_code']
def clean(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
def money(v):return str(Decimal(str(v)).quantize(Decimal('.01')))
def semantic(v):
    x=copy.deepcopy(clean(v))
    if x.get('source'):x['source']['raw_fees'].pop('evidence_sha256',None)
    return x
class Command(BaseCommand):
    help='Preview/apply eight second-pass fee corrections and seven conditional policy extensions; all 61 reviewed reasons retained.'
    def add_arguments(self,p):p.add_argument('--apply',action='store_true');p.add_argument('--accept-intake-change',action='store_true');p.add_argument('--accept-funding-scope-change',action='store_true')
    def handle(self,*args,**o):
        root=Path(settings.BASE_DIR);plan=json.loads((root/'data/universities/uk/bath_spa/corrected_import_plan.json').read_text(encoding='utf-8'));specs=plan['proposals']
        if len(specs)!=3 or len(plan['pending'])!=48 or len({s['course_id'] for s in specs})!=3:raise CommandError('Unexpected 108-course plan inventory.')
        if o['apply'] and not o['accept_funding_scope_change']:raise CommandError('Review the two conditional campus funding-scope extensions; apply requires --accept-funding-scope-change.')
        if o['apply'] and not o['accept_intake_change']:raise CommandError('Use --accept-intake-change after reviewing September 2027 proposals.')
        if o['apply'] and '# Bath Spa bulk comparison v1' not in (root/'app/views.py').read_text(encoding='utf-8-sig'):raise CommandError('Run connect_bulk_comparison.py --apply before importing fees.')
        folder=root/'logs/bath_spa'/('corrected-import-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);capture=folder/'sources';capture.mkdir()
        urls=sorted({AWARD_SOURCE,PAYMENT_SOURCE,FINANCE_SOURCE,plan['closure_notice']['url']}|{s[k] for s in specs for k in ['course_url','application_url']})
        def fetch(pair):
            i,u=pair
            try:
                with requests.get(u,timeout=(30,60),stream=True) as response:
                    response.raise_for_status()
                    if urlparse(response.url).hostname!=urlparse(u).hostname:raise ValueError('Unexpected source redirect host.')
                    raw=bytearray()
                    for chunk in response.iter_content(65536):
                        raw.extend(chunk)
                        if len(raw)>6000000:raise ValueError('Source size limit exceeded.')
                raw=bytes(raw)
                if not raw:raise ValueError('Empty source capture.')
                filename='page-%03d.html'%i;(capture/filename).write_bytes(raw)
                return u,{'file':filename,'sha256':hashlib.sha256(raw).hexdigest(),'text':raw.decode('utf-8','replace')}
            except Exception as exc:return u,{'error':type(exc).__name__+': '+str(exc)}
        with ThreadPoolExecutor(max_workers=8) as pool:evidence=dict(pool.map(fetch,enumerate(urls)))
        blockers=[];eligible=[];notice=evidence[plan['closure_notice']['url']]
        try:
            if notice.get('error'):raise ValueError(notice['error'])
            validate_notice(notice['text'])
        except ValueError as exc:blockers=[{'course_id':s['course_id'],'reason':str(exc)} for s in specs]
        if not blockers:
            for spec in specs:
                try:
                    for u in [spec['course_url'],spec['application_url']]:
                        if evidence[u].get('error'):raise ValueError(evidence[u]['error'])
                    validate_sources(spec,evidence[spec['course_url']]['text'],evidence[spec['application_url']]['text']);eligible.append(spec)
                except ValueError as exc:blockers.append({'course_id':spec['course_id'],'reason':str(exc)})
        report={'owner':OWNER,'university_id':'UK009','status':'in_progress','database_changes':False,'apply':bool(o['apply']),'scope':108,'eligible_proposals':len(eligible),'source_blockers':blockers,'retained_pending':plan['pending'],'items':[],'evidence':{u:{k:v for k,v in e.items() if k!='text'} for u,e in evidence.items()},'scholarship_rules_changed':0,'deposit_policies_changed':0,'intake_scope':'September 2027 / 2027/28 annual international full-time','notes':['Legacy numeric discounts are cleared only for imported fee rows; pending-row legacy values are hidden by the UK009 comparison guard.','Two existing conditional first-year IRO rules and individual deposit information extend by seven exact Bath routes; no automatic award or numeric deposit inferred.']}
        target=folder/'reconciliation.json'
        if not eligible:
            target.write_text(json.dumps(report,indent=2),encoding='utf-8');raise CommandError('All proposals blocked; no database writes. Report: '+str(target))
        # Policy and fee extensions form one reviewed transaction. No partial scope is asserted.
        try:
            if blockers:raise ValueError('One or more proposal sources blocked; inspect source_blockers.')
            for u in [AWARD_SOURCE,PAYMENT_SOURCE,FINANCE_SOURCE]:
                if evidence[u].get('error'):raise ValueError(evidence[u]['error'])
            validate_policy_sources({u:evidence[u]['text'] for u in [AWARD_SOURCE,PAYMENT_SOURCE,FINANCE_SOURCE]})
        except ValueError as exc:
            report['policy_or_batch_blocker']=str(exc);target.write_text(json.dumps(report,indent=2),encoding='utf-8');raise CommandError('Source checks blocked this extension; no database writes. Report: '+str(target)) from exc
        original={c['course_id']:c for c in plan['snapshot']['courses']};oldtuition={t['course_id']:t for t in plan['snapshot']['tuitions'] if t['residency']=='INTL'}
        with transaction.atomic():
            allcourses=list(Course.objects.select_for_update().filter(university_id='UK009'))
            if {c.pk for c in allcourses}!=set(original):raise CommandError('108-course inventory changed; no database writes.')
            ids={s['course_id'] for s in eligible}
            def protected():return clean({'other_tuitions':list(Tuition.objects.filter(course__university_id='UK009').exclude(course_id__in=ids,residency='INTL').order_by('pk').values()),'other_rules':list(ScholarshipRule.objects.filter(scholarship__university_id='UK009').exclude(scholarship__name__in=[NAME+' — UG',NAME+' — PG']).order_by('pk').values()),'other_deposits':list(DepositPolicy.objects.filter(university_id='UK009').exclude(academic_year=YEAR).order_by('pk').values()),'scholarships':list(Scholarship.objects.filter(university_id='UK009').order_by('pk').values()),'other_courses':list(Course.objects.filter(university_id='UK009').exclude(pk__in=ids).order_by('pk').values()),'other_sources':list(TuitionSource.objects.filter(tuition__course__university_id='UK009').exclude(tuition__course_id__in=ids,tuition__residency='INTL').order_by('pk').values())})
            locked=protected();todo=[]
            for cid in set(original_manifest())-ids:
                ts=list(Tuition.objects.select_for_update().filter(course_id=cid,residency='INTL'))
                source=TuitionSource.objects.select_for_update().filter(tuition=ts[0]).first() if len(ts)==1 else None
                if len(ts)!=1 or fee_error(ts[0],source) is not None:raise CommandError(cid+': original verified fee guard failed; no changes.')
            policy_todo=[];report['policy_items']=[]
            for level in ['UG','PG']:
                rules=list(ScholarshipRule.objects.select_for_update().filter(scholarship__university_id='UK009',scholarship__name=NAME+' — '+level))
                if len(rules)!=1:raise CommandError('Expected one previously verified IRO rule for '+level)
                rule=rules[0]
                if not(rule.verified and rule.source_url==AWARD_SOURCE and rule.rules in accepted_rules(level)):raise CommandError('IRO rule differs from prior reviewed scope; no changes.')
                changed=rule.rules!=make_rule(level);report['policy_items'].append({'kind':'scholarship','level':level,'changed':changed,'before':rule.rules,'after':make_rule(level)});policy_todo.append((rule,make_rule(level),changed))
            policies=list(DepositPolicy.objects.select_for_update().filter(university_id='UK009',academic_year=YEAR))
            if len(policies)!=1:raise CommandError('Expected one previously verified deposit policy.')
            policy=policies[0]
            if not(policy.verified and policy.currency=='GBP' and policy.source_url==PAYMENT_SOURCE and policy.rules in accepted_policies()):raise CommandError('Deposit policy differs from prior reviewed scope; no changes.')
            pc=policy.rules!=make_policy();report['policy_items'].append({'kind':'deposit_information','changed':pc,'before':policy.rules,'after':make_policy()})

            for spec in eligible:
                cid=spec['course_id'];c=next(c for c in allcourses if c.pk==cid);ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
                if len(ts)!=1:raise CommandError(cid+': international tuition missing or ambiguous.')
                t=ts[0];source=TuitionSource.objects.select_for_update().filter(tuition=t).first();owned=bool(source and isinstance(source.raw_fees,dict) and source.raw_fees.get('importer')==OWNER)
                if source and not owned:raise CommandError(cid+': another workflow owns existing fee provenance.')
                expected={k:original[cid][k] for k in FIELDS}
                if owned:expected.update(spec['course_changes'])
                current={k:getattr(c,k) for k in FIELDS}
                if current!=expected or c.work_placement is not False or not c.is_active:raise CommandError(cid+': course changed since reviewed export.')
                legacy=oldtuition[cid]
                if t.currency!='GBP' or t.scholarship_source_id is not None or money(t.tuition_fee)!=(spec['amount'] if owned else money(legacy['tuition_fee'])) or money(t.scholarship)!=('0.00' if owned else money(legacy['scholarship'])) or (None if t.tuition_deposit is None else money(t.tuition_deposit))!=(None if legacy['tuition_deposit'] is None else money(legacy['tuition_deposit'])):raise CommandError(cid+': tuition, discount, link or stored deposit changed since review.')
                raw={'importer':OWNER,'verified':True,'proposal_sha256':digest(spec),'course_id':cid,'fee_amount':spec['amount'],'academic_year':'2027/28','fee_basis':'annual_tuition','study_mode':spec['study_mode'],'course_kind':'undergraduate_taught' if c.level=='UG' else 'postgraduate_taught','course_url':spec['course_url'],'location':spec['location'],'scholarship_review_status':'conditional_first_year_iro_if_exact_scope','deposit_review_status':'individual_confirmation_if_exact_scope','evidence_sha256':{u:evidence[u]['sha256'] for u in [spec['course_url'],spec['application_url'],plan['closure_notice']['url']]}}
                defaults={'academic_year':'2027/28','source_url':spec['course_url'],'source_course_code':c.ucas_cao_code or '', 'source_course_name':spec['expected_title'],'fee_basis':'annual_tuition','student_contribution':None,'published_total':None,'raw_fees':raw}
                before={'course':current,'tuition_fee':money(t.tuition_fee),'scholarship':money(t.scholarship),'tuition_deposit':clean(t.tuition_deposit),'source':{k:getattr(source,k) for k in defaults} if source else None}
                after={'course':{**current,**spec['course_changes']},'tuition_fee':spec['amount'],'scholarship':'0.00','tuition_deposit':before['tuition_deposit'],'source':defaults}
                changed=semantic(before)!=semantic(after);item={'course_id':cid,'changed':changed,'before':clean(before),'after':clean(after)};todo.append((c,t,source,spec,defaults,item));report['items'].append(item)
            if o['apply']:
                for c,t,source,spec,defaults,item in todo:
                    if item['changed']:
                        for k,v in spec['course_changes'].items():setattr(c,k,v)
                        c.save(update_fields=[*spec['course_changes'],'updated_at']);t.tuition_fee=Decimal(spec['amount']);t.scholarship=Decimal('0');t.save(update_fields=['tuition_fee','scholarship'])
                        source=TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)[0]
                        TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.pk,residency='INTL',before=item['before'],after=item['after'])
                    if fee_error(t,source) is not None:raise CommandError(c.pk+': post-apply verification failed; transaction rolled back.')
                for rule,desired,changed in policy_todo:
                    if changed:rule.rules=desired;rule.reviewed_at=now();rule.save(update_fields=['rules','reviewed_at'])
                if pc:
                    policy.rules=make_policy();policy.checked_at=now();policy.source_sha256=evidence[PAYMENT_SOURCE]['sha256'];policy.save(update_fields=['rules','checked_at','source_sha256'])
                if protected()!=locked:raise CommandError('Protected EU/other tuition or policy changed; transaction rolled back.')
                report['database_changes']=any(i['changed'] for i in report['items']) or any(x[-1] for x in policy_todo) or pc
        report['changed_courses']=sum(i['changed'] for i in report['items']);report['outstanding_if_applied']=108-57-len(eligible);report['scholarship_rules_changed']=sum(x[-1] for x in policy_todo);report['deposit_policies_changed']=int(pc)
        target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        follow=root/'logs/bath_spa/audit-followups'/('corrected_import_'+('applied' if o['apply'] else 'preview')+'.json');follow.parent.mkdir(parents=True,exist_ok=True);follow.write_text(target.read_text(encoding='utf-8'),encoding='utf-8')
        self.stdout.write('Remaining inventory reviewed: 51. Eligible fee proposals: %s; source-blocked: %s; retained reviews: 48.'%(len(eligible),len(blockers)))
        self.stdout.write('Course/fee changes: '+str(report['changed_courses'])+'. Conditional IRO/deposit information scopes: 55; PGDip and two-year MArch excluded from this specific scope. No numeric deposit approved.')
        for x in blockers:self.stdout.write('SKIPPED '+x['course_id']+': '+x['reason'])
        self.stdout.write('Report: '+str(target));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database writes.')
