"""Reconcile one reviewed Bangor course, with atomic preview/apply and audit."""
import json
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, Scholarship, ScholarshipRule, DepositPolicy
from app.scraping.uk.bangor.calculation import IDS, UG_IDS, MBA_IDS, OWNER, AWARD_SOURCE, PAYMENT_SOURCE
from app.scraping.uk.bangor.commands.import_bangor_january_two import make_rule, policy

CID='C_UK008_45'
URL='https://www.bangor.ac.uk/courses/postgraduate-taught/environmental-management-mba'
FEE='https://www.bangor.ac.uk/international/fees'
OLD_EXTRA={'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24'}
PG_NAME='Bangor International Scholarship — PG January 2027 — actual award'

def clean(value):
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder, sort_keys=True))

class Command(BaseCommand):
    help='Preview/apply reviewed Bangor Environmental Management MBA January 2027 course and policy scopes.'
    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--accept-intake-change', action='store_true')
        parser.add_argument('--evidence', help='Explicit missing-evidence JSON path.')
    def handle(self,*args,**options):
        if CID not in IDS:
            raise CommandError('Run the reviewed comparison integration first.')
        if options['apply'] and not options['accept_intake_change']:
            raise CommandError('Use --accept-intake-change to accept the September to January correction.')
        root=Path(settings.BASE_DIR)
        # The read-only preview revalidates raw HTML hashes and extracts the fee table.
        call_command('preview_bangor_environmental_mba', **({'evidence':options['evidence']} if options.get('evidence') else {}))
        previews=sorted((root/'logs/bangor').glob('environmental-mba-preview-*/preview.json'))
        if not previews:
            raise CommandError('Expected fresh source-backed preview.')
        preview=json.loads(previews[-1].read_text(encoding='utf-8-sig'))
        if preview.get('course_id')!=CID or preview.get('database_changes') is not False:
            raise CommandError('Unexpected preview.')
        expected={'title':'MBA Environmental Management','start_month':'January','start_year':2027,'academic_year':'2026/27','duration':'1 to 3 Years','study_mode':'full_time','course_url':URL,'tuition_fee':'20500.00','currency':'GBP','fee_basis':'annual_tuition'}
        if preview.get('intake_source',{}).get('url')!='https://www.bangor.ac.uk/international/courses/january-start':
            raise CommandError('January intake evidence is missing.')
        if preview.get('proposed')!=expected:
            raise CommandError('Preview differs from the reviewed route.')
        report={'university_id':'UK008','course_id':CID,'preview':str(previews[-1]),'database_changes':False}
        with transaction.atomic():
            try: c=Course.objects.select_for_update().get(university_id='UK008',course_id=CID,is_active=True)
            except Course.DoesNotExist as exc: raise CommandError('Active course missing.') from exc
            ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
            if len(ts)!=1 or ts[0].currency!='GBP': raise CommandError('Expected one international GBP tuition row.')
            t=ts[0]
            before_preview=preview['before']
            if any(getattr(c,k)!=before_preview[k] for k in ('title','start_month','start_year','duration','course_url')) or Decimal(str(t.tuition_fee))!=Decimal(before_preview['tuition_fee']):
                raise CommandError('Course or fee changed after preview; retry.')
            if c.title!='MBA Environmental Management' or c.level not in ('PG','PGT') or t.scholarship_source_id is not None:
                raise CommandError('Course or linked legacy scholarship needs review.')
            source=TuitionSource.objects.select_for_update().filter(tuition=t).first()
            if source and (not isinstance(source.raw_fees,dict) or source.raw_fees.get('importer')!=OWNER):
                raise CommandError('An existing tuition source belongs to another workflow; do not overwrite it.')
            old_ids=set(UG_IDS)|set(MBA_IDS)|OLD_EXTRA
            if set(IDS)!=old_ids|{CID}: raise CommandError('Unexpected Bangor adapter scope.')
            awards=list(Scholarship.objects.select_for_update().filter(university_id='UK008',name=PG_NAME))
            if len(awards)!=1: raise CommandError('Expected one existing reviewed postgraduate scholarship.')
            rule=ScholarshipRule.objects.select_for_update().filter(scholarship=awards[0]).first()
            original_rule=make_rule();original_rule['conditions']={'course_id':sorted(set(MBA_IDS)|OLD_EXTRA),'fee_status':['INTL']}
            desired_rule=make_rule();desired_rule['conditions']={'course_id':sorted(set(MBA_IDS)|OLD_EXTRA|{CID}),'fee_status':['INTL']}
            if not rule or not rule.verified or rule.source_url!=AWARD_SOURCE or rule.rules not in (original_rule,desired_rule):
                raise CommandError('Postgraduate scholarship rule differs from the reviewed rule.')
            policies=list(DepositPolicy.objects.select_for_update().filter(university_id='UK008',academic_year='2026/27'))
            if len(policies)!=1: raise CommandError('Expected one 2026/27 deposit policy.')
            p=policies[0];original_policy=policy();original_policy['course_ids']=sorted(old_ids)
            desired_policy=policy();desired_policy['course_ids']=sorted(IDS)
            if not p.verified or p.currency!='GBP' or p.source_url!=PAYMENT_SOURCE or p.rules not in (original_policy,desired_policy):
                raise CommandError('Deposit policy differs from the reviewed policy.')
            desired_course={'start_month':'January','start_year':2027,'intake_months':'January','duration':'1 to 3 Years','course_url':URL}
            before_course={k:getattr(c,k) for k in desired_course}
            raw={'importer':OWNER,'verified':True,'academic_year':'2026/27','currency':'GBP','fee_amount':'20500.00','fee_basis':'annual_tuition','course_url':URL,'location':c.location,'course_kind':'postgraduate_taught','duration_evidence':'published_range_with_general_january_note','intake_sha256':preview['intake_source']['sha256'],'fee_note':'Published MBA subject-band inference; do not infer part-time fees.','source_sha256':preview['fee_source']['sha256'],'course_sha256':preview['course_source']['sha256'],'scholarship_note':'Actual offer-letter award required.','deposit_note':'Amount in offer letter; credited to tuition.'}
            defaults={'academic_year':'2026/27','source_url':FEE,'source_course_code':c.ucas_cao_code or '', 'source_course_name':c.title,'fee_basis':'annual_tuition','student_contribution':None,'published_total':None,'raw_fees':raw}
            before={'course':before_course,'tuition_fee':str(t.tuition_fee),'scholarship':str(t.scholarship),'scholarship_source_id':t.scholarship_source_id,'source':{k:getattr(source,k) for k in defaults} if source else None}
            after={'course':desired_course,'tuition_fee':'20500.00','scholarship':'0.00','scholarship_source_id':None,'source':defaults}
            before['tuition_fee']=str(Decimal(before['tuition_fee']).quantize(Decimal('.01')))
            before['scholarship']=str(Decimal(before['scholarship']).quantize(Decimal('.01')))
            changed=clean(before)!=clean(after)
            rule_changed=rule.rules!=desired_rule; policy_changed=p.rules!=desired_policy
            if options['apply']:
                if changed:
                    for key,value in desired_course.items():setattr(c,key,value)
                    c.save(update_fields=[*desired_course,'updated_at'])
                    t.tuition_fee=Decimal('20500.00');t.scholarship=Decimal('0');t.save(update_fields=['tuition_fee','scholarship'])
                    TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)
                    TuitionUpdateAudit.objects.create(tuition=t,course_identifier=CID,residency='INTL',before=clean(before),after=clean(after))
                if rule_changed:
                    rule.rules=desired_rule;rule.reviewed_at=now();rule.save(update_fields=['rules','reviewed_at'])
                if policy_changed:
                    p.rules=desired_policy;p.checked_at=now();p.save(update_fields=['rules','checked_at','updated_at'])
            report.update(course_changed=changed,rule_changed=rule_changed,policy_changed=policy_changed,before=clean(before),after=clean(after),database_changes=bool(options['apply']))
        folder=root/'logs/bangor'/('environmental-mba-import-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        output=folder/'reconciliation.json';output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        self.stdout.write(f'Course changes: {int(changed)}; rule changes: {int(rule_changed)}; policy changes: {int(policy_changed)}')
        self.stdout.write('GBP 20,500 annual MBA band; course gives 1–3 years across modes; January full-time duration and offer-letter award/deposit require confirmation.')
        self.stdout.write('Legacy numeric scholarship is cleared on apply and recorded in the audit. Numeric deposits and EU fees unchanged.')
        self.stdout.write('Report: '+str(output))
        self.stdout.write('Applied.' if options['apply'] else 'Preview only. No database records changed.')
