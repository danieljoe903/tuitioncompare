"""Read-only identity, exact-scope and reference review for the remaining 28 records."""
import copy,hashlib,json
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.birkbeck import core as B

REL='data/universities/uk/birkbeck/identity28'
REVIEW_SHA='626accb5ec09c3eb55099fd32c48b6cfa72e757284831ae95c67c0d8b6b4b9c2'
def load_review(root=None):
    folder=Path(root or settings.BASE_DIR)/REL;blob=(folder/'review.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=REVIEW_SHA:raise ValueError('Identity28 manifest changed; review evidence and code together.')
    r=json.loads(blob);ids={x['course_id'] for x in r['records']}
    if len(r['records'])!=28 or ids!={x['course_id'] for x in r['baseline']} or len(ids)!=28:raise ValueError('Expected exactly 28 pinned baseline identities.')
    if dict(Counter(x['assessment'] for x in r['records']))!=r['assessment_counts']:raise ValueError('Identity28 counts disagree.')
    for key,s in r['sources'].items():
        if s['error']:continue
        for f,sha in [('html_file','sha256'),('text_file','text_sha256')]:
            p=folder/s[f]
            if folder.resolve() not in p.resolve().parents or hashlib.sha256(p.read_bytes()).hexdigest()!=s[sha]:raise ValueError('Source checksum changed: '+key)
    from app.scraping.uk.birkbeck.source_parser import parse,section
    import re
    for x in r['documentary_correction_candidates']:
        html=(folder/r['sources'][x['source_key']]['html_file']).read_text(encoding='utf-8');fees=section(html,'fees');heads=list(re.finditer(r'<h3\b[^>]*>.*?</h3>',fees,re.I|re.S));matches=[]
        for i,m in enumerate(heads):
            if parse(m.group()).text()==x['fee_heading']:matches.append(parse(fees[m.start():heads[i+1].start() if i+1<len(heads) else len(fees)]).text())
        if matches!=[x['fee_evidence']] or x['application_route'] not in parse(html).links:raise ValueError('Exact award/intake/mode fee/application evidence changed: '+x['course_id'])
        if 'Full-time international students: £'+format(int(float(x['amount'])),',')+' per year' not in matches[0] or '2027-28' not in matches[0]:raise ValueError('Wrong international amount/academic year.')
    redirects={'extra-0':'https://www.bbk.ac.uk/courses/postgraduate/creative-industries-management-and-policy','extra-10':'https://www.bbk.ac.uk/courses/undergraduate/computer-science','alias-0':'https://www.bbk.ac.uk/courses/undergraduate/art-history-with-curating'}
    if any(r['sources'][k].get('final_url')!=v or r['sources'][k]['url']==v for k,v in redirects.items()):raise ValueError('Documented former-URL redirect changed.')
    return r

def exact_json_references(value,targets):
    if isinstance(value,str):return {value}&targets
    if isinstance(value,dict):
        found=set(value)&targets
        for v in value.values():found.update(exact_json_references(v,targets))
        return found
    if isinstance(value,list):
        found=set()
        for v in value:found.update(exact_json_references(v,targets))
        return found
    return set()

def references(ids):
    """Count modelled FKs plus exact known text/JSON tokens. Never move references."""
    counts={cid:{} for cid in ids};scans=[]
    for m in apps.get_models(include_auto_created=True):
        if m._meta.proxy:continue
        for f in m._meta.concrete_fields:
            label=m._meta.label+'.'+f.name
            if getattr(f,'related_model',None) is Course:
                for cid in ids:counts[cid][label]=m.objects.filter(**{f.attname:cid}).count()
                scans.append(label)
            elif m._meta.app_label==Course._meta.app_label and f.name in ['course_identifier','course_id'] and f.get_internal_type() in ['CharField','TextField'] and m is not Course:
                for cid in ids:counts[cid][label]=m.objects.filter(**{f.name:cid}).count()
                scans.append(label)
            elif m._meta.app_label==Course._meta.app_label and f.get_internal_type()=='JSONField':
                for cid in ids:counts[cid][label]=0
                for value in m.objects.values_list(f.name,flat=True).iterator(chunk_size=100):
                    for cid in exact_json_references(value,ids):counts[cid][label]+=1
                scans.append(label+' (exact JSON strings/keys only)')
    return dict(counts=counts,scanned_fields=scans,unmodelled_file_and_external_reference_audit_complete=False,generic_reference_audit_complete=False,retirement_authorized=False,note='Counts are read-only and are not permission to merge/retire. Free-text substring, generic/external/file references and user-specific identity mapping are not exhaustively established.')

def reconcile():
    r=load_review();expected=set(r['original_inventory_ids']);actual=set(Course.objects.filter(university_id='UK011').values_list('pk',flat=True))
    if actual!=expected:raise ValueError('Original 108-course database inventory changed.')
    for b in r['baseline']:
        c=Course.objects.get(pk=b['course_id'])
        if any(getattr(c,k)!=b[k] for k in B.FIELDS):raise ValueError(c.pk+': unresolved course scope changed; re-review this identity.')
    fees={x['course_id']:x for x in B.plan()['snapshot']['tuitions'] if x['residency']=='INTL'}
    for b in r['baseline']:
        cid=b['course_id'];old=fees.get(cid);ts=list(Tuition.objects.filter(course_id=cid,residency='INTL'))
        if old is None:
            if ts:raise ValueError(cid+': previously missing tuition row now exists; review its provenance.')
        else:
            if len(ts)!=1:raise ValueError(cid+': expected one baseline international fee row.')
            t=ts[0]
            if any(B.money(getattr(t,k))!=B.money(old[k]) for k in ['tuition_fee','scholarship']) or t.currency!=old['currency'] or t.scholarship_source_id!=old['scholarship_source_id'] or (None if t.tuition_deposit is None else B.money(t.tuition_deposit))!=(None if old['tuition_deposit'] is None else B.money(old['tuition_deposit'])):raise ValueError(cid+': baseline monetary values changed; read-only review will not overwrite them.')
    specs=B.comparison_manifest()
    if len(B.manifest())!=65 or len(specs)!=70:raise ValueError('Expected the original 65 and applied corrections5 installation.')
    errors=[]
    for cid in specs:
        t=Tuition.objects.get(course_id=cid,residency='INTL');reason=B.fee_error(t,TuitionSource.objects.filter(tuition=t).first())
        if reason:errors.append(dict(course_id=cid,reason=reason))
    targets={x['course_id'] for x in r['records']}|{x['canonical_candidate'] for x in r['duplicate_candidates']}
    ref=references(targets);today=B.today_local();assessed=date.fromisoformat(r['assessment_date']);expired=not assessed<=today<=assessed+timedelta(days=14)
    report={k:copy.deepcopy(v) for k,v in r.items() if k not in ['sources','baseline','original_inventory_ids']}
    report.update(run_date=today.isoformat(),database_scope_matches_export=True,verified_fee_guards_passed=70-len(errors),fee_guard_errors=errors,reference_inventory=ref,evidence_recheck_required=expired,sources_rechecked_live=False,successful_source_captures=sum(not x['error'] for x in r['sources'].values()),source_access_failures=[dict(url=x['url'],reason=x['error']) for x in r['sources'].values() if x['error']])
    report['partner_application_status']={k:('not_yet_open' if today<date.fromisoformat(v['applications_open']) else 'application_deadline_passed' if today>date.fromisoformat(v['applications_close']) else 'within_published_application_window') for k,v in r['partner_scope'].items() if k in ['april2027','october2027']}
    if errors or expired:report['status']='identity_review_needs_evidence_recheck'
    return report

class Command(BaseCommand):
    help='Read-only review of 28 Birkbeck identities, four documentary correction candidates and two duplicate/reference candidates. No apply mode.'
    def handle(self,*args,**options):
        try:r=reconcile()
        except Exception as exc:raise CommandError(str(exc)) from exc
        folder=Path(settings.BASE_DIR)/'logs/birkbeck'/('identity28-review-'+timezone.now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json';target.write_text(json.dumps(r,indent=2,ensure_ascii=False),encoding='utf-8')
        summary={k:r[k] for k in ['assessed','assessment_date','run_date','assessment_counts','verified_fee_guards_passed','evidence_recheck_required','partner_application_status','actionable_import_proposals','database_changes','combined_register_changed','status']};summary.update(documentary_correction_candidates=4,duplicate_candidates=2,retirements=0)
        self.stdout.write(json.dumps(summary,indent=2));self.stdout.write('Report: '+str(target));self.stdout.write('70 imported / 38 pending unchanged. Four correction candidates require separate guarded approval/import; two duplicate candidates require further reference review. No database or combined-register changes.')
