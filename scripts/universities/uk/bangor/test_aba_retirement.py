"""Read-only checks after applying the duplicate retirement."""
from app.models import Course, Tuition, TuitionUpdateAudit

canonical=Course.objects.get(university_id='UK008',course_id='C_UK008_16')
duplicate=Course.objects.get(university_id='UK008',course_id='C_UK008_56')
assert canonical.is_active is True
assert duplicate.is_active is False
left={t.residency:t for t in Tuition.objects.filter(course=canonical)}
right={t.residency:t for t in Tuition.objects.filter(course=duplicate)}
assert set(left)==set(right)=={'EU','INTL'}
for kind in left:
    for field in ('currency','tuition_fee','scholarship','tuition_deposit'):
        assert getattr(left[kind],field)==getattr(right[kind],field),(kind,field)
audits=TuitionUpdateAudit.objects.filter(course_identifier=duplicate.course_id)
assert audits.count()==1
audit=audits.first()
assert audit.after.get('action')=='bangor_aba_duplicate_v1'
assert audit.after.get('canonical_id')==canonical.course_id
assert audit.after.get('is_active') is False
print('PASS: canonical active; duplicate inactive; both tuition histories preserved; retirement audited.')
print('Fee, scholarship, deposit and duration verification remain pending. No database records changed.')
