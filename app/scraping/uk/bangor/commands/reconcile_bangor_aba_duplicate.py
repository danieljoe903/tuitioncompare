"""Review or retire one duplicate, without changing tuition or policy records."""
import hashlib
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.db.models import Q
from django.utils.timezone import now
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, ScholarshipRule, DepositPolicy

CANON='C_UK008_16'
DUP='C_UK008_56'
URL='https://www.bangor.ac.uk/courses/postgraduate-taught/applied-behaviour-analysis-msc'
MARKER='bangor_aba_duplicate_v1'

def exact(value, targets):
    if isinstance(value, dict):
        return any(exact(k,targets) or exact(v,targets) for k,v in value.items())
    if isinstance(value, (list,tuple)):
        return any(exact(v,targets) for v in value)
    return isinstance(value,str) and value in targets

def check_relations(instance, allowed_models):
    for rel in instance._meta.related_objects:
        if rel.related_model._meta.label in allowed_models:
            continue
        accessor=rel.get_accessor_name()
        if not accessor:
            continue
        try:
            obj=getattr(instance,accessor)
            count=obj.count() if hasattr(obj,'count') else int(obj is not None)
        except rel.related_model.DoesNotExist:
            count=0
        except Exception as exc:
            raise CommandError('Cannot inspect relation '+rel.related_model._meta.label+'.') from exc
        if count:
            raise CommandError('Related records require review: '+rel.related_model._meta.label+' ('+str(count)+').')

def evidence(root, arg):
    if arg:
        path=Path(arg)
        if not path.is_absolute():path=root/path
    else:
        matches=sorted((root/'logs'/'bangor').glob('source-review-*/source-review.json'))
        if not matches:raise CommandError('Bangor source review not found.')
        path=matches[-1]
    try:
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if data.get('university_id')!='UK008' or data.get('database_changes') is not False:
            raise CommandError('Expected read-only Bangor evidence.')
        pages=[p for p in data.get('pages',[]) if p.get('source_url')==URL]
        if len(pages)!=1:raise CommandError('Expected one exact Bangor MSc source page.')
        page=pages[0];name=page.get('file','')
        if not name or Path(name).name!=name or page.get('http_status')!=200:
            raise CommandError('Invalid captured source file.')
        raw=(path.parent/name).read_bytes()
    except (OSError, ValueError) as exc:
        raise CommandError('Could not read Bangor source evidence.') from exc
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=page.get('sha256'):raise CommandError('Bangor source hash mismatch.')
    soup=BeautifulSoup(raw,'html.parser');heading=soup.find('h1')
    h=' '.join(heading.stripped_strings) if heading else ''
    t=' '.join(soup.stripped_strings)
    if not re.search(r'Applied Behaviour Analysis\s+MSc',h,re.I) or 'September 2026' not in h or not re.search(r'Applied Behaviour Analysis\s*\(ABA\)',t,re.I):
        raise CommandError('Captured page does not confirm the exact MSc and ABA abbreviation.')
    return {'url':URL,'sha256':digest,'file':name,'report':str(path.resolve())}

def serial(value):
    return json.loads(json.dumps(value,cls=DjangoJSONEncoder,sort_keys=True))

