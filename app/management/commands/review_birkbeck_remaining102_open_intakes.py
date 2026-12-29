"""Read-only reconciliation of the 31 October 2026 Birkbeck intake assessment."""
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from app.models import Course


class Command(BaseCommand):
    help = 'Reconcile 102 Birkbeck records against the dated intake review; no database writes.'

    def handle(self, *args, **options):
        root=Path(settings.BASE_DIR)/'data/universities/uk/birkbeck/remaining102-open-intakes'
        try:
            report=deepcopy(json.loads((root/'remaining102-intake-review.json').read_text(encoding='utf-8')))
            baseline=json.loads((root/'baseline102.json').read_text(encoding='utf-8'))
        except (OSError,ValueError) as exc:
            raise CommandError(f'Missing or invalid Birkbeck assessment files: {exc}')
        ids=[row['course_id'] for row in baseline]
        if len(ids)!=102 or len(set(ids))!=102:
            raise CommandError('Expected 102 unique baseline records; no database writes.')
        fields=list(baseline[0])
        live={r['course_id']:r for r in Course.objects.filter(university_id='UK011',course_id__in=ids).values(*fields)}
        drift=[]
        for before in baseline:
            current=live.get(before['course_id'])
            if current is None:
                drift.append({'course_id':before['course_id'],'issue':'missing_record'})
            else:
                changes={k:{'export':v,'database':current[k]} for k,v in before.items() if current[k]!=v}
                if changes:drift.append({'course_id':before['course_id'],'issue':'changed_scope','fields':changes})
        today=datetime.now(timezone.utc).date().isoformat()
        report.update(run_date=today,database_scope_matches_export=not drift,database_scope_drift=drift,
                      evidence_recheck_required=today!=report['assessment_date'],
                      actionable_import_proposals=0,database_changes=False,combined_register_changed=False)
        if drift:
            report['status']='database_scope_changed_requires_review'
        elif today!=report['assessment_date']:
            report['status']='dated_assessment_requires_source_recheck'
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        dest=Path(settings.BASE_DIR)/'logs/birkbeck'/f'remaining102-open-intakes-{stamp}'
        dest.mkdir(parents=True,exist_ok=False)
        path=dest/'reconciliation.json'
        path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        self.stdout.write(json.dumps({k:report[k] for k in ['assessed','assessment_date','run_date','assessment_counts','database_scope_matches_export','evidence_recheck_required','actionable_import_proposals','database_changes','combined_register_changed','status']},indent=2))
        self.stdout.write(f'Report: {path}')
        self.stdout.write('Dated intake assessment only. No course, tuition, funding, API, frontend, scheduler or register changes.')
        if drift:raise CommandError('Database differs from the export; review the recorded drift before any import.')
