"""Read-only validation of all 41 dated intake findings and existing 55 fees."""
import json
from pathlib import Path
from collections import Counter
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.bimm.core import comparison_manifest,fee_error,plan as bulk_plan
from app.scraping.uk.bimm.remaining41 import plan
from app.scraping.uk.bimm.detail_corrections import read_review
from app.scraping.uk.bimm.intake_availability import status_for,today_local

class Command(BaseCommand):
    help='Read-only intake-first assessment of the other 41 pending BIMM records. No --apply option.'
    def handle(self,*args,**options):
        try:p=plan()
        except (OSError,ValueError) as exc:raise CommandError(str(exc)) from exc
        specs=comparison_manifest();courses=list(Course.objects.filter(university_id='UK010'))
        if len(specs)!=55:raise CommandError('Expected 55 reviewed fee scopes after W410 and Documentary; refresh assessment.')
        if {c.pk for c in courses}!={c['course_id'] for c in bulk_plan()['snapshot']['courses']}:raise CommandError('BIMM inventory changed; refresh assessment.')
        if len(courses)!=102 or sum(not c.is_active for c in courses)!=2:raise CommandError('BIMM active/inactive inventory differs from reviewed baseline.')
        active_verified=set();restricted=set();pending=set();inactive=set();decisions=[]
        for c in courses:
            rows=list(Tuition.objects.filter(course=c,residency='INTL'))
            src=TuitionSource.objects.filter(tuition=rows[0]).first() if len(rows)==1 else None
            reason=fee_error(rows[0],src) if len(rows)==1 else 'Missing or ambiguous INTL tuition.'
            if not c.is_active:inactive.add(c.pk);continue
            if reason is None:
                active_verified.add(c.pk);decision=status_for(c.pk,specs[c.pk])
                if decision is None:raise CommandError(c.pk+': missing intake availability assessment.')
                decisions.append(decision)
            else:
                meta=read_review(c,src)
                if meta and meta['details'].get('international_admissions')=='not_accepted':restricted.add(c.pk)
                else:pending.add(c.pk)
        if active_verified!=set(specs):raise CommandError('A verified course/fee/source guard failed; original 55 must remain intact.')
        if len(restricted)!=2 or len(pending)!=43:raise CommandError('Pending/restricted totals changed; refresh assessment.')
        assessed={r['course_id'] for r in p['records']};excluded=set(p['separately_flagged_unresolved_ids'])
        if len(assessed)!=41 or assessed!=pending-excluded:raise CommandError('Exact remaining-41 set changed; refresh assessment.')
        by_id={c.pk:c for c in courses};results=[]
        for r in p['records']:
            c=by_id[r['course_id']]
            if any(getattr(c,k)!=v for k,v in r['current_expected_course'].items()):raise CommandError(c.pk+': course scope differs from assessed route; refusing stale report.')
            fees=Tuition.objects.filter(course=c,residency='INTL')
            results.append({**r,'intl_tuition_rows':fees.count(),'current_fee_verified':False})
        today=today_local()
        report={**p,'records':results,'created_at':now().isoformat(),'report_date':today.isoformat(),'time_sensitive_recheck_due':today.isoformat()>=p['first_time_sensitive_recheck_on'],'assessment_needs_refresh':today.isoformat()>p['assessment_refresh_after'],'verified_fee_guards_passed':len(active_verified),'effective_verified_intake_counts':dict(Counter(d['status'] for d in decisions)),'eligible_for_current_comparison':sum(d['eligible_for_current_comparison'] for d in decisions),'database_changes':False,'combined_register_changed':False,'live_source_fetches_by_this_command':0}
        folder=Path(settings.BASE_DIR)/'logs/bimm'/('remaining41-open-intakes-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json';target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        self.stdout.write('Assessed: 41; verified fee guards: 55/55; newly supported exact open routes: 0; fee import proposals: 0.')
        self.stdout.write(json.dumps(p['counts'],indent=2))
        self.stdout.write('Dated evidence: 31 October 2026. CAO 2027 route opens 5 November; separate international application scope remains unconfirmed.')
        if report['time_sensitive_recheck_due']:self.stdout.write('The first time-sensitive recheck is due. This command does not fetch sources or automatically open routes.')
        self.stdout.write('BIMM remains 55 verified / 43 pending. Read-only; no database, API, frontend, scheduler or combined-register changes.')
        self.stdout.write('Report: '+str(target))
