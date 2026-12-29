"""Preview, stage and apply one reviewed May2027 course fee with signed ownership."""
from datetime import date,timezone as utc
from decimal import InvalidOperation
import hashlib
from pathlib import Path
from zoneinfo import ZoneInfo
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.core.management.base import BaseCommand,CommandError
from django.db import connection,DatabaseError
from django.utils import timezone
from app.models import TuitionSource
from ..audit_select_guard import read_only
from ..may3_review import load_review
from ..remaining168_review import load_review as load_prior
from ..may_acs_preparation import load_plan,PLAN_SHA256,CID
from ..may_acs_access_review import checked_sources
from ..may_acs_import_preview import import_preview
from .. import may_acs_import as core
from ..may_acs_patch import checked_files,atomic_bytes,VIEW,AUDIT
from ..mba_retirement import serializable_transaction,command_lock
from .prepare_cardiff_met_may_acs import validate_database
from .import_cardiff_met_january4 import save_report


def current_audit(root,now):
    # Use the retained original40 audit even for successive call_command runs
    # in one process; the installed footer handles ordinary audit commands.
    from .audit_cardiff_met import _build_prior40_audit
    return core.augment_audit(root,now,_build_prior40_audit(root,now))


class Command(BaseCommand):
    help='Separate guarded import of one May2027 MSc, GBP17,600 course fee; no personal award or deposit quote.'

    def add_arguments(self,parser):
        mode=parser.add_mutually_exclusive_group()
        mode.add_argument('--stage',action='store_true');mode.add_argument('--apply',action='store_true')
        parser.add_argument('--accept-intake-change',action='store_true')
        parser.add_argument('--accept-fee-update',action='store_true')
        parser.add_argument('--use-reviewed-source-review',action='store_true')
        parser.add_argument('--use-reviewed-ucas-access-review',action='store_true')

    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR).resolve();now=timezone.now().astimezone(utc.utc)
        folder=root/'logs/cardiff-met'/now.strftime('may-acs-import-%Y%m%dT%H%M%S%fZ');folder.mkdir(parents=True)
        path=folder/'reconciliation.json'
        report={'university_id':'UK018','course_id':CID,'run_at':now.isoformat(),'proposed':0,
            'changed_course_records':0,'database_changes':False,'csv_changes':False,'combined_register_changed':False,
            'transaction_committed':False,'source_files_changed':False,'confirmed_applicant_awards_created':0,
            'applicant_deposit_quotes_created':0,'active_conditional_price_rules_created':0,'source_reviews_renewed':False}
        committed=False
        try:
            review=load_review(root);prior=load_prior(root);plan=load_plan(root,review)
            originals,staged=checked_files(root)
            report['hooks_installed']=originals==staged
            connection.ensure_connection()
            with command_lock(root):
                with connection.execute_wrapper(read_only):
                    payload=core.read_receipt(root)
                    owned=TuitionSource.objects.filter(tuition__course_id=CID).exists()
                    if owned:
                        current=core.verify_after(root,plan,payload,allow_prepared=True)
                        core.require(originals==staged,'The May comparison and audit hooks must remain installed.')
                        audit=current_audit(root,now)
                        core.require((audit['verified_international_fee_receipts'],audit['outstanding_active_fee_reviews'])==(48,160),'Expected48 verified/160 pending after the May import.')
                        if payload['phase']=='prepared':
                            payload.update(phase='applied',after_snapshot_sha256=core.digest(core.candidate_snapshot(current)))
                            core.write_receipt(root,payload)
                        report.update(status='already_imported',retained_fee_receipts=48,pending_fee_reviews=160)
                    else:
                        before,_=validate_database(root,now,review,prior)
                        rows=core.before_rows(plan,before)
                        if payload:
                            core.require(payload['phase']=='prepared' and core.digest(before)==core.digest(payload['before_snapshot']),
                                'The staged May baseline changed; its signed receipt cannot be replaced automatically.')
                if not owned:
                    self.stdout.write('Checking nine pinned sources and the existing47 fee scopes. No fee write before all source/database/approval checks pass.')
                    checks=checked_sources(root,plan,now.astimezone(ZoneInfo('Africa/Lagos')).date(),
                        use_reviewed=options['use_reviewed_source_review'],use_ucas_review=options['use_reviewed_ucas_access_review'])
                    finished=timezone.now().astimezone(utc.utc)
                    with connection.execute_wrapper(read_only):
                        final,assessment=validate_database(root,finished,review,prior)
                        core.require(core.digest(before)==core.digest(final),'Database changed while checking May sources.')
                        preview=import_preview(plan,review,assessment,before,checks,finished)
                    report.update(preview=preview,source_checks=checks,retained_fee_receipts=47,pending_fee_reviews=161)
                    core.require(preview['proposed_import_candidate_count']==1,'The exact May fee/funding/deposit/route source checks must all pass; inspect preview blockers.')
                    report.update(proposed=1,records=preview['proposals'])
                    new={'owner':core.OWNER,'course_id':CID,'plan_sha256':PLAN_SHA256,'database_binding':core.database_binding(),
                        'phase':'prepared','before_snapshot':core.clean(before),'rows':core.clean(rows),'source_checks':checks,
                        'evidence_expires_on':plan['expires_on']}
                    if options['stage']:
                        core.write_receipt(root,new)
                        changed=[]
                        try:
                            for relative in (VIEW,AUDIT):
                                if originals[relative]!=staged[relative]:
                                    (folder/(Path(relative).name+'.before')).write_bytes(originals[relative])
                                    atomic_bytes(root/relative,staged[relative],originals[relative]);changed.append(relative)
                        except (OSError,ValueError):
                            for relative in reversed(changed):atomic_bytes(root/relative,originals[relative],staged[relative])
                            raise
                        report.update(status='staged',hooks_installed=True,source_files_changed=bool(changed))
                    elif options['apply']:
                        core.require(options['accept_intake_change'] and options['accept_fee_update'],
                            'Apply requires --accept-intake-change --accept-fee-update.')
                        core.require(originals==staged and payload is not None,'Run --stage first to install the scoped hooks and sign the baseline.')
                        core.require(core.digest(before)==core.digest(payload['before_snapshot']),'Staged May financial baseline changed.')
                        new['source_file_sha256']={name:hashlib.sha256(raw).hexdigest() for name,raw in originals.items()}
                        core.write_receipt(root,new)
                        with serializable_transaction():
                            core.lock_inventory()
                            with connection.execute_wrapper(read_only):
                                locked,_=validate_database(root,timezone.now(),review,prior)
                                core.require(core.digest(locked)==core.digest(before),'Locked May baseline differs from staging.')
                                core.before_rows(plan,locked)
                            for name,raw in originals.items():core.require((root/name).read_bytes()==raw,'Staged source file changed before apply.')
                            day=timezone.now().astimezone(ZoneInfo('Africa/Lagos')).date()
                            core.require(date.fromisoformat(plan['reviewed_on'])<=day<=date.fromisoformat(plan['expires_on']),'May source evidence expired while waiting for locks.')
                            core.apply_rows(plan,new)
                            with connection.execute_wrapper(read_only):
                                after=core.verify_after(root,plan,new,allow_prepared=True,preserve_others=True)
                                audit=current_audit(root,timezone.now())
                                core.require((audit['verified_international_fee_receipts'],audit['outstanding_active_fee_reviews'])==(48,160),'The post-import48/160 audit failed.')
                            for name,raw in originals.items():core.require((root/name).read_bytes()==raw,'Staged source file changed during apply.')
                        committed=True
                        new.update(phase='applied',after_snapshot_sha256=core.digest(core.candidate_snapshot(after)))
                        core.write_receipt(root,new)
                        report.update(status='applied',changed_course_records=1,database_changes=True,transaction_committed=True,
                            retained_fee_receipts=48,pending_fee_reviews=160,tuition_rows_updated=len(rows['before_tuitions']),
                            owned_sources_created=len(rows['before_tuitions']),audit_rows_created=len(rows['before_tuitions']))
                    else:report['status']='preview'
            save_report(path,report)
        except (InvalidOperation,ValueError,KeyError,OSError,DatabaseError,SyntaxError,ObjectDoesNotExist) as exc:
            report.update(status='committed_receipt_finalization_required' if committed else 'blocked',reason=str(exc),
                transaction_committed=committed,database_changes=committed,changed_course_records=1 if committed else 0)
            if committed:report.update(retained_fee_receipts=48,pending_fee_reviews=160)
            save_report(path,report)
            raise CommandError(f'{exc} Report {path}') from exc
        self.stdout.write(f"Cardiff Met May MSc: {report['status']}. Proposed {report['proposed']}, changed {report['changed_course_records']}; {report['retained_fee_receipts']} retained / {report['pending_fee_reviews']} pending.")
        self.stdout.write('GBP17,600 one-year course tuition; zero automatic deduction; conditional funding saved. Offer-specific deposit and application availability unconfirmed. No CSV/register changes.')
        self.stdout.write(f'Report {path}')
