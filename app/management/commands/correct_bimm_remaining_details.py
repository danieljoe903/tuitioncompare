"""Guarded course-details/restriction import with a duplicate relationship audit."""
import copy,json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm.detail_corrections import OWNER,KEY,FIELDS,plan,expected,metadata,read_review,fetch,duplicate_audit

def clean(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
def semantic(v):
    v=copy.deepcopy(v)
    if v.get('source'):
        own=v['source'].get('raw_fees',{}).get(KEY,{})
        if isinstance(own,dict):own.pop('evidence',None)
    return v
class Command(BaseCommand):
    help='Preview/apply six BIMM detail corrections and three 2027 international restrictions; audit duplicate references without retiring records.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true')
        p.add_argument('--accept-intake-change',action='store_true')
        p.add_argument('--use-reviewed-source-review',action='store_true',help='Permit pinned 30 October observations only after HTTP403, at most 14 days old.')
        p.add_argument('--use-reviewed-ucas-timeout',action='store_true',help='Permit pinned observations only after three consecutive timeouts on exact reviewed UCAS URLs; not DNS/disconnect errors.')
    def handle(self,*args,**o):
        p=plan();specs=p['items'];ids={s['course_id'] for s in specs}
        if len(ids)!=9 or len(p['protected_verified_ids'])!=51 or ids&set(p['protected_verified_ids']):raise CommandError('Unexpected correction inventory.')
        if o.get('apply') and not o.get('accept_intake_change'):raise CommandError('Apply requires --accept-intake-change after reviewing the preview.')
        folder=Path(settings.BASE_DIR)/'logs/bimm'/('detail-corrections-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);capture=folder/'sources';capture.mkdir()
        report={'university_id':'UK010','status':'in_progress','items':[],'source_blockers':[],'database_changes':False,'applied':False,'numeric_fee_changes':False,'funding_rule_changes':False,'duplicate_retirements':0,'combined_register_changed':False}
        target=folder/'reconciliation.json'
        def output():target.write_text(json.dumps(clean(report),indent=2,ensure_ascii=False),encoding='utf-8')
        def verified_guards():
            valid=[]
            if set(comparison_manifest())!=set(p['protected_verified_ids']):raise CommandError('Installed verified manifest differs from the reviewed 51.')
            for cid in p['protected_verified_ids']:
                fees=list(Tuition.objects.filter(course_id=cid,residency='INTL'));src=TuitionSource.objects.filter(tuition=fees[0]).first() if len(fees)==1 else None
                if len(fees)!=1 or fee_error(fees[0],src):raise CommandError(cid+': verified fee guard failed; no correction writes.')
                valid.append(cid)
            return valid
        try:
            verified_guards();urls=sorted(p['sources']);self.stdout.write('Checking '+str(len(urls))+' source URLs with 3 attempts and 3 workers...')
            def retrieve(pair):return fetch(pair[0],pair[1],capture,allow_403=o.get('use_reviewed_source_review',False),allow_timeout=o.get('use_reviewed_ucas_timeout',False),today=now().date())
            with ThreadPoolExecutor(max_workers=3) as pool:ev=dict(pool.map(retrieve,enumerate(urls)))
            report['evidence']=ev;eligible=[]
            for s in specs:
                blocked=[{'url':u,'reason':ev[u]['error']} for u in s['required_urls'] if 'error' in ev[u]]
                if blocked:report['source_blockers'].append({'course_id':s['course_id'],'reasons':blocked})
                else:eligible.append(s)
            eligible_ids={s['course_id'] for s in eligible};report['eligible_records']=len(eligible)
            with transaction.atomic():
                courses={c.pk:c for c in Course.objects.select_for_update().filter(university_id='UK010')}
                if set(courses)!=set(p['protected_verified_ids'])|{c['course_id'] for c in p['pending_snapshot']}:raise CommandError('BIMM course inventory changed.')
                list(Tuition.objects.select_for_update().filter(course__university_id='UK010'));list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK010'))
                def protected():return clean({'courses':list(Course.objects.filter(university_id='UK010').exclude(pk__in=eligible_ids).order_by('pk').values()),'tuition':list(Tuition.objects.filter(course__university_id='UK010').order_by('pk').values()),'sources':list(TuitionSource.objects.filter(tuition__course__university_id='UK010').exclude(tuition__course_id__in=eligible_ids,tuition__residency='INTL').order_by('pk').values()),'scholarships':list(Scholarship.objects.filter(university_id='UK010').order_by('pk').values()),'rules':list(ScholarshipRule.objects.filter(scholarship__university_id='UK010').order_by('pk').values()),'deposits':list(DepositPolicy.objects.filter(university_id='UK010').order_by('pk').values())})
                untouched=protected();original={c['course_id']:c for c in p['pending_snapshot']};todo=[]
                # Check all managed rows, even when their current source retrieval was blocked.
                for s in specs:
                    c=courses[s['course_id']];fees=list(Tuition.objects.filter(course=c,residency='INTL'))
                    if len(fees)!=1:raise CommandError(c.pk+': expected one INTL tuition row; no placeholder tuition will be invented.')
                    t=fees[0];src=TuitionSource.objects.filter(tuition=t).first();raw=copy.deepcopy(src.raw_fees) if src else {}
                    if not isinstance(raw,dict) or raw.get('verified') is True:raise CommandError(c.pk+': foreign or verified source requires separate review.')
                    own=raw.get(KEY)
                    if own is not None and read_review(c,src) is None:raise CommandError(c.pk+': existing correction metadata/course drift; refusing overwrite.')
                    wanted=expected(s) if own else {k:original[c.pk][k] for k in FIELDS}
                    if any(getattr(c,k)!=v for k,v in wanted.items()):raise CommandError(c.pk+': course drift from original or owned corrected scope.')
                    if c.pk not in eligible_ids:continue
                    defaults={k:getattr(src,k) for k in ['academic_year','source_url','source_course_code','source_course_name','fee_basis','student_contribution','published_total','raw_fees']} if src else {'academic_year':'','source_url':s['required_urls'][0],'source_course_code':s['changes'].get('ucas_cao_code',c.ucas_cao_code),'source_course_name':s['changes'].get('title',c.title),'fee_basis':'unverified_details','student_contribution':None,'published_total':None,'raw_fees':{}}
                    before=clean({'course':{k:getattr(c,k) for k in FIELDS},'source':defaults if src else None})
                    defaults=copy.deepcopy(defaults);defaults['raw_fees'][KEY]=metadata(s,ev);defaults['raw_fees']['verified']=False
                    after=clean({'course':expected(s),'source':defaults});changed=semantic(before)!=semantic(after)
                    report['items'].append({'course_id':c.pk,'kind':s['kind'],'changed':changed,'course_changed':before['course']!=after['course'],'before':before,'after':after});todo.append((c,t,src,s,defaults,changed))
                report['duplicate_relationship_audit']=duplicate_audit(courses)
                if o.get('apply') and not eligible:raise CommandError('No correction passed source checks; no writes.')
                if o.get('apply'):
                    for c,t,src,s,defaults,changed in todo:
                        if changed:
                            for k,v in s['changes'].items():setattr(c,k,v)
                            c.save(update_fields=[*s['changes'],'updated_at'])
                            src=TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)[0]
                            item=next(x for x in report['items'] if x['course_id']==c.pk);TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.pk,residency='INTL',before=item['before'],after=item['after'])
                        if read_review(c,src) is None or fee_error(t,src) is None:raise CommandError(c.pk+': pending-only metadata post-check failed; rollback.')
                    verified_guards()
                    if protected()!=untouched:raise CommandError('Protected fee/course/policy records changed; rollback.')
                    report['applied']=True;report['database_changes']=any(x['changed'] for x in report['items'])
                report['changed_records']=sum(x['changed'] for x in report['items']);report['changed_course_fields']=sum(x['course_changed'] for x in report['items']);report['verified_guards_passed']=51
            output()
        except Exception as exc:
            report.update(error=type(exc).__name__+': '+str(exc),applied=False,database_changes=False);output();raise CommandError(str(exc)+' Report: '+str(target)) from exc
        self.stdout.write('Eligible records: %s; source-blocked: %s; changed records: %s; course-detail changes: %s.'%(len(eligible),len(report['source_blockers']),report['changed_records'],report['changed_course_fields']))
        for x in report['source_blockers']:self.stdout.write('BLOCKED '+x['course_id']+': '+str(x['reasons']))
        self.stdout.write('Verified fee guards: 51/51. No numeric fee, scholarship-rule or deposit-policy changes. Duplicate audit only; no retirement.')
        self.stdout.write('Report: '+str(target));self.stdout.write('Applied.' if report['applied'] else 'Preview only; no database writes.')
