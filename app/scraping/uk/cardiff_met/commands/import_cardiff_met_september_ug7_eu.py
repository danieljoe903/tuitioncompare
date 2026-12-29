"""Separate guarded fee import with the selected conditional EU price category."""
from datetime import date,timezone as utc
import hashlib
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.core.management.base import BaseCommand,CommandError
from django.db import connection,DatabaseError
from django.utils import timezone
from app.models import Course,TuitionSource
from app.scraping.uk.bcu.duplicate_references import readonly
from ..guarded7_preparation import load_plan,prepare,IDS,PLAN_SHA256
from ..remaining168_review import load_review
from ..guarded7_access_review import checked_sources
from .. import guarded7_eu_import as core
from ..guarded7_eu_patch import patch_views,patch_audit,atomic_bytes
from ..mba_retirement import serializable_transaction,command_lock
from .prepare_cardiff_met_september_ug7 import validate_database
from .import_cardiff_met_january4 import save_report


VIEW='app/views.py'
AUDIT='app/scraping/uk/cardiff_met/commands/audit_cardiff_met.py'


def checked_files(root):
    current={VIEW:(root/VIEW).read_bytes(),AUDIT:(root/AUDIT).read_bytes()}
    staged={VIEW:patch_views(current[VIEW]),AUDIT:patch_audit(current[AUDIT])}
    return current,staged