class Command(BaseCommand):
    help='Preview/apply an audited Bangor ABA duplicate retirement. No tuition or scholarship changes.'
    def add_arguments(self,parser):
        parser.add_argument('--apply',action='store_true')
        parser.add_argument('--accept-duplicate-retirement',action='store_true')
        parser.add_argument('--evidence')
    def handle(self,*args,**options):
        if options['apply'] and not options['accept_duplicate_retirement']:
            raise CommandError('Use --accept-duplicate-retirement to accept the reviewed retirement.')
        root=Path(settings.BASE_DIR);source=evidence(root,options.get('evidence'))
        report={'university_id':'UK008','canonical_id':CANON,'duplicate_id':DUP,'source':source,'database_changes':False}
        with transaction.atomic():
            records=list(Course.objects.select_for_update().filter(university_id='UK008',course_id__in=[CANON,DUP]))
            if len(records)!=2:raise CommandError('Expected exactly two Bangor ABA records.')
            courses={c.course_id:c for c in records};a=courses[CANON];b=courses[DUP]
            if a.title!='MSc Applied Behaviour Analysis' or b.title!='MSc Applied Behaviour Analysis (ABA)' or not a.is_active:
                raise CommandError('Course identity or canonical active status changed.')
            fields=('level','subject_id','duration','location','start_month','start_year','intake_months','ucas_cao_code','work_placement','course_url')
            if any(getattr(a,k)!=getattr(b,k) for k in fields):raise CommandError('Course fields differ; review before retiring.')
            if a.level!='PG' or a.start_month!='September' or a.start_year!=2026:
                raise CommandError('Award or intake differs from the reviewed snapshot.')
            for c in (a,b):check_relations(c,{'app.Tuition'})
            rows={}
            for c in (a,b):
                items=list(Tuition.objects.select_for_update().filter(course=c).order_by('residency','pk'))
                if len(items)!=2 or {t.residency for t in items}!={'EU','INTL'}:
                    raise CommandError(c.course_id+': tuition rows require review.')
                for t in items:
                    if TuitionSource.objects.filter(tuition=t).exists() or t.scholarship_source_id is not None:
                        raise CommandError(c.course_id+': linked source or scholarship requires review.')
                    check_relations(t,{'app.TuitionUpdateAudit','app.TuitionSource'})
                rows[c.course_id]={t.residency:t for t in items}
            for kind in ('EU','INTL'):
                left,right=rows[CANON][kind],rows[DUP][kind]
                if any(getattr(left,k)!=getattr(right,k) for k in ('currency','tuition_fee','scholarship','tuition_deposit')):
                    raise CommandError('Tuition records differ for '+kind+'.')
            targets={CANON,DUP}
            for rule in ScholarshipRule.objects.filter(Q(scholarship__university_id='UK008')|Q(scholarship__university__isnull=True)):
                if exact(rule.rules,targets):raise CommandError('Explicit scholarship scope references the pair; review first.')
            for policy in DepositPolicy.objects.filter(university_id='UK008'):
                if exact(policy.rules,targets):raise CommandError('Explicit deposit scope references the pair; review first.')
            ids=[t.pk for group in rows.values() for t in group.values()]
            audits=list(TuitionUpdateAudit.objects.filter(Q(course_identifier__in=targets)|Q(tuition_id__in=ids)).distinct())
            expected=[x for x in audits if x.course_identifier==DUP and isinstance(x.after,dict) and x.after.get('action')==MARKER and x.after.get('canonical_id')==CANON and x.after.get('is_active') is False]
            if b.is_active and audits:raise CommandError('Existing audit history requires review before retirement.')
            if not b.is_active and (len(audits)!=1 or len(expected)!=1):raise CommandError('Inactive duplicate does not have the expected retirement audit.')
            changed=bool(b.is_active)
            before={'course_id':DUP,'is_active':b.is_active,'title':b.title,'canonical_id':CANON}
            after={'action':MARKER,'course_id':DUP,'is_active':False,'title':b.title,'canonical_id':CANON,'reason':'Same MSc, abbreviation, subject, intake, location and stored tuition; source evidence reviewed.','source':source}
            if options['apply'] and changed:
                b.is_active=False;b.save(update_fields=['is_active','updated_at'])
                TuitionUpdateAudit.objects.create(tuition=rows[DUP]['INTL'],course_identifier=DUP,residency='INTL',before=serial(before),after=serial(after))
            report.update(changed=changed,before=before,after=after,database_changes=bool(options['apply'] and changed),tuition_rows_preserved=True)
        folder=root/'logs'/'bangor'/('aba-duplicate-reconciliation-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        output=folder/'reconciliation.json';output.write_text(json.dumps(report,cls=DjangoJSONEncoder,indent=2,ensure_ascii=False),encoding='utf-8')
        self.stdout.write(f'{DUP}: {"retire as duplicate of " + CANON if changed else "already retired; audited"}')
        self.stdout.write('Canonical course remains active; all tuition rows, scholarship and deposit values are preserved.')
        self.stdout.write('The canonical course fee, award, deposit and duration remain pending verification.')
        self.stdout.write('Report: '+str(output))
        self.stdout.write('Applied.' if options['apply'] else 'Preview only. No database records changed.')
