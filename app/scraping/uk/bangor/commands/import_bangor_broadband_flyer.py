"""Exact course fee from the official January flyer; transactional and repeatable."""
import copy,hashlib,json
from pathlib import Path
from decimal import Decimal
from urllib.parse import urlparse
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,ScholarshipRule,DepositPolicy
from app.scraping.uk.bangor.calculation import IDS,OWNER,AWARD_SOURCE,PAYMENT_SOURCE,fee_error
from app.scraping.uk.bangor.next_batch import CID,TITLE,COURSE_URL,FLYER,FLYER_SHA256,flyer_fee_error
from app.scraping.uk.bangor.bulk_details_v2 import validate_source,Page,normal
JAN='https://www.bangor.ac.uk/international/courses/january-start'
FEE='https://www.bangor.ac.uk/international/fees'
EXPECTED_OLD={'C_UK008_26','C_UK008_27','C_UK008_38','C_UK008_39','C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45','C_UK008_36','C_UK008_37','C_UK008_66','C_UK008_67','C_UK008_48','C_UK008_62','C_UK008_18','C_UK008_23','C_UK008_40'}
def clean(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
def money(v):return str(Decimal(str(v)).quantize(Decimal('.01')))
def semantic(v):
    value=copy.deepcopy(clean(v))
    if value.get('source'):value['source']['raw_fees'].pop('evidence_sha256',None)
    return value
class Command(BaseCommand):
    help='Preview/apply Broadband January 2027 GBP 20,500 course-specific flyer fee and conditional policy scopes.'
    def add_arguments(self,p):p.add_argument('--apply',action='store_true')
    def handle(self,*args,**o):
        if set(IDS)!=EXPECTED_OLD|{CID}:raise CommandError('Run connect_next_batch.py --apply first; expected 21-course code scope.')
        root=Path(settings.BASE_DIR);folder=root/'logs/bangor'/('broadband-flyer-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        capture=folder/'sources';capture.mkdir();manifest={};pages={}
        report={'university_id':'UK008','status':'in_progress','database_changes':False,'course_id':CID,'sources':manifest}
        for i,url in enumerate([FLYER,COURSE_URL,JAN,FEE,AWARD_SOURCE,PAYMENT_SOURCE]):
            try:
                with requests.get(url,timeout=(15,45),stream=True) as response:
                    response.raise_for_status()
                    if urlparse(response.url).hostname!='www.bangor.ac.uk':raise ValueError('Unexpected source host.')
                    raw=bytearray()
                    for chunk in response.iter_content(65536):
                        raw.extend(chunk)
                        if len(raw)>8*1024*1024:raise ValueError('Source exceeds size limit.')
                raw=bytes(raw);sha=hashlib.sha256(raw).hexdigest();name=('flyer.pdf' if url==FLYER else 'page-%02d.html'%i);(capture/name).write_bytes(raw)
                manifest[url]={'file':name,'sha256':sha,'evidence_mode':'live'}
                if url==FLYER:
                    if sha!=FLYER_SHA256:raise ValueError('Official flyer changed since reviewed version; review new PDF before applying.')
                else:pages[url]=raw.decode('utf-8')
            except Exception as exc:
                report['source_error']={'url':url,'error':type(exc).__name__+': '+str(exc)}
                (folder/'reconciliation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
                raise CommandError('Source check failed; no database changes. Report: '+str(folder/'reconciliation.json')) from exc
        try:
            validate_source({'kind':'taught_route','title':'Broadband and Optical Communications','qualification':'MSc','duration':'1 year','mode':'Full Time'},pages[COURSE_URL])
            validate_source({'kind':'january_list','title':'Broadband and Optical Communications'},pages[JAN])
            if 'annual tuition fees for international applicants' not in normal(Page(pages[FEE]).text):raise ValueError('Annual international fee basis requires review.')
            if 'January%202027%20Intake%20flyer.pdf' not in pages[JAN] and 'January 2027 Intake flyer.pdf' not in pages[JAN]:raise ValueError('Official January page no longer links reviewed flyer.')
            for url in [AWARD_SOURCE,PAYMENT_SOURCE]:
                if 'offer letter' not in normal(Page(pages[url]).text):raise ValueError('Offer-letter policy wording changed.')
        except ValueError as exc:raise CommandError(str(exc)+' No database changes.') from exc
        with transaction.atomic():
            if Course.objects.filter(university_id='UK008').count()!=80:raise CommandError('Bangor inventory changed; reconcile first.')
            c=Course.objects.select_for_update().get(pk=CID,university_id='UK008',is_active=True)
            if c.title!=TITLE or c.level not in ('PG','PGT') or c.start_month!='January' or c.start_year!=2027 or c.duration!='1 Year' or c.course_url!=COURSE_URL:raise CommandError('Apply the reviewed course details first; exact January 2027 one-year route required.')
            ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
            if len(ts)!=1 or ts[0].currency!='GBP':raise CommandError('International tuition row is missing or ambiguous.')
            t=ts[0]
            if t.scholarship_source_id is not None:raise CommandError('Linked legacy scholarship needs separate review.')
            s=TuitionSource.objects.select_for_update().filter(tuition=t).first()
            if s is None or not isinstance(s.raw_fees,dict):raise CommandError('Applied detail provenance is missing.')
            old_raw=copy.deepcopy(s.raw_fees)
            if old_raw.get('verified') is True and old_raw.get('broadband_flyer_review') is not True:raise CommandError('Existing verified fee belongs to another review.')
            if old_raw.get('importer') not in (None,OWNER):raise CommandError('Existing fee-source owner requires review.')
            from app.scraping.uk.bangor.bulk_details_v2 import reviewed_detail_reason
            if old_raw.get('broadband_flyer_review') is not True and reviewed_detail_reason(c,old_raw) is None:raise CommandError('Matching applied course-detail proof missing.')
            raw={**old_raw,'importer':OWNER,'verified':True,'fee_review_status':'verified','note':'Exact course-specific January 2027 flyer fee reviewed; personal award remains conditional.','broadband_flyer_review':True,'academic_year':'2026/27','currency':'GBP','fee_amount':'20500.00','fee_basis':'annual_tuition','course_url':COURSE_URL,'location':c.location,'course_kind':'postgraduate_taught','study_mode':'full_time','duration_evidence':'individual_course_text','flyer_sha256':FLYER_SHA256,'source_discrepancy':'Course-specific January 2027 flyer explicitly lists GBP 20,500. Generic Electronic Engineering GBP 22,500 is not assigned to this exact course. Individual course heading still says September 2026; January 2027 intake list and flyer establish intake.','evidence_sha256':{u:v['sha256'] for u,v in manifest.items()}}
            defaults=dict(academic_year='2026/27',source_url=FLYER,source_course_code=c.ucas_cao_code or '',source_course_name=TITLE,fee_basis='annual_tuition',student_contribution=None,published_total=None,raw_fees=raw)
            before={'tuition_fee':money(t.tuition_fee),'scholarship':money(t.scholarship),'source':{k:getattr(s,k) for k in defaults},'tuition_deposit':clean(t.tuition_deposit)}
            after={'tuition_fee':'20500.00','scholarship':'0.00','source':defaults,'tuition_deposit':before['tuition_deposit']}
            changed=semantic(before)!=semantic(after)
            rules=list(ScholarshipRule.objects.select_for_update().filter(scholarship__university_id='UK008',scholarship__name='Bangor International Scholarship — PG January 2027 — actual award'))
            if len(rules)!=1:raise CommandError('Expected one managed PG scholarship rule.')
            rule=rules[0];r=rule.rules
            if not rule.verified or rule.source_url!=AWARD_SOURCE or not isinstance(r,dict) or r.get('importer')!=OWNER or r.get('kind')!='confirmed_amount' or r.get('academic_year')!='2026/27' or r.get('study_years')!=[1] or r.get('conditions',{}).get('fee_status')!=['INTL'] or r.get('value')!='0' or r.get('questions_location')!='scholarship_page':raise CommandError('Conditional offer-letter award scope differs from expected state.')
            scope=r['conditions'].get('course_id',[])
            if not isinstance(scope,list) or not set(scope)<=set(IDS) or not set(EXPECTED_OLD-{'C_UK008_26','C_UK008_27'})<=set(scope):raise CommandError('Unexpected existing PG award course scope.')
            desired_rule={**r,'conditions':{**r['conditions'],'course_id':sorted(set(scope)|{CID})}}
            policies=list(DepositPolicy.objects.select_for_update().filter(university_id='UK008',academic_year='2026/27'))
            if len(policies)!=1:raise CommandError('Expected one managed deposit policy.')
            policy=policies[0];pr=policy.rules
            if not policy.verified or policy.currency!='GBP' or policy.source_url!=PAYMENT_SOURCE or not isinstance(pr,dict) or pr.get('importer')!=OWNER or pr.get('kind')!='offer_letter' or pr.get('amount') is not None or pr.get('included_in_tuition') is not True or not set(pr.get('course_ids',[]))<=set(IDS) or not EXPECTED_OLD<=set(pr.get('course_ids',[])):raise CommandError('Offer-letter deposit scope differs from expected state.')
            desired_policy={**pr,'course_ids':sorted(set(pr['course_ids'])|{CID})};rc=desired_rule!=r;pc=desired_policy!=pr
            report.update(before=clean(before),after=clean(after),fee_changes=int(changed),scholarship_rule_changes=int(rc),deposit_policy_changes=int(pc),rule_before=clean(r),rule_after=desired_rule,policy_before=clean(pr),policy_after=desired_policy,apply=bool(o['apply']),sources_revalidated=True)
            if o['apply']:
                if changed:
                    t.tuition_fee=Decimal('20500.00');t.scholarship=Decimal('0');t.save(update_fields=['tuition_fee','scholarship'])
                    s=TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)[0]
                    TuitionUpdateAudit.objects.create(tuition=t,course_identifier=CID,residency='INTL',before=clean(before),after=clean(after))
                if rc:rule.rules=desired_rule;rule.reviewed_at=now();rule.save(update_fields=['rules','reviewed_at'])
                if pc:policy.rules=desired_policy;policy.checked_at=now();policy.save(update_fields=['rules','checked_at','updated_at'])
                if flyer_fee_error(t,s) is not None or fee_error(t,s) is not None:raise CommandError('Post-apply fee guard failed; all changes rolled back.')
                report['database_changes']=bool(changed or rc or pc)
        path=folder/'reconciliation.json';path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        followup=root/'logs/bangor/audit-followups'/('broadband_flyer_'+('applied' if o['apply'] else 'preview')+'.json');followup.parent.mkdir(parents=True,exist_ok=True);followup.write_text(path.read_text(encoding='utf-8'),encoding='utf-8')
        self.stdout.write('Fee changes: %s; conditional award scope changes: %s; offer-letter deposit scope changes: %s.'%(int(changed),int(rc),int(pc)))
        self.stdout.write('Broadband: GBP 20,500 annual tuition; January 2027 / 2026/27; one-year full-time. Actual award amount required; deposit remains offer-specific.')
        self.stdout.write('Report: '+str(path));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database changes.')
