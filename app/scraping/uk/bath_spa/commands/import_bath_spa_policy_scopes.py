"""Import source-reviewed conditional policies, never numeric fees or deposits."""
import copy,hashlib,json
from pathlib import Path
from urllib.parse import urlparse
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bath_spa.calculation import manifest,fee_error
from app.scraping.uk.bath_spa.policies import OWNER,YEAR,AWARD_SOURCE,PAYMENT_SOURCE,FINANCE_SOURCE,NAME,NOTE,scope,make_rule,make_policy,validate_policy_sources

def clean(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
class Command(BaseCommand):
    help='Preview/apply 46 conditional Bath IRO scopes and individual deposit information; one distance route excluded. No tuition or legacy-award edits.'
    def add_arguments(self,p):p.add_argument('--apply',action='store_true')
    def handle(self,*args,**o):
        root=Path(settings.BASE_DIR);folder=root/'logs/bath_spa'/('policy-scopes-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);capture=folder/'sources';capture.mkdir();pages={};evidence={}
        for i,url in enumerate([AWARD_SOURCE,PAYMENT_SOURCE,FINANCE_SOURCE]):
            try:
                with requests.get(url,timeout=(15,45),stream=True) as response:
                    response.raise_for_status()
                    if urlparse(response.url).hostname!='www.bathspa.ac.uk':raise ValueError('Unexpected policy source host.')
                    raw=bytearray()
                    for chunk in response.iter_content(65536):
                        raw.extend(chunk)
                        if len(raw)>6000000:raise ValueError('Policy source exceeds size limit.')
                raw=bytes(raw)
                if not raw:raise ValueError('Empty source capture.')
                name='source-%02d.html'%i;(capture/name).write_bytes(raw);pages[url]=raw;evidence[url]={'file':name,'sha256':hashlib.sha256(raw).hexdigest()}
            except Exception as exc:
                (folder/'source-error.json').write_text(json.dumps({'url':url,'error':str(exc),'database_changes':False},indent=2));raise CommandError('Source capture failed; no database writes. Report: '+str(folder/'source-error.json')) from exc
        try:validate_policy_sources(pages)
        except ValueError as exc:raise CommandError(str(exc)+' No database writes.') from exc
        ids=scope()
        if len(manifest())!=47 or len(ids)!=46 or 'C_UK009_76' in ids:raise CommandError('Unexpected reviewed fee/campus scope.')
        if o['apply'] and '# Bath Spa confirmed policy scopes v1' not in (root/'app/views.py').read_text(encoding='utf-8-sig'):raise CommandError('Run connect_policy_scope.py --apply before applying policy rules.')
        report={'owner':OWNER,'university_id':'UK009','academic_year':YEAR,'status':'in_progress','database_changes':False,'sources_revalidated':True,'evidence':evidence,'conditional_award_course_ids':ids,'individual_deposit_information_course_ids':ids,'out_of_scope_courses':{'C_UK009_76':'MA Counselling and Psychotherapy Practice: distance learning; no Bath-campus IRO or campus/CAS deposit applicability inferred.'},'cohort_caveat':'Published IRO page is undated; only an explicitly university-confirmed first-year 2027/28 tuition reduction is calculable. No annual recurrence inferred.','other_awards':'2026/27 Alumni/Foundation Progression terms and dated competitive/cash awards are retained as pending or non-tuition; not rolled into 2027/28 and not stacked.','numeric_deposits_created':0,'tuition_changes':0,'scholarship_items':[]}
        with transaction.atomic():
            courses=list(Course.objects.select_for_update().filter(university_id='UK009'))
            if len(courses)!=108:raise CommandError('108-course inventory changed; reconcile first.')
            for cid in manifest():
                c=next((c for c in courses if c.pk==cid),None)
                if not c:raise CommandError('Reviewed course missing: '+cid)
                ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
                source=TuitionSource.objects.select_for_update().filter(tuition=ts[0]).first() if len(ts)==1 else None
                if len(ts)!=1 or fee_error(ts[0],source) is not None:raise CommandError(cid+': all 47 reviewed fee guards must pass before adding policy scope.')
            def protected():return clean({'courses':list(Course.objects.filter(university_id='UK009').order_by('pk').values()),'tuitions':list(Tuition.objects.filter(course__university_id='UK009').order_by('pk').values()),'sources':list(TuitionSource.objects.filter(tuition__course__university_id='UK009').order_by('pk').values()),'legacy_scholarships':list(Scholarship.objects.filter(university_id='UK009').exclude(name__in=[NAME+' — UG',NAME+' — PG']).order_by('pk').values())})
            before=protected();todo=[]
            for level in ['UG','PG']:
                name=NAME+' — '+level;awards=list(Scholarship.objects.select_for_update().filter(university_id='UK009',name=name))
                if len(awards)>1:raise CommandError('Duplicate managed scholarship: '+name)
                award=awards[0] if awards else None;rule=ScholarshipRule.objects.select_for_update().filter(scholarship=award).first() if award else None
                if award and (not rule or not isinstance(rule.rules,dict) or rule.rules.get('importer')!=OWNER):raise CommandError('Managed scholarship/rule ownership mismatch.')
                fields=dict(level=level,eligibility='Accepted exact-course offer; outside-UK eligible international applicant; full international fees; full-time eligible Bath route; no Institute for Education tuition bursary; explicit first-year tuition-reduction confirmation.',award_type='Conditional tuition reduction',award_value='Confirmed GBP 2,000; first year only',currency='GBP',deadline=None,requirements=NOTE,description=NOTE,url=AWARD_SOURCE)
                desired=make_rule(level);old={'scholarship':{k:getattr(award,k) for k in fields} if award else None,'rules':rule.rules if rule else None,'verified':rule.verified if rule else None,'source_url':rule.source_url if rule else None}
                after={'scholarship':fields,'rules':desired,'verified':True,'source_url':AWARD_SOURCE};changed=clean(old)!=clean(after)
                report['scholarship_items'].append({'level':level,'course_scope_count':len(desired['conditions']['course_id']),'changed':changed,'before':clean(old),'after':clean(after)})
                todo.append((award,name,fields,desired,changed))
            policies=list(DepositPolicy.objects.select_for_update().filter(university_id='UK009',academic_year=YEAR))
            if len(policies)>1:raise CommandError('Multiple deposit policies require review.')
            policy=policies[0] if policies else None
            if policy and (not isinstance(policy.rules,dict) or policy.rules.get('importer')!=OWNER):raise CommandError('Another workflow owns the current deposit policy.')
            defaults={'currency':'GBP','rules':make_policy(),'source_url':PAYMENT_SOURCE,'source_text':make_policy()['note'],'verified':True}
            old={k:getattr(policy,k) for k in defaults} if policy else None;pc=clean(old)!=clean(defaults);report['deposit_policy']={'changed':pc,'before':clean(old),'after':defaults}
            report['changed_scholarship_items']=sum(x[-1] for x in todo);report['changed_deposit_policies']=int(pc)
            if o['apply']:
                for award,name,fields,desired,changed in todo:
                    if not changed:continue
                    if award:
                        for k,v in fields.items():setattr(award,k,v)
                        award.save(update_fields=list(fields))
                    else:award=Scholarship.objects.create(university_id='UK009',name=name,**fields)
                    ScholarshipRule.objects.update_or_create(scholarship=award,defaults={'rules':desired,'verified':True,'source_url':AWARD_SOURCE,'reviewed_at':now()})
                if pc:DepositPolicy.objects.update_or_create(university_id='UK009',academic_year=YEAR,defaults={**defaults,'source_sha256':evidence[PAYMENT_SOURCE]['sha256'],'checked_at':now()})
                if protected()!=before:raise CommandError('Protected fee/course/provenance or legacy scholarship changed; transaction rolled back.')
                report['database_changes']=bool(report['changed_scholarship_items'] or pc)
        path=folder/'reconciliation.json';path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        follow=root/'logs/bath_spa/audit-followups'/('policy_scopes_'+('applied' if o['apply'] else 'preview')+'.json');follow.parent.mkdir(parents=True,exist_ok=True);follow.write_text(path.read_text(encoding='utf-8'),encoding='utf-8')
        self.stdout.write('Conditional first-year IRO scope: 46 courses; distance route excluded: 1.')
        self.stdout.write('Scholarship item changes: %s; deposit policy changes: %s; tuition/numeric deposit changes: 0.'%(report['changed_scholarship_items'],int(pc)))
        self.stdout.write('Published terms do not establish automatic 2027/28 recurrence. Exact saved university confirmation and all eligibility facts are required for GBP 2,000 deduction. Deposit amount/deadline remain individually confirmed.')
        self.stdout.write('Report: '+str(path));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database writes.')
