"""One guarded batch of supported details from the full 58-course investigation."""
import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, ScholarshipRule, DepositPolicy
from app.scraping.uk.bangor.calculation import fee_error, IDS
from app.scraping.uk.bangor.bulk_details_v2 import OWNER, normal, validate_source, plan_digest, proposed_changes

FIELDS = ('title', 'level', 'is_active', 'course_url', 'start_month', 'start_year', 'intake_months', 'duration', 'ucas_cao_code')

def clean(value):
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder))

def protected_state():
    return clean({
        'tuitions': list(Tuition.objects.filter(course__university_id='UK008').order_by('pk').values()),
        'rules': list(ScholarshipRule.objects.filter(scholarship__university_id='UK008').order_by('pk').values()),
        'deposits': list(DepositPolicy.objects.filter(university_id='UK008').order_by('pk').values()),
    })

class Command(BaseCommand):
    help = 'Preview/apply Four previously blocked course-detail proposals; no tuition/rule/policy changes.'
    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--use-reviewed-ucas-captures', action='store_true', help='Use pinned 28 October UCAS captures after HTTP 403; Bangor course pages still fetched live.')
        parser.add_argument('--accept-intake-change', action='store_true')
    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        data = root / 'data/universities/uk/bangor'
        plan = json.loads((data / 'blocked_details_plan.json').read_text(encoding='utf-8'))
        specs = plan['proposals']
        if len(specs) != 4 or len({s['course_id'] for s in specs}) != 4:
            raise CommandError('Unexpected proposal inventory.')
        if {s['course_id'] for s in specs} & IDS:
            raise CommandError('A proposal overlaps the protected verified-fee scope.')
        folder = root / 'logs/bangor' / ('blocked-details-' + now().strftime('%Y%m%dT%H%M%S%fZ'))
        folder.mkdir(parents=True, exist_ok=False)
        captures = folder / 'sources'; captures.mkdir()
        urls = sorted({c['url'] for s in specs for c in s['source_checks']})
        def fetch(pair):
            from app.scraping.uk.bangor.bulk_details_v2_http import capture_source
            url, result = capture_source(pair, captures)
            result['evidence_mode'] = 'live'
            if result.get('error') and '403' in result['error'] and options['use_reviewed_ucas_captures']:
                from app.scraping.uk.bangor.next_batch import reviewed_ucas_capture
                fallback = reviewed_ucas_capture(data / 'next_batch_evidence', url)
                if fallback is not None:
                    fallback['live_error'] = result['error']
                    (captures / fallback['file']).write_text(fallback['text'], encoding='utf-8')
                    result = fallback
            return url, result
        with ThreadPoolExecutor(max_workers=6) as pool:
            evidence = dict(pool.map(fetch, enumerate(urls)))
        blockers = []
        for spec in specs:
            for check in spec['source_checks']:
                captured = evidence[check['url']]
                try:
                    if captured.get('error'): raise ValueError(captured['error'])
                    validate_source(check, captured['text'])
                except Exception as exc:
                    blockers.append({'course_id': spec['course_id'], 'source_url': check['url'], 'reason': str(exc)})
        report = {'owner': OWNER, 'university_id': 'UK008', 'status': 'in_progress',
                  'sources_revalidated': not blockers and all(e.get('evidence_mode') == 'live' for e in evidence.values()), 'database_changes': False,
                  'evidence': {u: {k: v for k, v in e.items() if k != 'text'} for u, e in evidence.items()},
                  'blockers': blockers, 'items': [], 'fee_changes': 0, 'scholarship_rule_changes': 0, 'deposit_policy_changes': 0}
        target = folder / 'reconciliation.json'
        # Independent source failures do not approve the affected proposal and
        # do not block unrelated proposals whose complete source set passed.
        blocked_ids = {item['course_id'] for item in blockers}
        eligible_specs = [spec for spec in specs if spec['course_id'] not in blocked_ids]
        report['proposal_count'] = len(specs)
        report['eligible_proposals'] = len(eligible_specs)
        report['blocked_proposals'] = len(blocked_ids)
        report['eligible_sources_revalidated'] = bool(eligible_specs) and all(evidence[c['url']].get('evidence_mode') == 'live' for s in eligible_specs for c in s['source_checks'])
        report['reviewed_capture_sources'] = [u for u, e in evidence.items() if e.get('evidence_mode') != 'live']
        report['skipped_course_ids'] = sorted(blocked_ids)
        if not eligible_specs:
            target.write_text(json.dumps(report, indent=2), encoding='utf-8')
            raise CommandError('No eligible proposals; no database changes. Report: ' + str(target))
        with transaction.atomic():
            if Course.objects.filter(university_id='UK008').count() != 80:
                raise CommandError('Bangor inventory changed from 80; reconcile before applying this package.')
            protected = protected_state()
            changes_to_save = []
            for spec in eligible_specs:
                cid = spec['course_id']
                c = Course.objects.select_for_update().get(pk=cid, university_id='UK008')
                if not c.is_active or c.title != spec['expected_title'] or c.level != spec['level']:
                    raise CommandError(cid + ': active identity or level changed; review required.')
                current = {k: getattr(c, k) for k in FIELDS}
                if c.start_year not in (2026, 2027): raise CommandError(cid + ': unexpected stored intake year.')
                codes = [check['code'] for check in spec['source_checks'] if check.get('code')]
                if codes and c.ucas_cao_code not in ('', codes[0]): raise CommandError(cid + ': stored course code differs.')
                if spec['level'] == 'UG' and c.start_month != 'September': raise CommandError(cid + ': unexpected UG intake month.')
                if spec['level'] == 'UG' and 'start_year' not in spec['changes'] and c.start_year != 2027:
                    raise CommandError(cid + ': earlier 2027 undergraduate correction is missing.')
                ts = list(Tuition.objects.select_for_update().filter(course=c, residency='INTL'))
                if len(ts) != 1: raise CommandError(cid + ': international tuition row is missing or ambiguous.')
                t = ts[0]
                source = TuitionSource.objects.select_for_update().filter(tuition=t).first()
                if fee_error(t, source) is None: raise CommandError(cid + ': fee unexpectedly verified; stop for scope review.')
                changes = proposed_changes(current, spec)
                if options['apply'] and any(k in changes for k in ('start_month', 'start_year')) and not options['accept_intake_change']:
                    raise CommandError('Use --accept-intake-change after reviewing the preview.')
                source_missing = source is None
                before_raw = {} if source_missing else copy.deepcopy(source.raw_fees)
                if not isinstance(before_raw, dict): raise CommandError(cid + ': unexpected provenance data format.')
                proof = before_raw.get(OWNER, {})
                if not isinstance(proof, dict): raise CommandError(cid + ': unexpected detail review metadata.')
                desired_proof = {'applied': True, 'proposal': spec, 'proposal_sha256': plan_digest(spec)}
                metadata_changed = any(proof.get(k) != v for k, v in desired_proof.items())
                new_raw = copy.deepcopy(before_raw)
                if source_missing:
                    new_raw.update(verified=False, fee_review_status='pending',
                                   note='Course details reviewed only; applicable international tuition remains unverified.')
                if metadata_changed:
                    new_raw[OWNER] = {**desired_proof, 'first_recorded_at': now().isoformat(),
                                      'original_course': current,
                                      'source_sha256': {check['url']: evidence[check['url']]['sha256'] for check in spec['source_checks']},
                                      'source_modes': {check['url']: evidence[check['url']]['evidence_mode'] for check in spec['source_checks']}}
                before = {'course': current, 'raw_fees': before_raw}
                for key, value in spec['changes'].items(): setattr(c, key, value)
                after = {'course': {k: getattr(c, k) for k in FIELDS}, 'raw_fees': new_raw}
                if fee_error(t, source) is None: raise CommandError(cid + ': details must not approve tuition.')
                item = {'course_id': cid, 'changes': changes, 'metadata_changed': metadata_changed,
                        'before': clean(before), 'after': clean(after), 'fee_status': 'pending',
                        'reason': spec['outcome'], 'pending_source_creation': source_missing, 'applied': False}
                report['items'].append(item)
                changes_to_save.append((c, t, source, item, new_raw))
            if options['apply']:
                for c, t, source, item, new_raw in changes_to_save:
                    if item['changes']:
                        c.save(update_fields=list(item['changes']) + ['updated_at'])
                    if item['metadata_changed']:
                        if source is None:
                            # Detail-only holder: no verified fee year, price or fee source URL.
                            source = TuitionSource.objects.create(
                                tuition=t, academic_year='', source_url='',
                                source_course_code=c.ucas_cao_code or '', source_course_name=c.title,
                                fee_basis='unavailable', student_contribution=None, published_total=None,
                                raw_fees=new_raw)
                        else:
                            source.raw_fees = new_raw; source.save(update_fields=['raw_fees'])
                    if item['changes'] or item['metadata_changed']:
                        TuitionUpdateAudit.objects.create(tuition=t, course_identifier=c.pk, residency='INTL', before=item['before'], after=item['after'])
                    item['applied'] = True
                if protected_state() != protected: raise CommandError('Protected tuition/rule/policy state changed; rolling back.')
                report['database_changes'] = any(x['changes'] or x['metadata_changed'] for x in report['items'])
        report['course_changes'] = sum(bool(x['changes']) for x in report['items'])
        report['metadata_changes'] = sum(x['metadata_changed'] for x in report['items'])
        report['pending_source_creations'] = sum(x['pending_source_creation'] for x in report['items'])
        report['apply'] = bool(options['apply'])
        target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
        followup = root / 'logs/bangor/audit-followups' / ('bangor_blocked_details_v1' + ('_applied.json' if options['apply'] else '_preview.json'))
        followup.parent.mkdir(parents=True, exist_ok=True)
        followup.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
        self.stdout.write('Eligible proposals: %s; blocked and skipped: %s.' % (report['eligible_proposals'], report['blocked_proposals']))
        for blocker in blockers:
            self.stdout.write('SKIPPED ' + blocker['course_id'] + ': ' + blocker['reason'])
        self.stdout.write('Reviewed UCAS captures used: ' + str(len(report['reviewed_capture_sources'])))
        self.stdout.write('Course changes: %s; detail metadata changes: %s.' % (report['course_changes'], report['metadata_changes']))
        self.stdout.write('Pending source holders: %s; fee verification remains false.' % report['pending_source_creations'])
        self.stdout.write('No fee, scholarship-rule or deposit-policy changes. These four fee reviews remain open; run overall reconciliation for current totals.')
        self.stdout.write('Report: ' + str(target))
        self.stdout.write('Applied.' if options['apply'] else 'Preview only; no database writes.')
