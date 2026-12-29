"""All-or-nothing41 gross-fee import. Default preview; no applicant awards written."""
from collections import Counter
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.db import connection,transaction
from django.utils import timezone
from app.models import University,Course,Tuition,TuitionSource,TuitionUpdateAudit
from app.scraping.uk.bcu.duplicate_references import readonly
from app.scraping.uk.bcu.retirement_service import require_atomic_tables,save
from app.management.commands.import_bcu_january4 import protected
from app.scraping.uk.bournemouth import supported4_evidence as PreviousE
from app.scraping.uk.bournemouth.commands import import_bournemouth_supported4 as PreviousM
from app.scraping.uk.brunel import september41 as E,owned41 as O,import41_connector as Connector

def previous_guard(root,today):
    plan=PreviousE.load_plan(root);snapshot,state=PreviousM.read_state(plan,plan['records'],root,today)
    E.require(state=='already_imported' and len(snapshot['sources'])==39,'Previous39 Bournemouth fee receipts must reconcile.')
    return dict(bournemouth_receipts_preserved=39,prior_sources_refreshed=False)

def write_items(items):
    for item in items:
        cid=item['course_id'];after=item['after'];tuition=after['tuition']
        E.require(Course.objects.filter(pk=cid,university_id='UK015').update(**{k:after['course'][k] for k in O.COURSE_FIELDS},updated_at=timezone.now())==1,'Course vanished: '+cid)
        E.require(Tuition.objects.filter(pk=tuition['id'],course_id=cid,residency='INTL').update(tuition_fee=tuition['tuition_fee'],currency='GBP',scholarship=0,tuition_deposit=None,scholarship_source_id=None)==1,'International tuition vanished: '+cid)
        TuitionSource.objects.create(tuition_id=tuition['id'],**after['source'])
        TuitionUpdateAudit.objects.create(tuition_id=tuition['id'],course_identifier=cid,residency='INTL',before=item['before'],after=after)

def execute(root,folder,*,apply=False,accept_intake_change=False,use_reviewed=False,fetch=None):
    root=Path(root);folder=Path(folder);today=O.today_local();plan=E.load_plan(root);base=O.baseline(root)
    E.require(Connector.connected(root),'Install the Brunel41 comparison/ownership hooks first.')
    initial,state=O.read_state(root,today);prior=previous_guard(root,today)
    report=dict(university_id='UK015',owner=O.OWNER,plan_sha256=E.PLAN_SHA,state=state,changed_records=0,proposed_records=0,retained_fee_scopes=len(initial['sources']),pending_fee_reviews=106-len(initial['sources']),held_other_records=106-len(initial['sources']),confirmed_applicant_awards_created=0,numeric_deposit_quotes_created=0,database_changes=False,combined_register_changed=False,funding_holds=plan['funding_holds'],**prior)
    if state=='already_imported':return report
    E.require(not apply or accept_intake_change,'Apply requires --accept-intake-change.')
    E.require(today<O.INTAKE,'September2027 intake has arrived; reassess before import.')
    checks=E.revalidate(plan,root,today,use_reviewed,fetch=fetch);prep=E.report(plan,checks,today)
    report.update(source_checks=checks,source_status_counts=prep['source_status_counts'])
    save(folder/'reconciliation.json',report)
    E.require(not any(s['status']=='blocked' for s in checks.values()),'Required source changes/unavailability/expiry: inspect source checks; no writes.')
    evidence=O.stamp(plan,checks);E.require(O.evidence_valid(plan,evidence,today,fresh=True),'Exact source evidence is not current.')
    E.require(O.read_state(root,today)==(initial,'ready'),'Brunel database changed during source checks.')
    items=[dict(course_id=r['course_id'],before=O.before_state(r,base),after=O.after_state(plan,r,base,evidence)) for r in plan['records']]
    report.update(state='preview',proposed_records=41,items=items)
    save(folder/'reconciliation.json',report)
    if not apply:return report
    require_atomic_tables()
    with transaction.atomic(durable=True):
        University.objects.select_for_update().get(pk='UK015')
        list(Course.objects.select_for_update().filter(university_id='UK015').order_by('pk'))
        list(Tuition.objects.select_for_update().filter(course__university_id='UK015').order_by('pk'))
        list(TuitionSource.objects.select_for_update().filter(tuition__course__university_id='UK015').order_by('pk'))
        E.require(O.read_state(root,O.today_local())==(initial,'ready'),'Brunel changed before apply; no overwrite.')
        E.require(Connector.connected(root) and E.load_plan(root)==plan,'Source hook/plan changed before apply.')
        E.require(O.evidence_valid(plan,evidence,O.today_local(),fresh=True),'Evidence expired before apply.')
        previous_guard(root,O.today_local())
        with connection.execute_wrapper(readonly):before_protected=protected(E.IDS)
        save(folder/'recovery-before.json',dict(owner=O.OWNER,initial_snapshot=initial,items=items,protected_hashes=before_protected,plan_sha256=E.PLAN_SHA,state='prepared_before_atomic_write'))
        write_items(items)
        E.require(O.read_state(root,O.today_local())[1]=='already_imported','Post-write41 ownership reconciliation failed.')
        previous_guard(root,O.today_local())
        with connection.execute_wrapper(readonly):E.require(protected(E.IDS)==before_protected,'Protected universities/rows changed; transaction rolled back.')
    report.update(state='applied',database_changes=True,changed_records=41,retained_fee_scopes=41,pending_fee_reviews=65)
    return report

class Command(BaseCommand):
    help='Preview or atomically import41 Brunel September2027 international annual entry-year fees and pinned conditional funding metadata.'
    def add_arguments(self,parser):
        for arg in ['apply','accept-intake-change','use-reviewed-source-review']:parser.add_argument('--'+arg,action='store_true')
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);folder=root/'logs/brunel'/('september41-import-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        report=None
        try:
            connection.ensure_connection()
            report=execute(root,folder,apply=options['apply'],accept_intake_change=options['accept_intake_change'],use_reviewed=options['use_reviewed_source_review'])
            save(folder/'reconciliation.json',report)
        except Exception as exc:
            if report is not None and report.get('database_changes'):raise CommandError('Import committed; report write failed. Recovery: '+str(folder/'recovery-before.json')+'; '+str(exc)) from exc
            save(folder/'failure.json',dict(state='blocked_or_rolled_back',error=str(exc),database_changes=False))
            raise CommandError(str(exc)+' Report folder: '+str(folder)) from exc
        self.stdout.write('Brunel September41: '+report['state']+'. Changed records: '+str(report['changed_records'])+'; retained fees: '+str(report['retained_fee_scopes'])+'; pending: '+str(report['pending_fee_reviews'])+'.')
        self.stdout.write('Annual2027/28 entry-year tuition only. Conditional scholarships require verified scope/evidence; sevenEU net conflicts and alumni stacking remain held. No applicant award or deposit balance created.')
        self.stdout.write('Report: '+str(folder/'reconciliation.json'))
        self.stdout.write('Applied.' if report['database_changes'] else 'No database writes.')
