"""Exact published award/detail corrections; no fee or policy verification."""
import json,hashlib
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,Scholarship,ScholarshipRule,DepositPolicy

def clean(x):return json.loads(json.dumps(x,cls=DjangoJSONEncoder))
class Command(BaseCommand):
    help='Correct three Bath Spa award records; all three fee reviews remain open.'
    def add_arguments(self,p):p.add_argument('--apply',action='store_true');p.add_argument('--accept-qualification-change',action='store_true')
    def handle(self,*a,**o):
        if o['apply'] and not o['accept_qualification_change']:raise CommandError('Review MA → PGDip correction; apply requires --accept-qualification-change.')
        root=Path(settings.BASE_DIR);plan=json.loads((root/'data/universities/uk/bath_spa/course_record_corrections.json').read_text(encoding='utf-8'));folder=root/'logs/bath_spa'/('course-record-corrections-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);evidence={}
        for i,s in enumerate(plan['items']):
            try:
                r=requests.get(s['source_url'],timeout=(15,35));r.raise_for_status()
                if r.url.rstrip('/')!=s['source_url'].rstrip('/'):raise ValueError('Course URL redirected; exact route requires review.')
                if len(r.content)>6000000:raise ValueError('Source too large.')
                soup=BeautifulSoup(r.content,'html.parser');facts={}
                for dt in soup.select('dl dt'):
                    dd=dt.find_next_sibling('dd')
                    if dd:facts[dt.get_text(' ',strip=True)]=dd.get_text(' ',strip=True)
                if any(facts.get(k)!=s[v] for k,v in [('Award','published_award'),('Course length','published_duration'),('Campus or location','published_location')]):raise ValueError('Published award, duration or location changed.')
                file='source-%02d.html'%i;(folder/file).write_bytes(r.content);evidence[s['course_id']]={'url':r.url,'file':file,'sha256':hashlib.sha256(r.content).hexdigest(),'facts':facts}
            except Exception as exc:
                path=folder/'source-error.json';path.write_text(json.dumps({'course_id':s['course_id'],'error':str(exc),'database_changes':False},indent=2));raise CommandError('Source checks failed; no database writes. Report: '+str(path)) from exc
        report={'status':'in_progress','database_changes':False,'evidence':evidence,'items':[],'fee_verification_changed':False,'scholarship_or_deposit_changed':False,'fee_reviews_remain_open':True}
        ids={s['course_id'] for s in plan['items']}
        with transaction.atomic():
            courses={c.pk:c for c in Course.objects.select_for_update().filter(university_id='UK009')}
            if len(courses)!=108 or not ids.issubset(courses):raise CommandError('Course inventory changed.')
            def protected():return clean({'other_courses':list(Course.objects.filter(university_id='UK009').exclude(pk__in=ids).order_by('pk').values()),'tuition':list(Tuition.objects.filter(course__university_id='UK009').order_by('pk').values()),'sources':list(TuitionSource.objects.filter(tuition__course__university_id='UK009').order_by('pk').values()),'awards':list(Scholarship.objects.filter(university_id='UK009').order_by('pk').values()),'rules':list(ScholarshipRule.objects.filter(scholarship__university_id='UK009').order_by('pk').values()),'policies':list(DepositPolicy.objects.filter(university_id='UK009').order_by('pk').values())})
            before=protected();todo=[]
            for s in plan['items']:
                c=courses[s['course_id']];current={k:getattr(c,k) for k in s['expected']};desired={**s['expected'],**s['changes']}
                if current not in [s['expected'],desired]:raise CommandError(c.pk+': record differs from reviewed original/corrected values; no overwrite.')
                if TuitionSource.objects.filter(tuition__course=c,tuition__residency='INTL').exists():raise CommandError(c.pk+': fee provenance now exists; review before changing course identity.')
                item={'course_id':c.pk,'before':current,'after':desired,'changed':current!=desired,'fee_status':'review_required','published_duration':s['published_duration'],'study_mode_note':s['study_mode_note']};report['items'].append(item);todo.append((c,s,item))
            if o['apply']:
                for c,s,item in todo:
                    if item['changed']:
                        for k,v in s['changes'].items():setattr(c,k,v)
                        c.save(update_fields=[*s['changes'],'updated_at'])
                if protected()!=before:raise CommandError('Protected fee, policy or other course changed; transaction rolled back.')
                report['database_changes']=any(x['changed'] for x in report['items'])
        report['changed_courses']=sum(x['changed'] for x in report['items']);path=folder/'reconciliation.json';path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');follow=root/'logs/bath_spa/audit-followups'/('course_record_corrections_'+('applied' if o['apply'] else 'preview')+'.json');follow.parent.mkdir(parents=True,exist_ok=True);follow.write_text(path.read_text(encoding='utf-8'),encoding='utf-8')
        for x in report['items']:self.stdout.write(x['course_id']+': '+x['before']['title']+' → '+x['after']['title']+'; duration '+x['after']['duration'])
        self.stdout.write('Course changes: '+str(report['changed_courses'])+'. No tuition, scholarship, deposit or intake-year changes. All three fee reviews remain open.')
        self.stdout.write('Report: '+str(path));self.stdout.write('Applied.' if o['apply'] else 'Preview only; no database writes.')
