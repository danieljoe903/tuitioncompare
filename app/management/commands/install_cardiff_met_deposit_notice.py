"""Install the Cardiff Met comparison-card offer-letter notice with backups."""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import uuid
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from app.scraping.uk.cardiff_met.deposit_card_notice import (
    SCRIPT,TEMPLATE,read_source,patch_script,patch_template,
)


def atomic_write(path,raw,expected):
    if path.is_symlink() or path.read_bytes()!=expected:
        raise ValueError('The display source changed during installation: '+str(path))
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temp.open('xb') as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        if path.read_bytes()!=expected:raise ValueError('Display source changed before replacement.')
        os.replace(temp,path)
    finally:
        if temp.exists():temp.unlink()


class Command(BaseCommand):
    help='Preview or install the Cardiff Met offer-letter deposit message on comparison cards. No database writes.'

    def add_arguments(self,parser):
        parser.add_argument('--apply',action='store_true')

    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR).resolve()
        folder=root/'logs/cardiff-met'/datetime.now(timezone.utc).strftime('deposit-card-notice-%Y%m%dT%H%M%S%fZ')
        folder.mkdir(parents=True)
        report={'university_id':'UK018','database_changes':False,'fee_or_scholarship_changes':False,
            'combined_register_changed':False,'files_changed':[]}
        changed=[];before={};after={}
        try:
            before={relative:read_source(root,relative) for relative in (SCRIPT,TEMPLATE)}
            after={SCRIPT:patch_script(before[SCRIPT]),TEMPLATE:patch_template(before[TEMPLATE])}
            proposals=[name for name in before if before[name]!=after[name]]
            report.update(proposed_files=proposals,source_hashes={name:{
                'before':hashlib.sha256(before[name]).hexdigest(),
                'after':hashlib.sha256(after[name]).hexdigest()} for name in before})
            if not proposals:report['status']='already_installed'
            elif not options['apply']:report['status']='preview'
            else:
                for name in proposals:
                    backup=folder/('compare-tuition.js.before' if name==SCRIPT else 'compare-tuition.html.before')
                    backup.write_bytes(before[name])
                for name in proposals:
                    # Check both current files again before each atomic replacement.
                    for other in before:
                        expected=after[other] if other in changed else before[other]
                        if read_source(root,other)!=expected:raise ValueError('Display source changed during installation.')
                    atomic_write(root/name,after[name],before[name]);changed.append(name)
                report.update(status='applied',files_changed=changed.copy(),backup_folder=str(folder))
        except (OSError,ValueError,UnicodeError) as exc:
            rollback_errors=[]
            for name in reversed(changed):
                try:atomic_write(root/name,before[name],after[name])
                except (OSError,ValueError) as rollback:rollback_errors.append(str(rollback))
            report.update(status='blocked' if not rollback_errors else 'restore_required',reason=str(exc),
                rollback_errors=rollback_errors,files_changed=[] if not rollback_errors else changed)
            (folder/'reconciliation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            raise CommandError(f'{exc} Report {folder / "reconciliation.json"}') from exc
        (folder/'reconciliation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        self.stdout.write(f"Cardiff Met deposit card notice: {report['status']}. Changed {len(report['files_changed'])} display files. No database, tuition or scholarship changes.")
        self.stdout.write('Message: Check your Cardiff Met offer letter for the deposit amount and payment deadline.')
        self.stdout.write(f'Report {folder / "reconciliation.json"}')
