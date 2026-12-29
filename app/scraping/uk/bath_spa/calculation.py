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
    from app.scraping.uk.bath_spa.corrected import manifest as corrected_manifest
    from app.scraping.uk.bath_spa.product import manifest as product_manifest
    return {**manifest(),**remaining_manifest(),**corrected_manifest(),**product_manifest()}
def fee_error(tuition,source):
    from app.scraping.uk.bath_spa import product
    if tuition.course.course_id in product.manifest():return product.fee_error(tuition,source)
    from app.scraping.uk.bath_spa import routes
    if tuition.course.course_id in routes.manifest():return routes.fee_error(tuition,source)
    from app.scraping.uk.bath_spa import corrected
    if tuition.course.course_id in corrected.manifest():return corrected.fee_error(tuition,source)
    from app.scraping.uk.bath_spa import study_scopes
    if tuition.course.course_id in study_scopes.manifest():return study_scopes.fee_error(tuition,source)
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
def comparison_manifest():
    from app.scraping.uk.bath_spa.study_scopes import manifest as study_manifest
    from app.scraping.uk.bath_spa.routes import manifest as routes_manifest
    return {**all_manifest(),**study_manifest(),**routes_manifest()}
def fee_metadata(source,raw):
    from app.scraping.uk.bath_spa.study_scopes import metadata
    spec=comparison_manifest().get(raw.get('course_id'))
    if spec is None:return {}
    from app.scraping.uk.bath_spa import routes
    if raw.get('course_id') in routes.manifest():return routes.metadata(source,raw,spec)
    return metadata(source,raw,spec)
# Bath Spa confirmed policy scopes v1
from app.scraping.uk.bath_spa.policies import saved_profile as _legacy_profile,calculate as _legacy_calculate,deposit as _legacy_deposit

def saved_profile(request,course_id,academic_year):
    from app.scraping.uk.bath_spa import study_scopes
    return (study_scopes.saved_profile if course_id in study_scopes.manifest() else _legacy_profile)(request,course_id,academic_year)
def calculate(tuition,awards,profile,*,academic_year,study_year,allow_unverified_legacy=False):
    from app.scraping.uk.bath_spa import study_scopes
    from app.scraping.uk.bath_spa import routes
    if tuition.course.course_id in routes.manifest():return routes.calculate(tuition,awards,profile,academic_year=academic_year,study_year=study_year)
    fn=study_scopes.calculate if tuition.course.course_id in study_scopes.manifest() else _legacy_calculate
    return fn(tuition,awards,profile,academic_year=academic_year,study_year=study_year,allow_unverified_legacy=False)
def deposit(*,tuition,academic_year):
    from app.scraping.uk.bath_spa import routes
    if tuition.course.course_id in routes.manifest():return routes.deposit(tuition=tuition,academic_year=academic_year)
    from app.scraping.uk.bath_spa import study_scopes
    return (study_scopes.deposit if tuition.course.course_id in study_scopes.manifest() else _legacy_deposit)(tuition=tuition,academic_year=academic_year)

def scholarship_message(course_id,discount):
    from app.scraping.uk.bath_spa import study_scopes as S
    if course_id in {'C_UK009_60','C_UK009_45'}:return 'No tuition scholarship is currently verified for this exact restricted/online route. No legacy deduction applied.'
    if course_id==S.LONDON:return 'Confirmed GBP 4,000 London MBA tuition waiver deducted.' if discount>0 else 'London MBA waiver requires exact saved offer, intake and tuition-waiver confirmation. Visit the scholarship page.'
    if course_id==S.ONLINE:return 'No tuition award is currently verified for this part-time online route. Check scholarship-page eligibility; no legacy deduction applied.'
    return 'Confirmed Bath Spa first-year IRO tuition reduction deducted.' if discount>0 else 'Bath Spa IRO eligibility and exact first-year tuition-reduction confirmation required. Visit the scholarship page.'
