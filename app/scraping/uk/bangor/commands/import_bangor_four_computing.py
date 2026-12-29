"""Import two source-backed Bangor MA proposals and extend verified scopes."""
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

NEW_IDS={'C_UK008_36','C_UK008_37','C_UK008_66','C_UK008_67'}
OLD_EXTRA={'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45'}
SPECS={
 'C_UK008_36': ('MSc Advanced Computer Science','https://www.bangor.ac.uk/courses/postgraduate-taught/advanced-computer-science-msc','20500.00','Computer Science'),
 'C_UK008_37': ('MSc Advanced Data Science','https://www.bangor.ac.uk/courses/postgraduate-taught/advanced-data-science-msc','20500.00','Computer Science'),
 'C_UK008_66': ('MSc Computing','https://www.bangor.ac.uk/courses/postgraduate-taught/computing-msc','20500.00','Computer Science'),
 'C_UK008_67': ('MSc Computing for Data Science','https://www.bangor.ac.uk/courses/postgraduate-taught/computing-for-data-science-msc','20500.00','Computer Science'),
}
FEE='https://www.bangor.ac.uk/international/fees'
INTAKE='https://www.bangor.ac.uk/international/courses/january-start'
PG_NAME='Bangor International Scholarship — PG January 2027 — actual award'

def clean(value):
    return json.loads(json.dumps(value,cls=DjangoJSONEncoder,sort_keys=True))
def money(value):
    return str(Decimal(str(value)).quantize(Decimal('.01')))

