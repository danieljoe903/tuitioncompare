"""Atomic ten-option import; explicit intake/placement acceptance, default preview."""
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection,transaction
from django.utils import timezone
from app.models import University,Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables,save
from app.management.commands.import_bcu_january4 import protected
from app.scraping.uk.brunel import guarded10_preparation as G, owned10 as O, import10_connector as Connector

def previous_guard(root,today):
    from app.scraping.uk.brunel.commands.import_brunel_september41 import previous_guard as previous
    return previous(root,today)

def write_items(items):
    for item in items:
        cid=item['course_id'];after=item['after'];t=after['tuition']
        G.require(Course.objects.filter(pk=cid,university_id='UK015').update(**{k:after['course'][k] for k in O.COURSE_FIELDS},updated_at=timezone.now())==1,'Course vanished: '+cid)
        G.require(Tuition.objects.filter(pk=t['id'],course_id=cid,residency='INTL').update(tuition_fee=t['tuition_fee'],currency='GBP',scholarship=0,tuition_deposit=None,scholarship_source_id=None)==1,'Tuition vanished: '+cid)
        TuitionSource.objects.create(tuition_id=t['id'],**after['source'])
        TuitionUpdateAudit.objects.create(tuition_id=t['id'],course_identifier=cid,residency='INTL',before=item['before'],after=after)

def execute(root,folder,*,apply=False,accept_intake_change=False,accept_placement_change=False,use_reviewed=False,fetch=None):
    root=Path(root);folder=Path(folder);today=O.today_local();plan=G.load_plan(root);base=O.Prior.baseline(root)
    G.require(Connector.connected(root),'Install and verify the Brunel ten-option source hooks first.')
    initial,state=O.read_state(root,today);prior=previous_guard(root,today)
    report=dict(university_id='UK015',owner=O.OWNER,plan_sha256=G.PLAN_SHA,state=state,changed_records=0,proposed_records=0,retained_fee_scopes=len(initial['sources']),pending_fee_reviews=106-len(initial['sources']),confirmed_applicant_awards_created=0,numeric_deposit_quotes_created=0,database_changes=False,combined_register_changed=False,funding_holds=plan['funding_holds'],other55_preserved=plan['other55_preserved'],**prior)
    if state=='already_imported':return report
    G.require(not apply or accept_intake_change,'Apply requires --accept-intake-change.')
    G.require(not apply or accept_placement_change,'Apply requires --accept-placement-change for the nine explicit flag corrections.')
    G.require(today<O.INTAKE,'September2027 intake has arrived; reassess before import.')
    checks=G.revalidate(plan,root,today,use_reviewed,fetch);prep=G.report(plan,checks,today)
    report.update(source_checks=checks,source_status_counts=prep['source_status_counts']);save(folder/'reconciliation.json',report)
    G.require(not any(v['status']=='blocked' for v in checks.values()),'Required source changed/unavailable/expired; inspect source checks. No writes.')
    evidence=O.stamp(plan,checks);G.require(O.evidence_valid(plan,evidence,today,fresh=True),'Current exact evidence required.')
    G.require(O.read_state(root,today)==(initial,'ready'),'Database drift during source checks; no overwrite.')
    items=[dict(course_id=r['course_id'],before=O.before_state(r,base),after=O.after_state(plan,r,base,evidence)) for r in plan['records']]
    report.update(state='preview',proposed_records=10,items=items);save(folder/'reconciliation.json',report)
    if not apply:return report
    require_atomic_tables()
    with transaction.atomic(durable=True):
        University.objects.select_for_update().get(pk='UK015')
        list(Course.objects.select_for_update().filter(university_id='UK015').order_by('pk'))
        list(Tuition.objects.select_for_update().filter(course__university_id='UK015').order_by('pk'))
        list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK015').order_by('pk'))
        list(TuitionUpdateAudit.objects.select_for_update().filter(tuition__course__university_id='UK015').order_by('pk'))
        G.require(O.read_state(root,O.today_local())==(initial,'ready'),'Database changed before apply; no overwrite.')
        G.require(Connector.connected(root) and G.load_plan(root)==plan,'Hook/plan changed before apply.')
        G.require(O.evidence_valid(plan,evidence,O.today_local(),fresh=True),'Evidence expired before apply.')
        previous_guard(root,O.today_local())
        with connection.execute_wrapper(readonly):before_protected=protected(G.IDS)
        save(folder/'recovery-before.json',dict(owner=O.OWNER,initial_snapshot=initial,items=items,protected_hashes=before_protected,plan_sha256=G.PLAN_SHA,state='prepared_before_atomic_write'))
        write_items(items)
        G.require(O.read_state(root,O.today_local())[1]=='already_imported','Post-write51 receipt reconciliation failed.')
        previous_guard(root,O.today_local())
        with connection.execute_wrapper(readonly):G.require(protected(G.IDS)==before_protected,'Protected rows changed; entire transaction rolled back.')
    report.update(state='applied',database_changes=True,changed_records=10,retained_fee_scopes=51,pending_fee_reviews=55)
    return report

class Command(BaseCommand):
    help='Preview or atomically import ten exact Brunel September2027 annual entry-year fees; preserve41 existing receipts and55 other holds.'
    def add_arguments(self,parser):
        for arg in ('apply','accept-intake-change','accept-placement-change','use-reviewed-source-review'):parser.add_argument('--'+arg,action='store_true')
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);folder=root/'logs/brunel'/('guarded10-import-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);report=None
        try:
            connection.ensure_connection()
            report=execute(root,folder,apply=options['apply'],accept_intake_change=options['accept_intake_change'],accept_placement_change=options['accept_placement_change'],use_reviewed=options['use_reviewed_source_review'])
            save(folder/'reconciliation.json',report)
        except Exception as exc:
            if report is not None and report.get('database_changes'):raise CommandError('Import committed; report write failed. Exact recovery: '+str(folder/'recovery-before.json')+'; '+str(exc)) from exc
            save(folder/'failure.json',dict(state='blocked_or_rolled_back',error=str(exc),database_changes=False));raise CommandError(str(exc)+' Report folder: '+str(folder)) from exc
        self.stdout.write('Brunel guarded10: '+report['state']+'. Changed records: '+str(report['changed_records'])+'; proposed: '+str(report['proposed_records'])+'; retained fees: '+str(report['retained_fee_scopes'])+'; pending: '+str(report['pending_fee_reviews'])+'.')
        self.stdout.write('First taught-year annual2027/28 fees only; nine placement flags explicitly corrected. No whole-course or placement-year total, inherited award or guessed deposit. Two new EU net conflicts, seven prior EU holds and alumni stacking preserved. No combined-register changes.')
        self.stdout.write('Report: '+str(folder/'reconciliation.json'));self.stdout.write('Applied.' if report['database_changes'] else 'No database writes.')
