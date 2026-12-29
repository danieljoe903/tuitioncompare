"""Correct the exact X100 route; record fee/restriction evidence without unsafe API publication."""
import json,hashlib
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,ScholarshipRule,DepositPolicy
from django.core.serializers.json import DjangoJSONEncoder
URL='https://find-teacher-training-courses.service.gov.uk/course/B20/X100'
def clean(x):return json.loads(json.dumps(x,cls=DjangoJSONEncoder))
class Command(BaseCommand):
    help='Correct Bath Spa PGCE Primary 5–11 / X100 and retain explicit no-visa-sponsorship evidence. No fee/policy writes.'
    def add_arguments(self,p):p.add_argument('--apply',action='store_true');p.add_argument('--accept-intake-change',action='store_true')
    def handle(self,*args,**o):
        if o['apply'] and not o['accept_intake_change']:raise CommandError('Apply requires --accept-intake-change after preview.')
        r=requests.get(URL,timeout=(30,60));r.raise_for_status()
        if r.url.rstrip('/')!=URL or len(r.content)>6000000:raise CommandError('Unexpected route source redirect/size; no changes.')
        soup=BeautifulSoup(r.content,'html.parser');text=' '.join(soup.stripped_strings)
        required=['Bath Spa University Primary (X100)','5 to 11','1 year - full time','September 2027','QTS with PGCE','Visas cannot be sponsored','right to study in the UK','£18,170','2027 to 2028','Sion Hill']
        if not all(x in text for x in required):raise CommandError('Exact route, fee, intake or visa terms changed; no database changes.')
        root=Path(settings.BASE_DIR);folder=root/'logs/bath_spa'/('x100-route-correction-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);(folder/'official-x100.html').write_bytes(r.content)
        plan=json.loads((root/'data/universities/uk/bath_spa/corrected_import_plan.json').read_text(encoding='utf-8'));old=next(c for c in plan['snapshot']['courses'] if c['course_id']=='C_UK009_60');fields=['title','level','duration','location','course_url','start_month','start_year','intake_months','ucas_cao_code','is_active','work_placement'];expected={k:old[k] for k in fields};desired={**expected,'title':'PGCE Primary (5-11)','duration':'1 Year','location':'Sion Hill, Bath','course_url':'https://www.bathspa.ac.uk/courses/pgce-primary/','start_month':'September','start_year':2027,'intake_months':'September','ucas_cao_code':'X100'}
        with transaction.atomic():
            c=Course.objects.select_for_update().get(pk='C_UK009_60',university_id='UK009');before={k:getattr(c,k) for k in fields}
            if before not in [expected,desired]:raise CommandError('Course differs from reviewed original/corrected route; no overwrite.')
            if TuitionSource.objects.filter(tuition__course=c,tuition__residency='INTL').exists():raise CommandError('Fee provenance exists; review integration before altering this route.')
            def protected():return clean({'courses':list(Course.objects.filter(university_id='UK009').exclude(pk=c.pk).order_by('pk').values()),'fees':list(Tuition.objects.filter(course__university_id='UK009').order_by('pk').values()),'sources':list(TuitionSource.objects.filter(tuition__course__university_id='UK009').order_by('pk').values()),'rules':list(ScholarshipRule.objects.filter(scholarship__university_id='UK009').order_by('pk').values()),'deposits':list(DepositPolicy.objects.filter(university_id='UK009').order_by('pk').values())})
            baseline=protected();changed=before!=desired
            if o['apply'] and changed:
                for k,v in desired.items():setattr(c,k,v)
                c.save(update_fields=[*desired,'updated_at'])
                if protected()!=baseline:raise CommandError('Protected records changed; transaction rolled back.')
        report={'course_id':c.pk,'source_url':URL,'sha256':hashlib.sha256(r.content).hexdigest(),'before':before,'after':desired,'course_changed':changed,'database_changes':bool(o['apply'] and changed),'fee_evidence':{'amount':'18170.00','currency':'GBP','academic_year':'2027/28','student_category':'Non-UK citizens','fee_basis':'annual_tuition','duration_months':12,'study_mode':'full_time','intake_month':'September','intake_year':2027,'intake_day':None},'restriction':{'visa_sponsorship_available':False,'existing_right_to_study_required':True,'non_uk_applicants_not_universally_excluded':True},'funding':'No scholarship deduction or numeric/CAS deposit inferred. Exact applicable funding and immigration restrictions must be integrated before fee publication.','fee_records_changed':False,'fee_api_publication':'pending_restriction_aware_integration'}
        path=folder/'reconciliation.json';path.write_text(json.dumps(report,indent=2),encoding='utf-8');follow=root/'logs/bath_spa/audit-followups'/('x100_route_'+('applied' if o['apply'] else 'preview')+'.json');follow.parent.mkdir(parents=True,exist_ok=True);follow.write_text(path.read_text(),encoding='utf-8')
        self.stdout.write('X100: PGCE Primary 5–11, September 2027, 1 year full time; course changes: '+str(int(changed)))
        self.stdout.write('Official Non-UK fee evidence: GBP 18,170 / 2027/28. Visa sponsorship unavailable; existing right to study required. No fee/policy writes.')
        self.stdout.write('Report: '+str(path));self.stdout.write('Applied.' if o['apply'] else 'Preview only.')
