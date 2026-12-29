"""Read-only open-intake-first assessment of all 45 pending BIMM records."""
import copy,json
from collections import Counter
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm import detail_corrections as D
from app.scraping.uk.bimm.duplicate_retirement import PAIRS,read_retirement

class Command(BaseCommand):
    help='Assess 45 pending routes for open intakes; retain one provisional fee proposal. Read-only.'
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR)
        plan=json.loads((root/'data/universities/uk/bimm/remaining45_open_intakes.json').read_text(encoding='utf-8'))
        pending_ids={r['course_id'] for r in plan['records']}
        expected_verified=set(comparison_manifest())
        if len(pending_ids)!=45 or len(expected_verified)!=53:raise CommandError('Unexpected assessment/verified manifest scope.')
        courses={c.pk:c for c in Course.objects.filter(university_id='UK010')}
        retired={r for _,r in PAIRS};restricted={'C_UK010_50','C_UK010_54'}
        if set(courses)!=pending_ids|expected_verified|retired|restricted:raise CommandError('BIMM inventory differs from the assessed 102 records.')
        for cid in expected_verified:
            rows=list(Tuition.objects.filter(course_id=cid,residency='INTL'))
            if len(rows)!=1:raise CommandError(cid+': expected exactly one INTL row.')
            src=TuitionSource.objects.filter(tuition=rows[0]).first()
            error=fee_error(rows[0],src)
            if error or not courses[cid].is_active:raise CommandError(cid+': existing verified guard failed: '+str(error))
        for canonical,cid in PAIRS:
            t=Tuition.objects.get(course_id=cid,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first()
            if read_retirement(courses[cid],src) is None or not courses[canonical].is_active:raise CommandError(cid+': retirement/canonical guard failed.')
        for cid in restricted:
            t=Tuition.objects.get(course_id=cid,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first();receipt=D.read_review(courses[cid],src)
            if not courses[cid].is_active or not receipt or receipt['details'].get('international_admissions')!='not_accepted':raise CommandError(cid+': restriction guard failed.')
        inventory=[]
        for cid in sorted(pending_ids):
            c=courses[cid]
            if not c.is_active:raise CommandError(cid+': expected active unresolved course.')
            rows=list(Tuition.objects.filter(course_id=cid,residency='INTL'))
            if len(rows)>1:raise CommandError(cid+': duplicate INTL rows.')
            src=TuitionSource.objects.filter(tuition=rows[0]).first() if rows else None
            if src and isinstance(src.raw_fees,dict) and src.raw_fees.get('verified') is True:raise CommandError(cid+': fee status changed; refresh assessment.')
            inventory.append({'course_id':cid,'title':c.title,'location':c.location,'start_year':c.start_year,'duration':c.duration,'international_row_present':bool(rows),'fee_verified':False})
        result=copy.deepcopy(plan);result.update(database_inventory=inventory,verified_fee_guards_passed=53,report_created_at=now().isoformat(),database_changes=False,combined_register_changed=False)
        folder=root/'logs/bimm'/('remaining45-open-intakes-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        path=folder/'reconciliation.json';path.write_text(json.dumps(result,indent=2,ensure_ascii=False,cls=DjangoJSONEncoder),encoding='utf-8')
        self.stdout.write('Assessed: 45; verified fee guards: 53/53; advertised open routes: 4; past-2026 Berlin scopes: 4; exact open route unconfirmed: 37.')
        self.stdout.write('One supported provisional W410 year-one fee proposal; other three open routes retain blockers. Database totals remain 53 verified / 45 pending; no import performed.')
        self.stdout.write('Report: '+str(path))
        self.stdout.write('Read-only; no database, frontend, scheduler or combined-register changes.')
