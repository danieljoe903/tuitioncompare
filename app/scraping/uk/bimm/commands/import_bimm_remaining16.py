"""Preview, validate and atomically import independently supported BIMM routes."""
import ast,copy,hashlib,json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bimm.core import MARKER,FIELDS,digest,money,fee_error,expected_course
from app.scraping.uk.bimm.extension16 import OWNER,data,plan,urls as required_urls,defaults as source_defaults

def clean(x):return json.loads(json.dumps(x,cls=DjangoJSONEncoder))
def semantic(x):
    x=copy.deepcopy(clean(x))
    if x.get('source'):x['source']['raw_fees'].pop('evidence',None)
    return x
class Command(BaseCommand):
    help='Preview/apply 16 further BIMM UK fees with provenance, funding scopes and 51 retained review reasons.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true')
        p.add_argument('--accept-campus-change',action='store_true')
        p.add_argument('--accept-classification-change',action='store_true')
        p.add_argument('--accept-intake-change',action='store_true')
        p.add_argument('--use-reviewed-source-review',action='store_true',help='Only after HTTP403: explicitly use checksum-pinned 30 October web-review observations, not original HTML or a live recheck; expires after 14 days.')
        p.add_argument('--use-reviewed-ucas-timeout',action='store_true',help='After three consecutive timeouts only, use dated checksum-pinned official-web observations for the exact reviewed extension UCAS URLs. Does not bypass changed content or HTTP errors; expires after 14 days.')
    def handle(self,*args,**o):
        p=plan();specs=p['proposals'];root=Path(settings.BASE_DIR)
        if len(specs)!=16 or len(p['pending'])!=51 or len(p['snapshot']['courses'])!=67 or len({s['course_id'] for s in specs})!=16:raise CommandError('Unexpected BIMM inventory.')
        if o['apply'] and not o['accept_intake_change']:raise CommandError('Review the 15 September 2027 intake changes; then use --accept-intake-change.')
        views=(root/'app/views.py').read_text(encoding='utf-8-sig')
        if o['apply'] and (MARKER not in views or 'bimm_fee_error(tuition, source)' not in views):raise CommandError('Install the BIMM comparison guard before applying fees.')
        if o['apply'] and (not o.get('accept_campus_change') or not o.get('accept_classification_change')):raise CommandError('Review campus and top-up classification changes; apply requires --accept-campus-change --accept-classification-change.')
        if o['apply'] and 'from app.scraping.uk.bimm.core import comparison_manifest as bimm_manifest' not in views:raise CommandError('Run connect_remaining16.py --apply before importing the 16 fees.')
        ast.parse(views)
        folder=root/'logs/bimm'/('remaining16-import-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);capture=folder/'sources';capture.mkdir()
        report={'university_id':'UK010','status':'in_progress','inventory':102,'supported_proposals':16,'retained_pending':p['pending'],'source_blockers':[],'items':[],'database_changes':False,'applied':False,'funding_scope_storage':'TuitionSource.raw_fees links to the remaining67 funding review and eligibility drafts; original 35 sources and legacy scholarship/rule rows unchanged.','notes':p['notes']}
        target=folder/'reconciliation.json'
        def output():target.write_text(json.dumps(clean(report),indent=2,ensure_ascii=False),encoding='utf-8')
        try:
            urls=sorted({u for s in specs for u in required_urls(s)})
            reviews={x['url']:x for x in data('remaining16_source_observations.json')}
            from app.scraping.uk.bimm.network16 import fetch_page
            def fetch(pair):
                i,u=pair
                return fetch_page(i,u,specs,capture,reviews,use_http403_review=o.get('use_reviewed_source_review',False),use_ucas_timeout_review=o.get('use_reviewed_ucas_timeout',False),today=now().date())
            with ThreadPoolExecutor(max_workers=3) as pool:ev=dict(pool.map(fetch,enumerate(urls)))
            report['evidence']=ev;eligible=[]
            for s in specs:
                issues=[{'url':u,'reason':ev[u]['error']} for u in required_urls(s) if 'error' in ev[u]]
                if issues:report['source_blockers'].append({'course_id':s['course_id'],'reasons':issues})
                else:eligible.append(s)
            report['eligible_proposals']=len(eligible)
            if not eligible:raise CommandError('No proposal passed source checks. No database writes. Inspect '+str(target))
            original={c['course_id']:c for c in p['snapshot']['courses']};oldfees={t['course_id']:t for t in p['snapshot']['tuitions'] if t['residency']=='INTL'};ids={s['course_id'] for s in eligible}
            with transaction.atomic():
                courses=list(Course.objects.select_for_update().filter(university_id='UK010'))
                if {c.pk for c in courses}!=set(original)|set(p['original_verified_ids']):raise CommandError('BIMM 102-course inventory changed; rebuild review before import.')
                list(Tuition.objects.select_for_update().filter(course__university_id='UK010'))
                list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK010'))
                def protected():
                    return clean({'other_courses':list(Course.objects.filter(university_id='UK010').exclude(pk__in=ids).order_by('pk').values()),'other_tuitions':list(Tuition.objects.filter(course__university_id='UK010').exclude(course_id__in=ids,residency='INTL').order_by('pk').values()),'other_sources':list(TuitionSource.objects.filter(tuition__course__university_id='UK010').exclude(tuition__course_id__in=ids,tuition__residency='INTL').order_by('pk').values()),'scholarships':list(Scholarship.objects.filter(university_id='UK010').order_by('pk').values()),'rules':list(ScholarshipRule.objects.filter(scholarship__university_id='UK010').order_by('pk').values()),'deposits':list(DepositPolicy.objects.filter(university_id='UK010').order_by('pk').values())})
                untouched=protected();todo=[]
                for original_id in p['original_verified_ids']:
                    ts=list(Tuition.objects.filter(course_id=original_id,residency='INTL'));src=TuitionSource.objects.filter(tuition=ts[0]).first() if len(ts)==1 else None
                    if len(ts)!=1 or fee_error(ts[0],src):raise CommandError(original_id+': original verified fee guard failed; no extension changes.')
                verified_before=set()
                for current_course in courses:
                    existing=list(Tuition.objects.filter(course=current_course,residency='INTL'))
                    existing_source=TuitionSource.objects.filter(tuition=existing[0]).first() if len(existing)==1 else None
                    if len(existing)==1 and fee_error(existing[0],existing_source) is None:verified_before.add(current_course.pk)
                report['verified_fees_before']=len(verified_before)
                report['projected_verified_after_apply']=len(verified_before|ids)
                for s in eligible:
                    cid=s['course_id'];c=next(c for c in courses if c.pk==cid);ts=list(Tuition.objects.filter(course=c,residency='INTL'))
                    if len(ts)!=1:raise CommandError(cid+': expected exactly one INTL tuition row.')
                    t=ts[0];src=TuitionSource.objects.filter(tuition=t).first();owned=bool(src and isinstance(src.raw_fees,dict) and src.raw_fees.get('importer')==OWNER)
                    if src and not owned:raise CommandError(cid+': provenance belongs to another workflow.')
                    wanted=expected_course(s) if owned else {k:original[cid][k] for k in FIELDS}
                    current={k:getattr(c,k) for k in FIELDS}
                    if current!=wanted or not c.is_active or c.work_placement:raise CommandError(cid+': course drift from reviewed snapshot.')
                    if owned:
                        if fee_error(t,src):raise CommandError(cid+': existing BIMM imported fee or scope changed; refusing overwrite.')
                    else:
                        old=oldfees[cid]
                        if any(money(getattr(t,k))!=money(old[k]) for k in ['tuition_fee','scholarship']) or t.currency!=old['currency'] or t.scholarship_source_id!=old['scholarship_source_id'] or (None if t.tuition_deposit is None else money(t.tuition_deposit))!=(None if old['tuition_deposit'] is None else money(old['tuition_deposit'])):raise CommandError(cid+': legacy fee, scholarship or deposit drift.')
                    selected={u:ev[u] for u in required_urls(s)};defaults=source_defaults(s,selected)
                    before=clean({'course':current,'tuition_fee':money(t.tuition_fee),'scholarship':money(t.scholarship),'tuition_deposit':None if t.tuition_deposit is None else money(t.tuition_deposit),'currency':t.currency,'source':{k:getattr(src,k) for k in defaults} if src else None})
                    after={'course':expected_course(s),'tuition_fee':s['amount'],'scholarship':'0.00','tuition_deposit':None,'currency':s['currency'],'source':defaults}
                    item={'course_id':cid,'changed':semantic(before)!=semantic(after),'before':before,'after':after};report['items'].append(item);todo.append((c,t,src,s,defaults,item))
                if o['apply']:
                    for c,t,src,s,defaults,item in todo:
                        if item['changed']:
                            for k,v in s['course_changes'].items():setattr(c,k,v)
                            c.save(update_fields=[*s['course_changes'],'updated_at'])
                            t.tuition_fee=s['amount'];t.scholarship=0;t.tuition_deposit=None;t.currency=s['currency'];t.save(update_fields=['tuition_fee','scholarship','tuition_deposit','currency'])
                            src=TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)[0]
                            TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.pk,residency='INTL',before=item['before'],after=clean(item['after']))
                        t.refresh_from_db()
                        if fee_error(t,src):raise CommandError(c.pk+': post-import guard failed; transaction rolled back.')
                    if protected()!=untouched:raise CommandError('Protected records changed; transaction rolled back.')
                    report['applied']=True;report['database_changes']=any(i['changed'] for i in report['items'])
            report['changed_courses']=sum(x['changed'] for x in report['items']);report['remaining_after_apply']=102-len(verified_before|ids);output()
        except Exception as exc:
            report['error']=type(exc).__name__+': '+str(exc);report['database_changes']=False;report['applied']=False;output()
            if isinstance(exc,CommandError):raise CommandError(str(exc)+' Report: '+str(target)) from exc
            raise CommandError(str(exc)+' Report: '+str(target)) from exc
        self.stdout.write('Reviewed: 102; eligible: %s; source-blocked: %s; retained other reviews: 51.'%(len(eligible),len(report['source_blockers'])))
        self.stdout.write('Course/fee changes: '+str(report['changed_courses'])+'. No applicant award or deposit inferred.')
        for x in report['source_blockers']:self.stdout.write('BLOCKED '+x['course_id']+': '+str(x['reasons']))
        self.stdout.write('Report: '+str(target));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database writes.')
