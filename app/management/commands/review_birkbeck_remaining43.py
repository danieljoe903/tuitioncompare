"""Read-only reconciliation of 43 unresolved Birkbeck records; no apply mode."""
import copy,hashlib,json
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.birkbeck import core as B

REVIEW_SHA='2ae2fbdccc69d50780bb2ddf40a11b04711d755a3ae3d5662fcc6287ae00f2e4'
REL='data/universities/uk/birkbeck/remaining43-review'
def load_review(root=None):
    folder=Path(root or settings.BASE_DIR)/REL;blob=(folder/'review.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=REVIEW_SHA:raise ValueError('Reviewed manifest changed; review evidence and code together.')
    r=json.loads(blob);ids={x['course_id'] for x in r['records']}
    if len(r['records'])!=43 or len(ids)!=43 or ids!={x['course_id'] for x in r['baseline']}:raise ValueError('Expected exactly 43 reviewed baseline identities.')
    if dict(Counter(x['assessment'] for x in r['records']))!=r['assessment_counts']:raise ValueError('Review counts disagree.')
    for key,s in r['sources'].items():
        for field,sha in [('html_file','sha256'),('text_file','text_sha256')]:
            p=folder/s[field]
            if folder.resolve() not in p.resolve().parents or hashlib.sha256(p.read_bytes()).hexdigest()!=s[sha]:raise ValueError('Source checksum changed: '+key)
    for x in r['documentary_fee_candidates']:
        s=r['sources'][x['source_key']]
        from app.scraping.uk.birkbeck.source_parser import parse,section
        import re
        html=(folder/s['html_file']).read_text(encoding='utf-8');fees=section(html,'fees');heads=list(re.finditer(r'<h3\b[^>]*>.*?</h3>',fees,re.I|re.S))
        blocks=[(parse(m.group()).text(),parse(fees[m.start():heads[i+1].start() if i+1<len(heads) else len(fees)]).text()) for i,m in enumerate(heads)]
        matches=[t for h,t in blocks if h==x['fee_heading']]
        if matches!=[x['fee_evidence']]:raise ValueError('Exact fee block changed: '+x['course_id'])
        label=('Full-time' if x['study_mode']=='full_time' else 'Part-time')+' international students: £'+format(int(float(x['amount'])),',')+' per year'
        if label not in matches[0] or x['application_route'] not in parse(html).links:raise ValueError('Fee category/application link mismatch: '+x['course_id'])
    spec=(folder/r['sources']['spec-1']['text_file']).read_text()
    if 'previously titled MSc Development' not in spec or 'Studies and MSc International Development' not in spec:raise ValueError('Documented International Development continuity missing.')
    return r

def reconcile():
    r=load_review();specs=B.manifest();pending={x['course_id'] for x in r['records']};allids=set(Course.objects.filter(university_id='UK011').values_list('pk',flat=True))
    if len(specs)!=65 or pending & set(specs) or allids!=pending|set(specs):raise ValueError('UK011 database inventory differs from the reviewed 108 records.')
    original={x['course_id']:x for x in r['baseline']}
    for cid,b in original.items():
        c=Course.objects.get(pk=cid)
        if any(getattr(c,k)!=b[k] for k in B.FIELDS):raise ValueError(cid+': pending course scope changed.')
    oldfees={x['course_id']:x for x in B.plan()['snapshot']['tuitions'] if x['residency']=='INTL'}
    for cid in pending:
        t=Tuition.objects.filter(course_id=cid,residency='INTL').first();old=oldfees.get(cid)
        if old is None:
            if t is not None:raise ValueError(cid+': previously missing tuition row now exists; re-review scope.')
            continue
        if t is None:raise ValueError(cid+': expected baseline tuition row is missing.')
        if any(B.money(getattr(t,k))!=B.money(old[k]) for k in ['tuition_fee','scholarship']) or t.currency!=old['currency'] or t.scholarship_source_id!=old['scholarship_source_id'] or (None if t.tuition_deposit is None else B.money(t.tuition_deposit))!=(None if old['tuition_deposit'] is None else B.money(old['tuition_deposit'])):raise ValueError(cid+': pending legacy monetary values changed; this review cannot authorize them.')
    errors=[]
    for cid in specs:
        t=Tuition.objects.get(course_id=cid,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first();reason=B.fee_error(t,src)
        if reason:errors.append({'course_id':cid,'reason':reason})
    # Evidence age remains visible; captured review never asserts a later live-source check.
    today=B.today_local();assessed=date.fromisoformat(r['assessment_date']);expired=not assessed<=today<=assessed+timedelta(days=14)
    report={k:copy.deepcopy(v) for k,v in r.items() if k not in ['baseline','sources']}
    report.update(run_date=today.isoformat(),database_scope_matches_export=True,verified_fee_guards_passed=65-len(errors),fee_guard_errors=errors,evidence_recheck_required=expired,sources_rechecked_live=False,source_capture_count=len(r['sources']),actionable_import_proposals=0)
    report['january_deadline_status']={k:('application_deadline_passed' if today>date.fromisoformat(v['applications_close']) else 'before_published_application_deadline') for k,v in r['january_deadline_policy'].items() if isinstance(v,dict)}
    if errors or expired:report['status']='review_needs_evidence_recheck'
    return report

class Command(BaseCommand):
    help='Review the 43 unresolved Birkbeck routes against captured official evidence and current database scope. No database writes or apply mode.'
    def handle(self,*args,**options):
        try:r=reconcile()
        except (OSError,KeyError,ValueError,Course.DoesNotExist,Tuition.DoesNotExist,Tuition.MultipleObjectsReturned) as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/birkbeck'/('remaining43-review-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json';target.write_text(json.dumps(r,indent=2,ensure_ascii=False),encoding='utf-8')
        summary={k:r[k] for k in ['assessed','assessment_date','run_date','assessment_counts','verified_fee_guards_passed','documentary_fee_candidates','actionable_import_proposals','evidence_recheck_required','database_changes','combined_register_changed','status']};summary['documentary_fee_candidates']=len(summary['documentary_fee_candidates']);self.stdout.write(json.dumps(summary,indent=2));self.stdout.write('Report: '+str(target));self.stdout.write('65 imported / 43 pending unchanged. Five documentary fee candidates require separate guarded corrections/import. January applications are category-dependent. No database, API, frontend, scheduler or register changes.')
