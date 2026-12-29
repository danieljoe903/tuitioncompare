"""Inspect the current Bangor ABA pair; no database records are modified."""
import json
from pathlib import Path
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q
from django.utils.timezone import now
from app.models import Course, Tuition, TuitionSource, TuitionUpdateAudit, ScholarshipRule, DepositPolicy

IDS = ('C_UK008_16', 'C_UK008_56')


def contains_id(value, target):
    if isinstance(value, dict):
        return any(contains_id(k, target) or contains_id(v, target) for k, v in value.items())
    if isinstance(value, (tuple, list)):
        return any(contains_id(v, target) for v in value)
    return value == target if isinstance(value, str) else False


def relation_counts(instance):
    result = []
    for rel in instance._meta.related_objects:
        accessor = rel.get_accessor_name()
        if not accessor:
            continue
        name = rel.related_model._meta.label
        try:
            manager = getattr(instance, accessor)
            count = manager.count() if hasattr(manager, 'count') else int(manager is not None)
            result.append({'relation': name, 'accessor': accessor, 'count': count})
        except rel.related_model.DoesNotExist:
            result.append({'relation': name, 'accessor': accessor, 'count': 0})
        except Exception as exc:
            result.append({'relation': name, 'accessor': accessor, 'count': None, 'error': type(exc).__name__})
    return result


report = {'university_id': 'UK008', 'generated_at': now().isoformat(), 'database_changes': False,
          'notes': ['Counts do not include arbitrary external references or IDs embedded in other systems.',
                    'Scholarship and policy JSON is searched for exact course IDs; implicit university-wide rules require separate review.',
                    'No applicant records are printed, and no duplicate is retired.'], 'courses': []}
for cid in IDS:
    c = Course.objects.filter(university_id='UK008', course_id=cid).first()
    if c is None:
        report['courses'].append({'course_id': cid, 'missing': True})
        continue
    data = {'course_id': cid, 'missing': False, 'title': c.title, 'level': c.level,
            'subject_id': c.subject_id, 'is_active': c.is_active, 'start_month': c.start_month,
            'start_year': c.start_year, 'intake_months': c.intake_months, 'duration': c.duration,
            'location': c.location, 'course_url': c.course_url, 'ucas_cao_code': c.ucas_cao_code,
            'work_placement': c.work_placement, 'tuition_rows': [], 'course_relations': relation_counts(c),
            'explicit_scholarship_rule_references': [], 'explicit_deposit_policy_references': []}
    tuitions = list(Tuition.objects.filter(course=c).order_by('residency', 'pk'))
    tids = [t.pk for t in tuitions]
    for t in tuitions:
        source = TuitionSource.objects.filter(tuition=t).first()
        item = {'id': t.pk, 'residency': t.residency, 'currency': t.currency, 'tuition_fee': t.tuition_fee,
                'stored_scholarship': t.scholarship, 'scholarship_source_id': t.scholarship_source_id,
                'stored_deposit': t.tuition_deposit, 'related_counts': relation_counts(t), 'source': None}
        if source:
            raw = source.raw_fees if isinstance(source.raw_fees, dict) else {}
            item['source'] = {'academic_year': source.academic_year, 'fee_basis': source.fee_basis,
                              'source_url': source.source_url, 'source_course_name': source.source_course_name,
                              'source_course_code': source.source_course_code, 'checked_at': source.checked_at,
                              'importer': raw.get('importer'), 'verified': raw.get('verified')}
        data['tuition_rows'].append(item)
    data['tuition_audit_count'] = TuitionUpdateAudit.objects.filter(Q(course_identifier=cid) | Q(tuition_id__in=tids)).distinct().count()
    rules = ScholarshipRule.objects.filter(scholarship__university_id='UK008').select_related('scholarship')
    for rule in rules:
        if contains_id(rule.rules, cid):
            data['explicit_scholarship_rule_references'].append({'id': rule.pk, 'scholarship_id': rule.scholarship_id,
                'name': rule.scholarship.name, 'verified': rule.verified, 'source_url': rule.source_url})
    for policy in DepositPolicy.objects.filter(university_id='UK008'):
        if contains_id(policy.rules, cid):
            data['explicit_deposit_policy_references'].append({'id': policy.pk, 'academic_year': policy.academic_year,
                'verified': policy.verified, 'source_url': policy.source_url})
    report['courses'].append(data)

folder = Path(settings.BASE_DIR) / 'logs' / 'bangor' / ('aba-pair-inspection-' + now().strftime('%Y%m%dT%H%M%S%fZ'))
folder.mkdir(parents=True, exist_ok=True)
output = folder / 'inspection.json'
output.write_text(json.dumps(report, cls=DjangoJSONEncoder, indent=2, ensure_ascii=False), encoding='utf-8')
for item in report['courses']:
    if item.get('missing'):
        print(item['course_id'] + ': NOT FOUND')
        continue
    print(f"{item['course_id']}: {item['title']}; active={item['is_active']}; {item['start_month']} {item['start_year']}; {item['duration']}")
    for t in item['tuition_rows']:
        print(f"  {t['residency']}: {t['currency']} {t['tuition_fee']}; stored scholarship {t['stored_scholarship']}; stored deposit {t['stored_deposit']}; source={'yes' if t['source'] else 'no'}")
    print('  Tuition audit records:', item['tuition_audit_count'])
    print('  Explicit scholarship rules:', len(item['explicit_scholarship_rule_references']), '; explicit deposit policies:', len(item['explicit_deposit_policy_references']))
    for rel in item['course_relations']:
        if rel['count'] != 0:
            print('  Related:', rel['relation'], rel['accessor'], 'count:', rel['count'], rel.get('error', ''))
print('Report:', output)
print('Read-only database inspection. No duplicate retired or database records changed.')