class Command(BaseCommand):
    help='Preview/apply four reviewed Bangor January 2027 computing courses and policy scopes.'
    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--accept-intake-change', action='store_true')
        parser.add_argument('--evidence', help='Path to Bangor missing-evidence JSON.')
    def handle(self,*args,**o):
        if o['apply'] and not o['accept_intake_change']:
            raise CommandError('Use --accept-intake-change to accept the reviewed intake corrections.')
        old_ids=set(UG_IDS)|set(MBA_IDS)|OLD_EXTRA
        if set(IDS)!=old_ids|NEW_IDS:
            raise CommandError('Run the reviewed comparison integration and verify its scope.')
        root=Path(settings.BASE_DIR)
        call_command('preview_bangor_four_computing', **({'evidence':o['evidence']} if o.get('evidence') else {}))
        paths=sorted((root/'logs/bangor').glob('four-computing-preview-*/preview.json'))
        if not paths: raise CommandError('Fresh source-backed preview missing.')
        preview=json.loads(paths[-1].read_text(encoding='utf-8-sig'))
        rows=preview.get('proposals',[])
        if preview.get('university_id')!='UK008' or preview.get('database_changes') is not False or preview.get('blocked') or preview.get('scope_blocked') or {r.get('course_id') for r in rows}!=NEW_IDS or len(rows)!=4:
            raise CommandError('Expected four unblocked source-backed proposals.')
        report={'university_id':'UK008','preview':str(paths[-1]),'database_changes':False,'courses':[]}
        with transaction.atomic():
            plans=[]
            for row in rows:
                cid=row['course_id'];title,url,amount,band=SPECS[cid]
                expected={'start_month':'January','start_year':2027,'academic_year':'2026/27','duration':'1 Year','study_mode':'full_time','course_url':url,'tuition_fee':amount,'currency':'GBP','fee_basis':'annual_tuition'}
                if row.get('proposed')!=expected or row.get('before',{}).get('title')!=title or row.get('course_source',{}).get('url')!=url or FEE not in preview.get('sources',{}) or INTAKE not in preview.get('sources',{}):
                    raise CommandError(cid+': preview differs from the reviewed proposal.')
                try: c=Course.objects.select_for_update().get(university_id='UK008',course_id=cid,is_active=True)
                except Course.DoesNotExist as exc: raise CommandError(cid+': active course missing.') from exc
                ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
                if len(ts)!=1 or ts[0].currency!='GBP':raise CommandError(cid+': expected one international GBP tuition row.')
                t=ts[0];b=row['before']
                for k in ('title','start_month','start_year','duration','location','course_url'):
                    if getattr(c,k)!=b[k]: raise CommandError(cid+': course changed after preview; retry.')
                if money(t.tuition_fee)!=money(b['tuition_fee']) or money(t.scholarship)!=money(b['stored_scholarship']) or (str(t.tuition_deposit) if t.tuition_deposit is not None else None)!=b['stored_deposit']:
                    raise CommandError(cid+': tuition or deposit changed after preview; retry.')
                if c.title!=title or c.level not in ('PG','PGT') or t.scholarship_source_id is not None:
                    raise CommandError(cid+': course or linked legacy award requires review.')
                source=TuitionSource.objects.select_for_update().filter(tuition=t).first()
                if source and (not isinstance(source.raw_fees,dict) or source.raw_fees.get('importer')!=OWNER):
                    raise CommandError(cid+': existing tuition source belongs to another workflow.')
                desired={'start_month':'January','start_year':2027,'intake_months':'January','duration':'1 Year','course_url':url}
                before_course={k:getattr(c,k) for k in desired}
                raw={'importer':OWNER,'verified':True,'academic_year':'2026/27','currency':'GBP','fee_amount':amount,'fee_basis':'annual_tuition','course_url':url,'location':c.location,'course_kind':'postgraduate_taught','source_sha256':preview['sources'][FEE]['sha256'],'course_sha256':row['course_source']['sha256'],'intake_sha256':preview['sources'][INTAKE]['sha256'],'fee_note':row['fee_note'],'intake_note':row['intake_note'],'individual_heading':row['course_source']['heading'],'scholarship_note':'Actual offer-letter award required.','deposit_note':'Amount in offer letter; credited to tuition.'}
                defaults={'academic_year':'2026/27','source_url':FEE,'source_course_code':c.ucas_cao_code or '', 'source_course_name':title,'fee_basis':'annual_tuition','student_contribution':None,'published_total':None,'raw_fees':raw}
                before={'course':before_course,'tuition_fee':money(t.tuition_fee),'scholarship':money(t.scholarship),'scholarship_source_id':t.scholarship_source_id,'source':{k:getattr(source,k) for k in defaults} if source else None}
                after={'course':desired,'tuition_fee':amount,'scholarship':'0.00','scholarship_source_id':None,'source':defaults}
                changed=clean(before)!=clean(after)
                plans.append((c,t,desired,defaults,before,after,changed))
                report['courses'].append({'course_id':cid,'changed':changed,'before':clean(before),'after':clean(after)})
            awards=list(Scholarship.objects.select_for_update().filter(university_id='UK008',name=PG_NAME))
            if len(awards)!=1:raise CommandError('Expected one existing reviewed postgraduate scholarship.')
            rule=ScholarshipRule.objects.select_for_update().filter(scholarship=awards[0]).first()
            old_rule=make_rule();old_rule['conditions']={'course_id':sorted(set(MBA_IDS)|OLD_EXTRA),'fee_status':['INTL']}
            new_rule=make_rule();new_rule['conditions']={'course_id':sorted(set(MBA_IDS)|OLD_EXTRA|NEW_IDS),'fee_status':['INTL']}
            if not rule or not rule.verified or rule.source_url!=AWARD_SOURCE or rule.rules not in (old_rule,new_rule):raise CommandError('Postgraduate scholarship rule differs from reviewed state.')
            policies=list(DepositPolicy.objects.select_for_update().filter(university_id='UK008',academic_year='2026/27'))
            if len(policies)!=1:raise CommandError('Expected one reviewed 2026/27 deposit policy.')
            p=policies[0];old_policy=policy();old_policy['course_ids']=sorted(old_ids)
            new_policy=policy();new_policy['course_ids']=sorted(IDS)
            if not p.verified or p.currency!='GBP' or p.source_url!=PAYMENT_SOURCE or p.rules not in (old_policy,new_policy):raise CommandError('Deposit policy differs from reviewed state.')
            rule_changed=rule.rules!=new_rule;policy_changed=p.rules!=new_policy
            if o['apply']:
                for c,t,desired,defaults,before,after,changed in plans:
                    if not changed:continue
                    for k,v in desired.items():setattr(c,k,v)
                    c.save(update_fields=[*desired,'updated_at'])
                    t.tuition_fee=Decimal(after['tuition_fee']);t.scholarship=Decimal('0');t.save(update_fields=['tuition_fee','scholarship'])
                    TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)
                    TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.course_id,residency='INTL',before=clean(before),after=clean(after))
                if rule_changed:rule.rules=new_rule;rule.reviewed_at=now();rule.save(update_fields=['rules','reviewed_at'])
                if policy_changed:p.rules=new_policy;p.checked_at=now();p.save(update_fields=['rules','checked_at','updated_at'])
            report.update(changed_courses=sum(x[-1] for x in plans),rule_changed=rule_changed,policy_changed=policy_changed,database_changes=bool(o['apply']))
        folder=root/'logs/bangor'/('four-computing-import-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        output=folder/'reconciliation.json';output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        self.stdout.write(f"Course changes: {report['changed_courses']}; rule changes: {int(rule_changed)}; policy changes: {int(policy_changed)}")
        self.stdout.write('Four January 2027 computing routes: GBP 20,500 annual subject-band proposal; individual headings predate this intake. Broadband and Nanotechnology remain pending.')
        self.stdout.write('Actual offer-letter scholarship and deposit assessment required; unverified stored discounts cleared on apply with audit.')
        self.stdout.write('Numeric deposits and EU tuition unchanged. Report: '+str(output))
        self.stdout.write('Applied.' if o['apply'] else 'Preview only. No database records changed.')
