"""Atomic, repeat-safe retirement of the two explicitly approved BIMM duplicates."""
import copy,json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm import detail_corrections as D
from app.scraping.uk.bimm.duplicate_retirement import PAIRS,KEY,read_retirement,marker

def clean(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
class Command(BaseCommand):
    help='Preview/apply only C_UK010_53→46 and C_UK010_52→50 retirement; preserve all fees, sources and references.'
    def add_arguments(self,p):p.add_argument('--apply',action='store_true')
    def handle(self,*args,**o):
        p=D.plan();specs={s['course_id']:s for s in p['items']};retired_ids={b for a,b in PAIRS}
        folder=Path(settings.BASE_DIR)/'logs/bimm'/('duplicate-retirement-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json'
        report={'university_id':'UK010','items':[],'database_changes':False,'applied':False,'records_deleted':0,'references_repointed':0,'numeric_fee_changes':False,'combined_register_changed':False}
        def output():target.write_text(json.dumps(clean(report),indent=2,ensure_ascii=False),encoding='utf-8')
        def verified():
            if set(comparison_manifest())!=set(p['protected_verified_ids']):raise CommandError('Expected installed manifest of 51 verified fee routes.')
            for cid in p['protected_verified_ids']:
                fees=list(Tuition.objects.filter(course_id=cid,residency='INTL'));src=TuitionSource.objects.filter(tuition=fees[0]).first() if len(fees)==1 else None
                if len(fees)!=1 or fee_error(fees[0],src):raise CommandError(cid+': verified fee guard failed.')
        try:
            with transaction.atomic():
                courses={c.pk:c for c in Course.objects.select_for_update().filter(university_id='UK010')}
                if set(courses)!=set(p['protected_verified_ids'])|{c['course_id'] for c in p['pending_snapshot']}:raise CommandError('BIMM inventory changed; no retirement.')
                list(Tuition.objects.select_for_update().filter(course__university_id='UK010'));list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK010'));verified()
                def protected():return clean({'courses':list(Course.objects.filter(university_id='UK010').exclude(pk__in=retired_ids).order_by('pk').values()),'tuition':list(Tuition.objects.filter(course__university_id='UK010').order_by('pk').values()),'sources':list(TuitionSource.objects.filter(tuition__course__university_id='UK010').exclude(tuition__course_id__in=retired_ids,tuition__residency='INTL').order_by('pk').values()),'scholarships':list(Scholarship.objects.filter(university_id='UK010').order_by('pk').values()),'rules':list(ScholarshipRule.objects.filter(scholarship__university_id='UK010').order_by('pk').values()),'deposits':list(DepositPolicy.objects.filter(university_id='UK010').order_by('pk').values())})
                untouched=protected();todo=[]
                for canonical_id,duplicate_id in PAIRS:
                    canonical=courses[canonical_id];duplicate=courses[duplicate_id]
                    if not canonical.is_active:raise CommandError(canonical_id+': canonical course is not active.')
                    fee_rows={};sources={}
                    for c in [canonical,duplicate]:
                        rows=list(Tuition.objects.filter(course=c,residency='INTL'))
                        if len(rows)!=1:raise CommandError(c.pk+': expected one retained INTL tuition row.')
                        t=rows[0];source=TuitionSource.objects.filter(tuition=t).first()
                        if D.read_review(c,source) is None:raise CommandError(c.pk+': corrected course/source metadata drift or corrections not applied.')
                        fee_rows[c.pk]=t;sources[c.pk]=source
                    cm=D.read_review(canonical,sources[canonical_id]);dm=D.read_review(duplicate,sources[duplicate_id])
                    fields=['title','level','location','start_year','start_month','duration','intake_months','work_placement']
                    if any(getattr(canonical,k)!=getattr(duplicate,k) for k in fields) or any(cm['details'].get(k)!=dm['details'].get(k) for k in ['school','campus','delivery_country','study_mode','intake_year','duration_months','international_admissions']):raise CommandError(duplicate_id+': duplicate scope differs from its canonical record.')
                    relation=D.relation_audit(duplicate);canonical_relation=D.relation_audit(canonical)
                    if relation['unresolved_relationships'] or relation['external_reference_count']:raise CommandError(duplicate_id+': new or unresolved non-tuition relationships; retirement blocked.')
                    src=sources[duplicate_id];old=src.raw_fees.get(KEY);already=read_retirement(duplicate,src)
                    if old is not None and already is None:raise CommandError(duplicate_id+': retirement receipt drift.')
                    if not duplicate.is_active and already is None:raise CommandError(duplicate_id+': already inactive without this retirement receipt.')
                    changed=duplicate.is_active;before=clean({'course':{k:getattr(duplicate,k) for k in D.FIELDS},'raw_fees':src.raw_fees})
                    raw=copy.deepcopy(src.raw_fees)
                    if changed:raw[KEY]=marker(specs[duplicate_id],canonical_id,now().isoformat())
                    after=copy.deepcopy(before);after['course']['is_active']=False;after['raw_fees']=raw
                    item={'canonical_course_id':canonical_id,'retired_course_id':duplicate_id,'changed':changed,'before':before,'after':after,'duplicate_relation_audit':relation,'canonical_relation_audit':canonical_relation};report['items'].append(item);todo.append((duplicate,fee_rows[duplicate_id],src,raw,changed,item))
                if o.get('apply'):
                    for c,t,src,raw,changed,item in todo:
                        if changed:
                            c.is_active=False;c.save(update_fields=['is_active','updated_at']);src.raw_fees=raw;src.save(update_fields=['raw_fees','checked_at'])
                            TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.pk,residency='INTL',before=item['before'],after=item['after'])
                        if read_retirement(c,src) is None or D.read_review(c,src) is None:raise CommandError(c.pk+': retirement validation failed; rollback.')
                    verified()
                    if protected()!=untouched:raise CommandError('Protected courses, fees or policy records changed; rollback.')
                    report['applied']=True;report['database_changes']=any(x['changed'] for x in report['items'])
                report['changed_records']=sum(x['changed'] for x in report['items']);report['verified_fee_guards_passed']=51
            output()
        except Exception as exc:
            report.update(error=type(exc).__name__+': '+str(exc),applied=False,database_changes=False);output();raise CommandError(str(exc)+' Report: '+str(target)) from exc
        self.stdout.write('Retirement proposals: 2; changed records: '+str(report['changed_records'])+'. Verified fee guards: 51/51.')
        self.stdout.write('Keep C_UK010_46 and C_UK010_50 active; retire C_UK010_53 and C_UK010_52. No deletion, fee changes or reference transfers.')
        self.stdout.write('Report: '+str(target));self.stdout.write('Applied.' if report['applied'] else 'Preview only; no database writes.')
