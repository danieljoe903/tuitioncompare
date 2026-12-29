"""Preview/apply the exact 65 reviewed Birkbeck routes as one guarded transaction."""
import ast,copy,hashlib,json
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from pathlib import Path
import requests
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils import timezone
from app.models import Course,University,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.birkbeck import core as B

def clean(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
def semantic(v):
    v=copy.deepcopy(clean(v))
    if v.get('source'):v['source']['raw_fees'].pop('evidence',None)
    return v
def fetch(s,folder,use_reviewed=False):
    today=B.today_local();p=B.plan()
    try:
        r=requests.get(s['course_url'],timeout=(10,40),headers={'User-Agent':'TuitionCompare source verification'})
        r.raise_for_status();blob=r.content;html=blob.decode('utf-8');B.validate_source(s,html)
        checked=today;method='live_http_validated'
    except requests.RequestException as exc:
        status=getattr(getattr(exc,'response',None),'status_code',None)
        allowed=isinstance(exc,(requests.Timeout,requests.ConnectionError)) or status in (403,429)
        if not use_reviewed or not allowed:raise
        checked=date.fromisoformat(p['assessment_date'])
        if not checked<=today<=checked+timedelta(days=p['evidence_max_age_days']):raise ValueError('Reviewed source capture expired.') from exc
        path=Path(settings.BASE_DIR)/'data/universities/uk/birkbeck/taught65-fees-funding'/s['source_file'];blob=path.read_bytes()
        if hashlib.sha256(blob).hexdigest()!=s['source_sha256']:raise ValueError('Reviewed source capture checksum changed.')
        B.validate_source(s,blob.decode('utf-8'));method='reviewed_capture_after_http_failure'
    sha=hashlib.sha256(blob).hexdigest();(folder/(sha+'.html')).write_bytes(blob)
    ev=dict(url=s['course_url'],sha256=sha,method=method,checked_on=checked.isoformat(),expires_on=(checked+timedelta(days=p['evidence_max_age_days'])).isoformat(),proposal_sha256=B.digest(s))
    reason=B.evidence_error(s,ev,today=today)
    if reason:raise ValueError(reason)
    return ev

class Command(BaseCommand):
    help='Preview or atomically import 65 Birkbeck 2027/28 annual international fees with scope and expiry guards.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true')
        p.add_argument('--accept-intake-change',action='store_true')
        p.add_argument('--accept-duration-change',action='store_true',help='Accept MA Creative Writing: two stored years to one year full-time.')
        p.add_argument('--use-reviewed-source-review',action='store_true',help='Only after HTTP403/429 or network failure, use pinned 31 October source captures, valid for 14 days. Never bypass changed content or 404.')
    def handle(self,*args,**o):
        p=B.plan();B.funding();specs=p['specs'];root=Path(settings.BASE_DIR)
        if len(specs)!=65 or len({s['course_id'] for s in specs})!=65:raise CommandError('Expected exactly 65 reviewed routes.')
        if o['apply'] and not(o['accept_intake_change'] and o['accept_duration_change']):raise CommandError('Apply requires --accept-intake-change and --accept-duration-change after reviewing the preview.')
        views=(root/'app/views.py').read_text(encoding='utf-8-sig');ast.parse(views)
        hooks=[B.MARKER,'birkbeck_fee_error(tuition, source)','birkbeck_calculate if birkbeck else','birkbeck_selection_error(request, course.course_id)','metadata.update(birkbeck_metadata(source, raw))','birkbeck_deposit(tuition=tuition','"UK010", "UK011"']
        if o['apply'] and any(h not in views for h in hooks):raise CommandError('Install the complete Birkbeck comparison connector before applying fees.')
        folder=root/'logs/birkbeck'/('taught65-import-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        captures=folder/'sources';captures.mkdir();target=folder/'reconciliation.json'
        report=dict(university_id='UK011',status='in_progress',supported_proposals=65,source_blockers=[],items=[],database_changes=False,applied=False,combined_register_changed=False,scholarship_awards_inferred=0,applicant_deposit_quotes_inferred=0)
        def output():target.write_text(json.dumps(clean(report),indent=2,ensure_ascii=False),encoding='utf-8')
        try:
            # Shared undergraduate/foundation pages are fetched once, then validated for each exact route.
            groups={}
            for s in specs:groups.setdefault(s['course_url'],[]).append(s)
            def get(pair):
                url,group=pair
                try:
                    ev=fetch(group[0],captures,o['use_reviewed_source_review'])
                    html=(captures/(ev['sha256']+'.html')).read_text(encoding='utf-8')
                    entries={}
                    for s in group:
                        B.validate_source(s,html);entries[s['course_id']]={**ev,'proposal_sha256':B.digest(s)}
                    return entries,None
                except Exception as exc:return {},{'url':url,'reason':str(exc),'course_ids':[s['course_id'] for s in group]}
            evidence={}
            with ThreadPoolExecutor(max_workers=6) as pool:
                for entries,error in pool.map(get,groups.items()):
                    evidence.update(entries)
                    if error:report['source_blockers'].append(error)
            report['evidence']=evidence;report['source_checks_passed']=len(evidence)
            if report['source_blockers']:raise CommandError('At least one exact source failed; no courses imported. Inspect source_blockers.')
            ids={s['course_id'] for s in specs};original={c['course_id']:c for c in p['snapshot']['courses']}
            oldfees={t['course_id']:t for t in p['snapshot']['tuitions'] if t['residency']=='INTL'}
            def protected():
                qs={'universities':University.objects.all(),'courses':Course.objects.exclude(pk__in=ids),'tuitions':Tuition.objects.exclude(course_id__in=ids,residency='INTL'),'sources':TuitionSource.objects.exclude(tuition__course_id__in=ids,tuition__residency='INTL'),'scholarships':Scholarship.objects.all(),'rules':ScholarshipRule.objects.all(),'deposits':DepositPolicy.objects.all(),'other_audits':TuitionUpdateAudit.objects.exclude(course_identifier__in=ids)}
                return {k:B.digest(clean(list(q.order_by(q.model._meta.pk.name).values()))) for k,q in qs.items()}
            with transaction.atomic():
                courses=list(Course.objects.select_for_update().filter(university_id='UK011'))
                if {c.pk for c in courses}!=set(original):raise CommandError('Birkbeck 108-course inventory changed; re-review before import.')
                list(Tuition.objects.select_for_update().filter(course_id__in=ids,residency='INTL'))
                list(TuitionSource.objects.select_for_update().filter(tuition__course_id__in=ids,tuition__residency='INTL'))
                untouched=protected();todo=[]
                for s in specs:
                    cid=s['course_id'];c=next(c for c in courses if c.pk==cid);ts=list(Tuition.objects.filter(course=c,residency='INTL'))
                    if len(ts)!=1:raise CommandError(cid+': expected exactly one international tuition row.')
                    t=ts[0];src=TuitionSource.objects.filter(tuition=t).first();owned=bool(src and isinstance(src.raw_fees,dict) and src.raw_fees.get('importer')==B.OWNER)
                    if src and not owned:raise CommandError(cid+': tuition provenance belongs to another workflow.')
                    wanted=s['expected_course'] if owned else {k:original[cid][k] for k in B.FIELDS}
                    current={k:getattr(c,k) for k in B.FIELDS}
                    if current!=wanted:raise CommandError(cid+': course scope changed from reviewed baseline/import.')
                    if owned:
                        reason=B.fee_error(t,src)
                        if reason:
                            oldev=src.raw_fees.get('evidence',{});checked=date.fromisoformat(oldev.get('checked_on',''))
                            if not(reason.startswith('Application/fee evidence has expired') and checked<=B.today_local() and B.evidence_error(s,oldev,today=checked) is None):raise CommandError(cid+': imported fee or receipt drift: '+reason)
                    else:
                        old=oldfees[cid]
                        if t.pk!=old['id'] or any(B.money(getattr(t,k))!=B.money(old[k]) for k in ['tuition_fee','scholarship']) or t.currency!=old['currency'] or t.scholarship_source_id!=old['scholarship_source_id'] or (None if t.tuition_deposit is None else B.money(t.tuition_deposit))!=(None if old['tuition_deposit'] is None else B.money(old['tuition_deposit'])):raise CommandError(cid+': legacy tuition, scholarship or deposit changed; refusing overwrite.')
                    defaults=B.source_defaults(s,evidence[cid]);before=clean(dict(course=current,tuition_fee=B.money(t.tuition_fee),scholarship=B.money(t.scholarship),tuition_deposit=None if t.tuition_deposit is None else B.money(t.tuition_deposit),currency=t.currency,scholarship_source_id=t.scholarship_source_id,source={k:getattr(src,k) for k in defaults} if src else None))
                    after=dict(course=s['expected_course'],tuition_fee=s['amount'],scholarship='0.00',tuition_deposit=None,currency='GBP',scholarship_source_id=None,source=defaults)
                    refresh=bool(owned and src.raw_fees['evidence'].get('checked_on')!=evidence[cid]['checked_on'])
                    item=dict(course_id=cid,changed=semantic(before)!=semantic(after) or refresh,evidence_refreshed=refresh,before=before,after=after)
                    report['items'].append(item);todo.append((c,t,src,s,defaults,item))
                if o['apply']:
                    for c,t,src,s,defaults,item in todo:
                        if item['changed']:
                            changes=[k for k,v in s['expected_course'].items() if getattr(c,k)!=v]
                            for k in changes:setattr(c,k,s['expected_course'][k])
                            if changes:c.save(update_fields=[*changes,'updated_at'])
                            t.tuition_fee=s['amount'];t.scholarship=0;t.tuition_deposit=None;t.currency='GBP';t.scholarship_source_id=None
                            t.save(update_fields=['tuition_fee','scholarship','tuition_deposit','currency','scholarship_source'])
                            src=TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)[0]
                            TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.pk,residency='INTL',before=item['before'],after=clean(item['after']))
                        t.refresh_from_db()
                        if B.fee_error(t,src):raise CommandError(c.pk+': post-import guard failed; transaction rolled back.')
                    if protected()!=untouched:raise CommandError('Protected university/course/fee/funding records changed; transaction rolled back.')
                    report['applied']=True;report['database_changes']=any(x['changed'] for x in report['items'])
                report['protected_record_hashes']=untouched
            report['changed_records']=sum(x['changed'] for x in report['items']);report['projected_verified_birkbeck_fees']=65;report['remaining_fee_reviews']=43;output()
        except Exception as exc:
            report.update(error=str(exc),database_changes=False,applied=False);output();raise CommandError(str(exc)+' Report: '+str(target)) from exc
        self.stdout.write('Birkbeck changed records: '+str(report['changed_records'])+'; exact source guards: 65/65.')
        self.stdout.write('2027/28 entry-year annual tuition; no inherited scholarship or numeric deposit quote. Other university and funding records preserved.')
        self.stdout.write('Report: '+str(target));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database writes.')
