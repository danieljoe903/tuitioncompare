import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.bimm.core import digest,fee_error,FIELDS,manifest
PLAN_SHA256='2473e28356fb3d58c0fc1531795df081be294e182a17f9831697b4af2c0d54c1'
class Command(BaseCommand):
    help='Read-only combined review of BIMM remaining 67; 16 proposed fees are not applied.'
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);p=json.loads((root/'data/universities/uk/bimm/remaining67_combined_review.json').read_text(encoding='utf-8-sig'))
        if digest(p)!=PLAN_SHA256:raise CommandError('Remaining-67 review data changed; refresh review and command together.')
        rows=p['records'];original={x['course_id']:x for x in p['original_pending_snapshot']['courses']};known=manifest();courses=list(Course.objects.filter(university_id='UK010'))
        if len(rows)!=67 or len(known)!=35 or {c.pk for c in courses}!=set(original)|set(known):raise CommandError('BIMM inventory changed; export the current records before using this review.')
        verified=[];guard_issues=[];drift=[]
        for c in courses:
            if c.pk in known:
                ts=list(Tuition.objects.filter(course=c,residency='INTL'));src=TuitionSource.objects.filter(tuition=ts[0]).first() if len(ts)==1 else None
                error=fee_error(ts[0],src) if len(ts)==1 else 'Missing/ambiguous international tuition.'
                if error:guard_issues.append({'course_id':c.pk,'reason':error})
                else:verified.append(c.pk)
            elif any(getattr(c,k)!=original[c.pk][k] for k in FIELDS):drift.append(c.pk)
        report={**p,'current_guarded_verified_count':len(verified),'existing_fee_guard_issues':guard_issues,'remaining_course_snapshot_drift':drift,'database_changes':False,'combined_register_changed':False,'live_sources_rechecked_by_this_command':False}
        folder=root/'logs/bimm'/('remaining67-review-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json';target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        self.stdout.write('Reviewed remaining records: 67; proposed UK fees: 16; other cases retained: 51.')
        self.stdout.write('Existing verified-fee guards passed: '+str(len(verified))+'/35; remaining course snapshot drift: '+str(len(drift)))
        self.stdout.write('Report: '+str(target));self.stdout.write('Read-only review; no fee/policy import or combined-register changes.')
        if guard_issues or drift:raise CommandError('Current project differs from the reviewed baseline; inspect report before preparing an import.')
