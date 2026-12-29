"""Read-only review of the two Birkbeck duplicate pairs and the saved identity audit."""
import json,hashlib
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.birkbeck import core as B,corrections4 as C
from app.management.commands.review_birkbeck_identity28 import references

class Command(BaseCommand):
    help='Compare the saved identity28 reference inventory with live counts for two duplicate pairs. Never retires, moves or deletes records.'
    def add_arguments(self,p):p.add_argument('--identity-report',help='Path to the identity28 reconciliation.json; defaults to the latest saved report.')
    def handle(self,*args,**o):
        root=Path(settings.BASE_DIR);p=C.plan();reports=sorted((root/'logs/birkbeck').glob('identity28-review-*/reconciliation.json'))
        prior_path=Path(o['identity_report']) if o['identity_report'] else reports[-1] if reports else None;prior=None;prior_error=None
        try:
            if prior_path:
                prior=json.loads(prior_path.read_text(encoding='utf-8'))
                if prior.get('university_id')!='UK011' or prior.get('assessed')!=28 or not isinstance(prior.get('reference_inventory',{}).get('counts'),dict):raise ValueError('Saved file is not a complete UK011 identity28 reference report.')
        except Exception as exc:prior_error=str(exc);prior=None
        targets={v[k] for v in p['duplicate_pairs'] for k in ['course_id','canonical_candidate']};current=references(targets);baselines={b['course_id']:b for b in p['duplicate_baselines']};pairs=[]
        for item in p['duplicate_pairs']:
            cid=item['course_id'];canonical=item['canonical_candidate'];a=Course.objects.filter(pk=cid).first();b=Course.objects.filter(pk=canonical).first();issues=[]
            if not a or not b:issues.append('One or both course rows are missing.')
            elif str(a.university_id)!='UK011' or str(b.university_id)!='UK011':issues.append('University scope changed.')
            else:
                if any(getattr(a,k)!=baselines[cid][k] for k in B.FIELDS):issues.append('Candidate course scope changed from the identity review.')
                if not a.is_active or not b.is_active:issues.append('One or both records are inactive; re-review retirement state.')
                t=Tuition.objects.filter(course=b,residency='INTL').first();err=B.fee_error(t,TuitionSource.objects.filter(tuition=t).first()) if t else 'Canonical international tuition is missing.'
                if err:issues.append('Canonical fee guard: '+err)
            src=p['duplicate_evidence'][item['source_key']]
            for f,key in [('html_file','sha256'),('text_file','text_sha256')]:
                path=root/C.REL/src[f]
                if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=src[key]:issues.append('Captured alias evidence is missing/changed.')
            before={c:prior['reference_inventory']['counts'].get(c) for c in [cid,canonical]} if prior else None
            after={c:current['counts'][c] for c in [cid,canonical]}
            # Field sets can grow after migrations; show that delta rather than implying references vanished.
            changed=None if before is None else any({k:v for k,v in (before[c] or {}).items() if v}!={k:v for k,v in after[c].items() if v} for c in after)
            pairs.append(dict(course_id=cid,canonical_candidate=canonical,candidate_title=a.title if a else None,canonical_title=b.title if b else None,official_alias_url=src['url'],official_alias_target=src['final_url'],recorded_reference_counts=before,live_reference_counts=after,reference_counts_changed=changed,issues=issues,decision='retain_both_pending_complete_reference_review',retirement_authorized=False))
        result=dict(university_id='UK011',run_date=B.today_local().isoformat(),evidence_assessed_on=p['assessment_date'],saved_identity_report=str(prior_path) if prior_path else None,saved_identity_report_loaded=prior is not None,saved_identity_report_error=prior_error,pairs=pairs,scanned_fields=current['scanned_fields'],unmodelled_file_and_external_reference_audit_complete=False,generic_reference_audit_complete=False,retirements=0,database_changes=False,combined_register_changed=False,status='duplicate_reference_review_incomplete_no_retirements',next_action='Review live counts and every unscanned reference type before preparing retirement. Do not delete tuition rows, transfer awards, or import a second canonical fee.')
        folder=root/'logs/birkbeck'/('duplicate-reference-review-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json';target.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
        # Print the actual reference counts so the next review does not depend on opening a local Windows file remotely.
        self.stdout.write(json.dumps(result,indent=2));self.stdout.write('Report: '+str(target));self.stdout.write('Read-only. Both pairs retained; no database or register changes. Paste this summary for the duplicate-reference decision.')
