"""Read-only reconciliation; does not approve or apply an import."""
import hashlib
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from app.models import Course


class Command(BaseCommand):
    help='Review exact-intake fee and funding evidence for 65 Birkbeck taught routes; no database writes.'

    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR)/'data/universities/uk/birkbeck/taught65-fees-funding'
        try:
            report=deepcopy(json.loads((root/'fee65-review.json').read_text(encoding='utf-8')))
            funding=json.loads((root/'funding-review.json').read_text(encoding='utf-8'))
            baseline=json.loads((root/'baseline65.json').read_text(encoding='utf-8'))
            course_evidence=json.loads((root/'course_evidence.json').read_text(encoding='utf-8'))
            policy_evidence=json.loads((root/'policy_evidence.json').read_text(encoding='utf-8'))
        except (OSError,ValueError) as exc:raise CommandError(f'Missing/invalid Birkbeck review data: {exc}')
        ids=[r['course_id'] for r in baseline]
        if len(ids)!=65 or len(set(ids))!=65 or {r['course_id'] for r in report['records']}!=set(ids):
            raise CommandError('Expected exactly 65 matching unique records; no writes.')
        fields=list(baseline[0])
        live={r['course_id']:r for r in Course.objects.filter(university_id='UK011',course_id__in=ids).values(*fields)}
        drift=[]
        for row in baseline:
            now=live.get(row['course_id'])
            if now is None:drift.append({'course_id':row['course_id'],'issue':'missing_record'})
            else:
                delta={k:{'export':v,'database':now[k]} for k,v in row.items() if now[k]!=v}
                if delta:drift.append({'course_id':row['course_id'],'issue':'changed_scope','fields':delta})
        integrity=[];source_errors=[]
        for name,source in {**course_evidence,**policy_evidence}.items():
            if source.get('error'):
                source_errors.append({'source':name,'error':source['error']});continue
            try:actual=hashlib.sha256((root/source['html_file']).read_bytes()).hexdigest()
            except OSError as exc:integrity.append({'source':name,'issue':str(exc)});continue
            if actual!=source['sha256']:integrity.append({'source':name,'issue':'source_capture_hash_mismatch'})
        today=datetime.now(timezone.utc).date().isoformat()
        report.update(run_date=today,database_scope_matches_export=not drift,database_scope_drift=drift,
            source_integrity_errors=integrity,retained_funding_source_errors=source_errors,
            evidence_recheck_required=today!=report['assessment_date'],actionable_import_proposals=0,
            database_changes=False,combined_register_changed=False,funding_review=funding)
        report['documentary_fee_proposals']=report['supported_fee_proposals']
        # Numeric proposals remain documentary. No fee or eligibility is published by this command.
        if drift or integrity:report['status']='scope_or_evidence_changed_requires_review'
        elif report['evidence_recheck_required']:report['status']='dated_assessment_requires_source_recheck'
        else:report['status']='fee_and_funding_review_completed_import_pending'
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        dest=Path(settings.BASE_DIR)/'logs/birkbeck'/f'taught65-fees-funding-{stamp}'
        dest.mkdir(parents=True,exist_ok=False);path=dest/'reconciliation.json'
        path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        keys=['assessed','assessment_date','run_date','fee_assessment_counts','database_scope_matches_export','evidence_recheck_required','actionable_import_proposals','confirmed_applicant_awards','scholarship_deductions_inferred','applicant_deposit_quotes_inferred','database_changes','combined_register_changed','status']
        self.stdout.write(json.dumps({k:report[k] for k in keys},indent=2))
        self.stdout.write(f'Report: {path}')
        self.stdout.write('65 documentary annual-fee proposals; funding terms and applicant awards remain conditional. No imports or comparison eligibility changes.')
        if drift or integrity:raise CommandError('Scope or evidence differs; review the report. No database writes.')
