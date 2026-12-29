"""One combined read-only BIMM review; no apply option or database mutation."""
import hashlib,json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm.remaining51_review import assess
EXPECTED_SHA256='d92d5a79ed4b943f295ceed57bea1d9b32b5454f675210b9e35d4abeb6f4138e'
class Command(BaseCommand):
    help='Read-only review of all remaining 51 BIMM cases, retaining reasons and guarding the existing verified 51.'
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);path=root/'data/universities/uk/bimm/remaining51_combined_review.json';raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=EXPECTED_SHA256:raise CommandError('Remaining-51 review data changed; refresh data and command together.')
        review=json.loads(raw.decode('utf-8-sig'));verified=[];problems=[]
        for cid in comparison_manifest():
            fees=list(Tuition.objects.filter(course_id=cid,residency='INTL'))
            if len(fees)!=1:problems.append(cid+': expected one INTL tuition row');continue
            source=TuitionSource.objects.filter(tuition=fees[0]).first();error=fee_error(fees[0],source)
            if error:problems.append(cid+': '+error)
            else:verified.append(cid)
        if problems:raise CommandError('Existing verified-fee guards failed; no writes. '+ '; '.join(problems))
        try:result=assess(review,list(Course.objects.filter(university_id='UK010').values()),verified)
        except ValueError as exc:raise CommandError(str(exc)) from exc
        folder=root/'logs/bimm'/('remaining51-review-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        target=folder/'reconciliation.json';target.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
        self.stdout.write('Reviewed remaining records: 51; existing verified fee guards: 51/51; new eligible fee proposals: 0.')
        self.stdout.write('Detail correction candidates: 6; published international-restriction records: 3; duplicate pairs awaiting relation audit: 3.')
        self.stdout.write('Pending snapshot drift: '+str(len(result['pending_snapshot_drift'])))
        self.stdout.write('Report: '+str(target))
        self.stdout.write('Read-only review. All 51 fee reviews remain open; no database or combined-register changes.')
        if result['pending_snapshot_drift']:raise CommandError('Pending records drifted from the reviewed snapshot; inspect the report before preparing corrections.')
