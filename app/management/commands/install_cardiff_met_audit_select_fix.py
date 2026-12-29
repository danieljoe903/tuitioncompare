"""Back up and change one Cardiff Met audit import; never write database rows."""
from datetime import datetime,timezone
import hashlib,json,os,uuid
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from app.scraping.uk.cardiff_met.audit_select_guard import AUDIT_PATH,patch_audit


class Command(BaseCommand):
    help='Preview/install the Cardiff Met multiline SELECT audit guard fix. No financial or database changes.'

    def add_arguments(self,parser):parser.add_argument('--apply',action='store_true')

    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR).resolve();source=root/AUDIT_PATH
        folder=root/'logs/cardiff-met'/datetime.now(timezone.utc).strftime('audit-select-fix-%Y%m%dT%H%M%S%fZ')
        folder.mkdir(parents=True)
        report={'university_id':'UK018','database_changes':False,'fee_changes':False,'scholarship_changes':False,
            'deposit_changes':False,'comparison_changes':False,'receipt_changes':False,'combined_register_changed':False,
            'changed_source_files':0}
        temporary=None
        try:
            if source.is_symlink() or root not in source.resolve().parents or not source.is_file() or source.stat().st_size>2*1024*1024:
                raise ValueError('The current audit source path requires inspection.')
            before=source.read_bytes();after=patch_audit(before)
            report.update(before_sha256=hashlib.sha256(before).hexdigest(),after_sha256=hashlib.sha256(after).hexdigest())
            if before==after:report['status']='already_installed'
            elif not options['apply']:report['status']='preview'
            else:
                backup=folder/'audit_cardiff_met.py.before';backup.write_bytes(before)
                temporary=source.with_name(source.name+'.'+uuid.uuid4().hex+'.tmp')
                with temporary.open('xb') as stream:stream.write(after);stream.flush();os.fsync(stream.fileno())
                if source.read_bytes()!=before:raise ValueError('Audit source changed during installation; rerun the preview.')
                os.replace(temporary,source)
                report.update(status='applied',changed_source_files=1,backup=str(backup))
        except (ValueError,OSError,SyntaxError,UnicodeError) as exc:
            report.update(status='blocked',reason=str(exc))
            (folder/'reconciliation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            raise CommandError(f'{exc} Report {folder / "reconciliation.json"}') from exc
        finally:
            if temporary is not None and temporary.exists():temporary.unlink()
        (folder/'reconciliation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        self.stdout.write(f"Cardiff Met audit SELECT fix: {report['status']}. Changed {report['changed_source_files']} source file; no database, financial or receipt changes.")
        self.stdout.write(f'Report {folder / "reconciliation.json"}')
