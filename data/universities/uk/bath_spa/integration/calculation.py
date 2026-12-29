"""Bath Spa exact reviewed annual fees; legacy awards/deposits withheld."""
import json
from decimal import Decimal,InvalidOperation
from functools import lru_cache
from pathlib import Path
from app.scraping.uk.bath_spa.evidence import OWNER,digest
@lru_cache(maxsize=1)
def manifest():
    from django.conf import settings
    plan=json.loads((Path(settings.BASE_DIR)/'data/universities/uk/bath_spa/bulk_fee_plan.json').read_text(encoding='utf-8'))
    return {s['course_id']:s for s in plan['proposals']}
def all_manifest():
    from app.scraping.uk.bath_spa.remaining import manifest as remaining_manifest
    return {**manifest(),**remaining_manifest()}
def fee_error(tuition,source):
    from app.scraping.uk.bath_spa.remaining import manifest as remaining_manifest,fee_error as remaining_error
    if tuition.course.course_id in remaining_manifest():return remaining_error(tuition,source)
    c=tuition.course;spec=manifest().get(c.course_id)
    if spec is None:return 'Bath Spa exact award, route, intake or fee awaits review. No legacy amounts are verified.'
    r=source.raw_fees if source and isinstance(source.raw_fees,dict) else {}
    try:valid=Decimal(str(tuition.tuition_fee)).is_finite() and Decimal(str(tuition.tuition_fee))==Decimal(spec['amount']) and Decimal(str(tuition.scholarship))==0
    except (InvalidOperation,ValueError,TypeError):valid=False
    if not (valid and c.is_active and c.title==spec['expected_title'] and c.level==spec['expected_level'] and c.work_placement is False and all(getattr(c,k,None)==v for k,v in spec['course_changes'].items()) and tuition.residency=='INTL' and tuition.currency=='GBP' and tuition.scholarship_source_id is None and source and source.source_url==spec['course_url'] and source.academic_year=='2027/28' and source.fee_basis=='annual_tuition' and r.get('importer')==OWNER and r.get('verified') is True and r.get('proposal_sha256')==digest(spec) and r.get('fee_amount')==spec['amount'] and r.get('study_mode')=='full_time'):
        return 'Bath Spa stored course, intake, fee or provenance differs from reviewed evidence.'
    return None
def fee_metadata(source,raw):
    spec=all_manifest().get(raw.get('course_id'),{})
    return dict(fee_label='Annual tuition fee',academic_year='2027/28',fee_basis='annual_tuition',comparison_period='annual',duration_verified=True,published_duration=spec.get('published_duration',''),fee_note='Exact course-page annual international full-time fee for September 2027. Programme-specific application option establishes intake. Placement, foundation, top-up and other modes require separate review. MArch is two years; the annual amount is not the total programme cost. The reviewed IRO deduction needs exact first-year university confirmation and saved eligibility. Deposit requirement remains individual; legacy amounts are not applied.')
# Bath Spa confirmed policy scopes v1
from app.scraping.uk.bath_spa.policies import saved_profile,calculate,deposit