class Command(BaseCommand):
    help='Preview/stage/apply seven September 2027 annual fees and the conditional selected-country EU price category.'

    def add_arguments(self,parser):
        modes=parser.add_mutually_exclusive_group()
        modes.add_argument('--stage',action='store_true')
        modes.add_argument('--apply',action='store_true')
        parser.add_argument('--accept-intake-change',action='store_true')
        parser.add_argument('--accept-campus-correction',action='store_true')
        parser.add_argument('--accept-conditional-eu-pricing',action='store_true')
        parser.add_argument('--use-reviewed-source-review',action='store_true')
        parser.add_argument('--use-reviewed-ucas-access-review',action='store_true')

    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR).resolve();now=timezone.now().astimezone(utc.utc)
        folder=root/'logs/cardiff-met'/now.strftime('september-ug7-eu-import-%Y%m%dT%H%M%S%fZ');folder.mkdir(parents=True)
        path=folder/'reconciliation.json'
        report={'university_id':'UK018','run_at':now.isoformat(),'changed_course_records':0,'database_changes':False,
            'csv_changes':False,'combined_register_changed':False,'confirmed_applicant_awards_created':0,
            'deposit_amounts_imported':0,'proposed':0,'transaction_committed':False,'source_files_changed':False}
        committed=False
        try:
            plan=load_plan(root);review=load_review(root)
            originals,staged=checked_files(root)
            report['hooks_installed']=originals==staged
            connection.ensure_connection()
            with command_lock(root):
                with connection.execute_wrapper(readonly):
                    payload=core.read_receipt(root)
                    owned=TuitionSource.objects.filter(tuition__course_id__in=IDS).exists()
                    if owned:
                        current=core.verify_after(root,plan,payload,allow_prepared=True)
                        core.require(originals==staged,'The seven-course comparison and audit hooks must remain installed.')
                        if payload['phase']=='prepared':
                            payload.update(phase='applied',after_snapshot_sha256=core.digest(core.candidate_snapshot(current)))
                            core.write_receipt(root,payload)
                        report.update(status='already_imported',retained_fee_receipts=47,pending_fee_reviews=161)
                    else:
                        before,assessment=validate_database(root,now,review)
                        rows=core.before_rows(plan,before)
                        if payload:
                            core.require(payload['phase']=='prepared' and core.digest(before)==core.digest(payload['before_snapshot']),
                                'The staged baseline changed; do not replace its signed receipt automatically.')
                if not owned:
                    self.stdout.write('Checking 16 pinned sources. No fee or scholarship write occurs before all source, database and approval checks pass.')
                    checks=checked_sources(root,plan,now.astimezone(ZoneInfo('Africa/Lagos')).date(),
                        options['use_reviewed_source_review'],options['use_reviewed_ucas_access_review'])
                    finished=timezone.now().astimezone(utc.utc)
                    with connection.execute_wrapper(readonly):
                        final,assessment=validate_database(root,finished,review)
                        core.require(core.digest(before)==core.digest(final),'Database changed while checking sources.')
                        prepared=prepare(plan,review,assessment,checks,finished.astimezone(ZoneInfo('Africa/Lagos')).date())
                    report['preparation']=prepared;report['source_checks']=checks
                    core.require(prepared['status']=='guarded_preparation_complete_import_pending',
                        'Seven exact fees and funding/deposit policies must all pass; inspect preparation blockers.')
                    report.update(proposed=7,records=prepared['records'],
                        eu_quote={'gross_gbp':'16000.00','conditional_deduction_gbp':'6210.00','conditional_net_gbp':'9790.00',
                            'audience':'eligible_selected_country_eu_applicants','applicant_award_confirmed':False},
                        retained_fee_receipts=40,pending_fee_reviews=168)
                    new_payload={'owner':core.OWNER,'plan_sha256':PLAN_SHA256,'database_binding':core.database_binding(),
                        'phase':'prepared','before_snapshot':core.clean(before),'rows':core.clean(rows),
                        'source_checks':checks,'evidence_expires_on':plan['expires_on']}
                    if options['stage']:
                        # This signed, reviewable baseline is written before installing hooks;
                        # no database rows are changed by stage.
                        core.write_receipt(root,new_payload)
                        changed=[]
                        try:
                            for relative in (VIEW,AUDIT):
                                if staged[relative]!=originals[relative]:
                                    (folder/(Path(relative).name+'.before')).write_bytes(originals[relative])
                                    atomic_bytes(root/relative,staged[relative],originals[relative]);changed.append(relative)
                        except (OSError,ValueError):
                            for relative in reversed(changed):atomic_bytes(root/relative,originals[relative],staged[relative])
                            raise
                        report.update(status='staged',hooks_installed=True,source_files_changed=bool(changed))
                    elif options['apply']:
                        core.require(all(options[k] for k in ('accept_intake_change','accept_campus_correction','accept_conditional_eu_pricing')),
                            'Apply requires --accept-intake-change --accept-campus-correction --accept-conditional-eu-pricing.')
                        core.require(originals==staged,'Run --stage to install the scoped comparison and audit hooks first.')
                        core.require(payload is not None,'Run --stage to sign the current baseline before apply.')
                        core.require(core.digest(before)==core.digest(payload['before_snapshot']),'Staged financial baseline changed.')
                        new_payload['source_file_sha256']={relative:hashlib.sha256(raw).hexdigest() for relative,raw in originals.items()}
                        core.write_receipt(root,new_payload)
                        with serializable_transaction():
                            core.lock_inventory()
                            with connection.execute_wrapper(readonly):
                                locked,_=validate_database(root,timezone.now(),review)
                                core.require(core.digest(locked)==core.digest(before),'Locked course or financial state differs from staged baseline.')
                                for relative,raw in originals.items():core.require((root/relative).read_bytes()==raw,'Staged source file changed before apply.')
                                core.before_rows(plan,locked)
                            apply_day=timezone.now().astimezone(ZoneInfo('Africa/Lagos')).date()
                            core.require(date.fromisoformat(plan['reviewed_on'])<=apply_day<=date.fromisoformat(plan['expires_on']),'Source evidence expired while waiting for database locks.')
                            core.apply_rows(plan,new_payload)
                            with connection.execute_wrapper(readonly):
                                after=core.verify_after(root,plan,new_payload,allow_prepared=True,preserve_others=True)
                            for relative,raw in originals.items():core.require((root/relative).read_bytes()==raw,'Staged source file changed during apply.')
                        committed=True
                        new_payload.update(phase='applied',after_snapshot_sha256=core.digest(core.candidate_snapshot(after)))
                        core.write_receipt(root,new_payload)
                        report.update(status='applied',changed_course_records=7,database_changes=True,
                            transaction_committed=True,retained_fee_receipts=47,pending_fee_reviews=161,
                            tuition_rows_updated=14,owned_sources_created=14,audit_rows_created=14)
                    else:report['status']='preview'
            save_report(path,report)
        except (ValueError,KeyError,OSError,DatabaseError,SyntaxError,ObjectDoesNotExist) as exc:
            report.update(status='committed_receipt_finalization_required' if committed else 'blocked',reason=str(exc),
                transaction_committed=committed,database_changes=committed,changed_course_records=7 if committed else 0)
            save_report(path,report)
            raise CommandError(f'{exc} Report {path}') from exc
        self.stdout.write(f"Cardiff Met UG7 EU: {report['status']}. Proposed {report['proposed']}, changed {report['changed_course_records']}; {report['retained_fee_receipts']} retained fees / {report['pending_fee_reviews']} pending.")
        self.stdout.write('Eligible-EU conditional category: GBP16,000 - GBP6,210 = GBP9,790 annual tuition. General INTL: GBP16,000; personal award and deposit unconfirmed. No register changes.')
        self.stdout.write(f'Report {path}')
