"""Read-only retirement, canonical, source and fee guards."""
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm import detail_corrections as D
from app.scraping.uk.bimm.duplicate_retirement import PAIRS,read_retirement
for canonical_id,duplicate_id in PAIRS:
    canonical=Course.objects.get(pk=canonical_id);duplicate=Course.objects.get(pk=duplicate_id)
    assert canonical.is_active and not duplicate.is_active,(canonical_id,duplicate_id)
    t=Tuition.objects.get(course=duplicate,residency='INTL');source=TuitionSource.objects.get(tuition=t)
    receipt=read_retirement(duplicate,source);assert receipt and receipt['canonical_course_id']==canonical_id,duplicate_id
    assert D.read_review(duplicate,source) and fee_error(t,source) is not None,duplicate_id
    assert not D.relation_audit(duplicate)['external_reference_count'],duplicate_id
    print('PASS',duplicate_id,'inactive; canonical',canonical_id,'active; unverified tuition and provenance retained.')
for cid in __import__('app.scraping.uk.bimm.remaining47',fromlist=['plan']).plan()['protected_verified_ids']:
    t=Tuition.objects.get(course_id=cid,residency='INTL');source=TuitionSource.objects.get(tuition=t);assert fee_error(t,source) is None,cid
assert Course.objects.filter(university_id='UK010').count()==102
assert Course.objects.filter(pk__in=['C_UK010_62','C_UK010_99'],is_active=True).count()==2
print('Passed: two retirement receipts, active canonicals, original 51 verified-fee guards and online pair preserved. No writes.')
