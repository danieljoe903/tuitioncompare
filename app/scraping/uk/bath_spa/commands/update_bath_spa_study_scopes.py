"""Apply exact mode/intake/year corrections and London-only policy scope."""
import json,hashlib,copy
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bath_spa import study_scopes as S
from app.scraping.uk.bath_spa.calculation import all_manifest,fee_error
from app.scraping.uk.bath_spa.evidence import digest,normal
from bs4 import BeautifulSoup
FIELDS=['title','level','is_active','course_url','start_month','start_year','intake_months','duration','location','work_placement','ucas_cao_code']
def clean(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
def money(v):return str(Decimal(str(v)).quantize(Decimal('.01')))
def semantic(v):
    x=copy.deepcopy(clean(v))
    if x.get('source'):x['source']['raw_fees'].pop('evidence_sha256',None)
    return x
class Command(BaseCommand):
    help='Preview/apply February 2027 London MBA and September 2027 part-time online MA; preserve the 55-course baseline.'
    def add_arguments(self,p):p.add_argument('--apply',action='store_true');p.add_argument('--accept-intake-change',action='store_true');p.add_argument('--accept-study-mode-change',action='store_true')
    def handle(self,*args,**o):
        if o['apply'] and not(o['accept_intake_change'] and o['accept_study_mode_change']):raise CommandError('Review preview; apply requires --accept-intake-change --accept-study-mode-change.')
        root=Path(settings.BASE_DIR);plan=S.plan();specs=plan['proposals'];ids={s['course_id'] for s in specs}
        if ids!={S.LONDON,S.ONLINE} or len(all_manifest())!=55:raise CommandError('Expected reviewed 55-course baseline and two exact proposals.')
        if '# Bath Spa confirmed policy scopes v1' not in (root/'app/views.py').read_text(encoding='utf-8-sig'):raise CommandError('Existing Bath Spa policy comparison integration is missing.')
        folder=root/'logs/bath_spa'/('study-scopes-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);capture=folder/'sources';capture.mkdir()
        urls=sorted({S.PAYMENT,S.FINANCE}|{s[k] for s in specs for k in ['course_url','application_url']})
        def fetch(pair):
            i,u=pair
            try:
                with requests.get(u,timeout=(15,40),stream=True) as response:
                    response.raise_for_status()
                    if urlparse(response.url).hostname!=urlparse(u).hostname:raise ValueError('Unexpected source host.')
                    raw=bytearray()
                    for chunk in response.iter_content(65536):
                        raw.extend(chunk)
                        if len(raw)>6000000:raise ValueError('Source size limit exceeded.')
                raw=bytes(raw)
                if not raw:raise ValueError('Empty source capture.')
                name='page-%02d.html'%i;(capture/name).write_bytes(raw);return u,{'file':name,'sha256':hashlib.sha256(raw).hexdigest(),'text':raw.decode('utf-8','replace')}
            except Exception as exc:return u,{'error':type(exc).__name__+': '+str(exc)}
        with ThreadPoolExecutor(max_workers=6) as pool:evidence=dict(pool.map(fetch,enumerate(urls)))
        report={'owner':S.OWNER,'status':'in_progress','database_changes':False,'baseline_verified':55,'projected_verified':57,'projected_pending':51,'items':[],'remaining_reviews':plan['remaining_reviews'],'sources':{u:{k:v for k,v in x.items() if k!='text'} for u,x in evidence.items()},'numeric_deposit_quotes_inferred':0,'confirmed_real_awards_inferred':0}
        target=folder/'reconciliation.json'
        try:
            for u,x in evidence.items():
                if x.get('error'):raise ValueError(u+': '+x['error'])
            for spec in specs:S.validate(spec,evidence[spec['course_url']]['text'],evidence[spec['application_url']]['text'])
            terms={u:normal(BeautifulSoup(evidence[u]['text'],'html.parser').get_text(' ',strip=True)) for u in [S.PAYMENT,S.FINANCE]}
            if not all(normal(t) in terms[S.PAYMENT] for t in ['minimum of £3,000 rising to 100%','prior to the issue of a Certificate of Acceptance for Studies','remaining balance']):raise ValueError('Deposit information wording changed.')
            if normal('allocated against your student account') not in terms[S.FINANCE]:raise ValueError('Deposit tuition-credit wording changed.')
        except ValueError as exc:
            report['source_blocker']=str(exc);target.write_text(json.dumps(report,indent=2));raise CommandError('Source checks blocked this batch; no database changes. Report: '+str(target)) from exc
        original={c['course_id']:c for c in plan['snapshot']['courses']};oldtuition={t['course_id']:t for t in plan['snapshot']['tuitions'] if t['residency']=='INTL'}
        with transaction.atomic():
            courses=list(Course.objects.select_for_update().filter(university_id='UK009'))
            if {c.pk for c in courses}!=set(original):raise CommandError('108-course inventory changed.')
            for cid in all_manifest():
                rows=list(Tuition.objects.select_for_update().filter(course_id=cid,residency='INTL'));source=TuitionSource.objects.select_for_update().filter(tuition=rows[0]).first() if len(rows)==1 else None
                if len(rows)!=1 or fee_error(rows[0],source) is not None:raise CommandError(cid+': existing verified fee guard failed; no changes.')
            def protected():return clean({'courses':list(Course.objects.filter(university_id='UK009').exclude(pk__in=ids).order_by('pk').values()),'tuitions':list(Tuition.objects.filter(course__university_id='UK009').exclude(course_id__in=ids,residency='INTL').order_by('pk').values()),'sources':list(TuitionSource.objects.filter(tuition__course__university_id='UK009').exclude(tuition__course_id__in=ids,tuition__residency='INTL').order_by('pk').values()),'scholarships':list(Scholarship.objects.filter(university_id='UK009').exclude(name=S.NAME).order_by('pk').values()),'rules':list(ScholarshipRule.objects.filter(scholarship__university_id='UK009').exclude(scholarship__name=S.NAME).order_by('pk').values()),'deposits':list(DepositPolicy.objects.filter(university_id='UK009').exclude(academic_year='2026/27').order_by('pk').values())})
            baseline=protected();todo=[]
            for spec in specs:
                cid=spec['course_id'];c=next(c for c in courses if c.pk==cid);rows=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
                if len(rows)!=1:raise CommandError(cid+': international fee missing or ambiguous.')
                t=rows[0];source=TuitionSource.objects.select_for_update().filter(tuition=t).first();owned=bool(source and isinstance(source.raw_fees,dict) and source.raw_fees.get('importer')==S.OWNER)
                if source and not owned:raise CommandError(cid+': fee provenance belongs to another workflow.')
                expected={k:original[cid][k] for k in FIELDS}
                if owned:expected.update(spec['course_changes'])
                current={k:getattr(c,k) for k in FIELDS};legacy=oldtuition[cid]
                if current!=expected or not c.is_active or c.work_placement is not False:raise CommandError(cid+': course changed since reviewed export.')
                # Decimal comparison accepts equivalent .0/.00 values and never changes stored deposits.
                if t.currency!='GBP' or t.scholarship_source_id is not None or money(t.tuition_fee)!=(spec['amount'] if owned else money(legacy['tuition_fee'])) or money(t.scholarship)!=('0.00' if owned else money(legacy['scholarship'])) or (None if t.tuition_deposit is None else money(t.tuition_deposit))!=(None if legacy['tuition_deposit'] is None else money(legacy['tuition_deposit'])):raise CommandError(cid+': fee, legacy award/link or stored deposit changed since export.')
                raw={'importer':S.OWNER,'verified':True,'course_id':cid,'proposal_sha256':digest(spec),'fee_amount':spec['amount'],'academic_year':spec['academic_year'],'fee_basis':spec['fee_basis'],'study_mode':spec['study_mode'],'comparison_scope':spec['comparison_scope'],'evidence_sha256':{u:evidence[u]['sha256'] for u in [spec['course_url'],spec['application_url']]}}
                defaults={'academic_year':spec['academic_year'],'source_url':spec['course_url'],'source_course_code':c.ucas_cao_code or '', 'source_course_name':c.title,'fee_basis':spec['fee_basis'],'student_contribution':None,'published_total':None,'raw_fees':raw}
                before={'course':current,'tuition_fee':money(t.tuition_fee),'scholarship':money(t.scholarship),'tuition_deposit':clean(t.tuition_deposit),'source':{k:getattr(source,k) for k in defaults} if source else None};after={'course':{**current,**spec['course_changes']},'tuition_fee':spec['amount'],'scholarship':'0.00','tuition_deposit':before['tuition_deposit'],'source':defaults};item={'course_id':cid,'changed':semantic(before)!=semantic(after),'before':clean(before),'after':clean(after)};report['items'].append(item);todo.append((c,t,spec,defaults,item))
            awards=list(Scholarship.objects.select_for_update().filter(university_id='UK009',name=S.NAME));award=awards[0] if len(awards)==1 else None
            if len(awards)>1:raise CommandError('Duplicate London scholarship.')
            rule=ScholarshipRule.objects.select_for_update().filter(scholarship=award).first() if award else None
            fields={'level':'PG','currency':'GBP','deadline':None,'eligibility':'Exact London Hackney MBA, full-time international offer, February 2027 / 2026/27, and confirmed tuition-waiver amount.','award_type':'Conditional tuition waiver','award_value':'Confirmed GBP 4,000; exact course/intake','requirements':S.make_london_rule()['note'],'description':S.make_london_rule()['note'],'url':S.manifest()[S.LONDON]['course_url']}
            if award and not(rule and rule.verified and rule.source_url==fields['url'] and rule.rules==S.make_london_rule() and all(getattr(award,k)==v for k,v in fields.items())):raise CommandError('Existing London award/rule differs; no overwrite.')
            policies=list(DepositPolicy.objects.select_for_update().filter(university_id='UK009',academic_year='2026/27'));policy=policies[0] if len(policies)==1 else None
            if len(policies)>1 or policy and not(policy.verified and policy.currency=='GBP' and policy.source_url==S.PAYMENT and policy.rules==S.make_deposit_policy()):raise CommandError('Existing 2026/27 deposit policy differs; no overwrite.')
            report['new_scholarship_rule']=not bool(rule);report['new_deposit_information_policy']=not bool(policy);report['london_rule']=S.make_london_rule();report['deposit_policy']=S.make_deposit_policy()
            if o['apply']:
                for c,t,spec,defaults,item in todo:
                    if item['changed']:
                        for k,v in spec['course_changes'].items():setattr(c,k,v)
                        c.save(update_fields=[*spec['course_changes'],'updated_at']);t.tuition_fee=Decimal(spec['amount']);t.scholarship=Decimal('0');t.save(update_fields=['tuition_fee','scholarship']);source=TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)[0];TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.pk,residency='INTL',before=item['before'],after=item['after'])
                    else:source=TuitionSource.objects.get(tuition=t)
                    if fee_error(t,source) is not None:raise CommandError(c.pk+': post-apply fee guard failed; rolled back.')
                if not rule:
                    award=Scholarship.objects.create(university_id='UK009',name=S.NAME,**fields);ScholarshipRule.objects.create(scholarship=award,rules=S.make_london_rule(),verified=True,source_url=fields['url'],reviewed_at=now())
                if not policy:DepositPolicy.objects.create(university_id='UK009',academic_year='2026/27',currency='GBP',rules=S.make_deposit_policy(),verified=True,source_url=S.PAYMENT,source_text=S.make_deposit_policy()['note'],source_sha256=evidence[S.PAYMENT]['sha256'],checked_at=now())
                if protected()!=baseline:raise CommandError('Protected records changed; transaction rolled back.')
                report['database_changes']=any(x['changed'] for x in report['items']) or not rule or not policy
        report['changed_courses']=sum(x['changed'] for x in report['items']);target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');follow=root/'logs/bath_spa/audit-followups'/('study_scopes_'+('applied' if o['apply'] else 'preview')+'.json');follow.parent.mkdir(parents=True,exist_ok=True);follow.write_text(target.read_text(),encoding='utf-8')
        self.stdout.write('Exact mode/intake proposals: 2; course/fee changes: '+str(report['changed_courses']))
        self.stdout.write('London: February 2027 / 2026/27, GBP 20,505 annual FT; deduct the reviewed GBP 4,000 waiver only after exact confirmation. Online MA: September 2027 / 2027/28, GBP 10,175 annual PT, two years; no inherited campus award.')
        self.stdout.write('New London rule: %s; new individual deposit-information policy: %s; numeric deposit quotes: 0.'%(report['new_scholarship_rule'],report['new_deposit_information_policy']))
        self.stdout.write('If applied and guards pass: 57 verified fees, 51 outstanding. Report: '+str(target));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database writes.')
