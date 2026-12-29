"""Combined 47-case review and guarded independent corrections/import proposals."""
import ast,copy,json
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bimm.core import fee_error
from app.scraping.uk.bimm import remaining47 as X
from app.scraping.uk.bimm import detail_corrections as D
from app.scraping.uk.bimm.duplicate_retirement import read_retirement,PAIRS

def clean(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
def semantic(v):
    v=copy.deepcopy(v)
    if v.get('source'):
        raw=v['source'].get('raw_fees',{});raw.pop('evidence',None)
        if isinstance(raw.get(X.KEY),dict):raw[X.KEY].pop('evidence',None)
    # MySQL FloatFields serialize 16950.0; proposal amounts use 16950.00.
    # Compare only known amount fields numerically; keep null distinct from zero.
    for section, fields in [('tuition', ('tuition_fee', 'scholarship', 'tuition_deposit')),
                            ('source', ('student_contribution', 'published_total'))]:
        values=v.get(section)
        if isinstance(values,dict):
            for field in fields:
                if values.get(field) is not None:
                    amount=Decimal(str(values[field]))
                    if not amount.is_finite():raise ValueError('Non-finite amount: '+field)
                    values[field]=amount
    return v
class Command(BaseCommand):
    help='Review all 47 BIMM cases; guarded import of two Berlin 2026 annual EUR fees and two detail corrections.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true')
        p.add_argument('--accept-course-change',action='store_true',help='Accept the explicit full-time Berlin MA scopes, BMus correction and Documentary Berlin/2027 correction shown by preview.')
        p.add_argument('--use-reviewed-source-review',action='store_true',help='Only after HTTP403: use pinned 30 October official-web observations, at most 14 days old; not original HTML.')
    def handle(self,*args,**o):
        p=X.plan();specs=p['proposals'];root=Path(settings.BASE_DIR);ids={s['course_id'] for s in specs}
        if len(p['reviewed_records'])!=47 or len(ids)!=4 or len(X.fee_specs())!=2:raise CommandError('Unexpected remaining-47 scope.')
        if o.get('apply') and not o.get('accept_course_change'):raise CommandError('Review the preview; --apply also requires --accept-course-change.')
        views=(root/'app/views.py').read_text(encoding='utf-8-sig');ast.parse(views)
        route_anchors=['# BIMM course-country routing v1','bimm_country_query(country)','bimm = university_id == "UK010"','bimm_country_for(course) != country','"GERMANY": "DE"']
        if o.get('apply') and not all(a in views for a in route_anchors):raise CommandError('Run connect_remaining47.py --apply before importing overseas fees; complete routing anchors required.')
        folder=root/'logs/bimm'/('remaining47-review-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);capture=folder/'sources';capture.mkdir();target=folder/'reconciliation.json'
        report={'university_id':'UK010','status':'in_progress','reviewed_records':p['reviewed_records'],'source_blockers':[],'items':[],'database_changes':False,'applied':False,'combined_register_changed':False,'funding_policy_table_changes':False,'records_deleted':0,'foreign_campus_routing':p['foreign_course_countries']}
        def output():target.write_text(json.dumps(clean(report),indent=2,ensure_ascii=False),encoding='utf-8')
        def verified():
            for cid in p['protected_verified_ids']:
                rows=list(Tuition.objects.filter(course_id=cid,residency='INTL'));src=TuitionSource.objects.filter(tuition=rows[0]).first() if len(rows)==1 else None
                if len(rows)!=1 or fee_error(rows[0],src):raise CommandError(cid+': original 51 verified-fee guard failed.')
        try:
            verified();self.stdout.write('Reviewing 47 cases; checking six source URLs with three workers and bounded retries...')
            def retrieve(pair):return X.fetch(pair[0],pair[1],capture,allow_403=o.get('use_reviewed_source_review',False),today=now().date())
            with ThreadPoolExecutor(max_workers=3) as pool:ev=dict(pool.map(retrieve,enumerate(sorted(p['sources']))))
            report['evidence']=ev;eligible=[]
            for s in specs:
                issues=[{'url':u,'reason':ev[u]['error']} for u in s['required_urls'] if 'error' in ev[u]]
                if issues:report['source_blockers'].append({'course_id':s['course_id'],'reasons':issues})
                else:eligible.append(s)
            eligible_ids={s['course_id'] for s in eligible};original={c['course_id']:c for c in p['pending_snapshot']}
            with transaction.atomic():
                courses={c.pk:c for c in Course.objects.select_for_update().filter(university_id='UK010')}
                if set(courses)!=set(p['all_course_ids']):raise CommandError('BIMM course inventory changed.')
                list(Tuition.objects.select_for_update().filter(course__university_id='UK010'));list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK010'))
                verified()
                for canonical,retired in PAIRS:
                    t=Tuition.objects.get(course_id=retired,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first()
                    if read_retirement(courses[retired],src) is None or not courses[canonical].is_active:raise CommandError('Existing retirement/canonical guard failed: '+retired)
                for cid in ['C_UK010_50','C_UK010_54']:
                    t=Tuition.objects.get(course_id=cid,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first();v=D.read_review(courses[cid],src)
                    if not v or v['details'].get('international_admissions')!='not_accepted':raise CommandError(cid+': existing restriction guard failed.')
                def protected():return clean({'courses':list(Course.objects.filter(university_id='UK010').exclude(pk__in=eligible_ids).order_by('pk').values()),'tuition':list(Tuition.objects.filter(course__university_id='UK010').exclude(course_id__in=[s['course_id'] for s in eligible if s['kind']=='fee'],residency='INTL').order_by('pk').values()),'sources':list(TuitionSource.objects.filter(tuition__course__university_id='UK010').exclude(tuition__course_id__in=eligible_ids,tuition__residency='INTL').order_by('pk').values()),'scholarships':list(Scholarship.objects.filter(university_id='UK010').order_by('pk').values()),'rules':list(ScholarshipRule.objects.filter(scholarship__university_id='UK010').order_by('pk').values()),'deposits':list(DepositPolicy.objects.filter(university_id='UK010').order_by('pk').values())})
                untouched=protected();todo=[]
                # All original non-target pending snapshots must remain stable.
                for cid,old in original.items():
                    if cid not in ids and any(getattr(courses[cid],k)!=old[k] for k in X.FIELDS):raise CommandError(cid+': remaining course drift; refresh this combined review.')
                for s in specs:
                    c=courses[s['course_id']];rows=list(Tuition.objects.filter(course=c,residency='INTL'))
                    if len(rows)!=1:raise CommandError(c.pk+': expected one INTL fee row; no tuition placeholder created.')
                    t=rows[0];src=TuitionSource.objects.filter(tuition=t).first();raw=src.raw_fees if src else {};owned=(isinstance(raw,dict) and (raw.get('importer')==X.OWNER or isinstance(raw.get(X.KEY),dict) and raw[X.KEY].get('owner')==X.OWNER))
                    if owned:
                        if (fee_error(t,src) if s['kind']=='fee' else not X.valid_detail(c,src)):raise CommandError(c.pk+': owned course/fee/source drift; refusing overwrite.')
                    else:
                        if any(getattr(c,k)!=original[c.pk][k] for k in X.FIELDS):raise CommandError(c.pk+': original course snapshot drift.')
                        if src and (not isinstance(raw,dict) or raw.get('verified') is True):raise CommandError(c.pk+': foreign verified provenance blocks import.')
                        original_fee=next(x for x in p['original_target_tuitions'] if x['course_id']==c.pk)
                        for key in ['tuition_fee','scholarship','tuition_deposit','currency','scholarship_source_id']:
                            value=getattr(t,key);wanted=original_fee[key]
                            if key in ['tuition_fee','scholarship','tuition_deposit'] and value is not None and wanted is not None:value=Decimal(str(value));wanted=Decimal(str(wanted))
                            if value!=wanted:raise CommandError(c.pk+': legacy tuition/award/deposit drift; refusing overwrite.')
                    if c.pk not in eligible_ids:continue
                    keys=['academic_year','source_url','source_course_code','source_course_name','fee_basis','student_contribution','published_total','raw_fees']
                    before=clean({'course':{k:getattr(c,k) for k in X.FIELDS},'tuition':{k:getattr(t,k) for k in ['tuition_fee','scholarship','tuition_deposit','currency','scholarship_source_id']},'source':{k:getattr(src,k) for k in keys} if src else None})
                    if s['kind']=='fee':
                        defaults=X.source_defaults(s,ev);after={'course':X.expected(s),'tuition':{'tuition_fee':s['amount'],'scholarship':'0.00','tuition_deposit':None,'currency':'EUR','scholarship_source_id':None},'source':defaults}
                    else:
                        defaults=copy.deepcopy(before['source']) if src else {'academic_year':'','source_url':s['required_urls'][0],'source_course_code':c.ucas_cao_code,'source_course_name':s['metadata']['official_award'],'fee_basis':'unverified_details','student_contribution':None,'published_total':None,'raw_fees':{}}
                        defaults['raw_fees'].update({X.KEY:X.detail_receipt(s,ev),'verified':False});after={'course':X.expected(s),'tuition':before['tuition'],'source':defaults}
                    item={'course_id':c.pk,'kind':s['kind'],'changed':semantic(before)!=semantic(after),'before':before,'after':clean(after)};report['items'].append(item);todo.append((c,t,src,s,defaults,item))
                if o.get('apply') and not eligible:raise CommandError('All four proposals blocked; no writes.')
                if o.get('apply'):
                    for c,t,src,s,defaults,item in todo:
                        if item['changed']:
                            for k,v in s['course_changes'].items():setattr(c,k,v)
                            c.save(update_fields=[*s['course_changes'],'updated_at'])
                            if s['kind']=='fee':
                                t.tuition_fee=s['amount'];t.currency='EUR';t.scholarship=0;t.tuition_deposit=None;t.scholarship_source_id=None;t.save(update_fields=['tuition_fee','currency','scholarship','tuition_deposit','scholarship_source'])
                            src=TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)[0];TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.pk,residency='INTL',before=item['before'],after=item['after'])
                        if (fee_error(t,src) if s['kind']=='fee' else not X.valid_detail(c,src)):raise CommandError(c.pk+': post-import guard failed; rollback.')
                    verified()
                    if protected()!=untouched:raise CommandError('Protected course/fee/policy data changed; rollback.')
                    report.update(applied=True,database_changes=any(x['changed'] for x in report['items']))
                report['changed_records']=sum(x['changed'] for x in report['items']);report['eligible_fee_proposals']=sum(s['kind']=='fee' for s in eligible);report['eligible_detail_proposals']=sum(s['kind']=='details' for s in eligible)
            output()
        except Exception as exc:
            report.update(error=type(exc).__name__+': '+str(exc),database_changes=False,applied=False);output();raise CommandError(str(exc)+' Report: '+str(target)) from exc
        self.stdout.write('Reviewed: 47; eligible fees: %s; eligible details: %s; source-blocked records: %s; changed records: %s.'%(report['eligible_fee_proposals'],report['eligible_detail_proposals'],len(report['source_blockers']),report['changed_records']))
        for x in report['source_blockers']:self.stdout.write('BLOCKED '+x['course_id']+': '+str(x['reasons']))
        self.stdout.write('Original 51 verified fees, restrictions, retirements and other records protected. No real applicant award or deposit inferred.')
        self.stdout.write('Report: '+str(target));self.stdout.write('Applied.' if report['applied'] else 'Preview only; no database writes.')
