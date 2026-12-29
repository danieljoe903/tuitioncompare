"""Current-intake availability is separate from historical fee verification."""
import copy,json,hashlib
from pathlib import Path
from datetime import date,datetime
from zoneinfo import ZoneInfo
from functools import lru_cache
from django.conf import settings
FIELDS=['course_id','official_award','qualification','school','campus','delivery_country','study_mode','duration_months','intake_year','academic_year','comparison_period','fee_basis','currency','amount']
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def today_local():return datetime.now(ZoneInfo('Africa/Lagos')).date()
@lru_cache(maxsize=4)
def _read_plan(path,mtime_ns,size):
    p=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if digest(p)!=DATA_SHA:raise ValueError('BIMM availability assessment changed; refresh assessment and helper together.')
    return p
def plan():
    path=Path(settings.BASE_DIR)/'data/universities/uk/bimm/intake53_availability.json';stat=path.stat()
    return _read_plan(str(path),stat.st_mtime_ns,stat.st_size)

def status_for(cid,spec,today=None):
    today=today or today_local();record=next((r for r in plan()['records'] if r['course_id']==cid),None)
    # BIMM W410 guarded year-one v1
    if record is None:
        from .w410 import CID,availability
        if cid==CID:record=availability()
    # BIMM three advertised routes v1
    if record is None:
        from .documentary2027 import CID as doc_id,availability as doc_availability
        if cid==doc_id:record=doc_availability()
    if record is None:return None
    r=copy.deepcopy(record)
    fingerprint=digest({k:spec.get(k) for k in FIELDS}) if spec else None
    if fingerprint!=r['spec_fingerprint']:
        r.update(status='scope_needs_recheck',eligible_for_current_comparison=False,message='This course scope has changed. Intake availability and matching fees and funding terms are awaiting verification.')
    elif r['eligible_for_current_comparison']:
        if today<date.fromisoformat(r['checked_on']) or today>date.fromisoformat(r['recheck_after']):
            r.update(status='availability_needs_recheck',eligible_for_current_comparison=False,message='Intake availability requires a fresh check. Confirm current application dates with the university.')
        elif today>=date(r['intake_year'],9,1):
            r.update(status='past_intake_not_confirmed_open',eligible_for_current_comparison=False,message='The published intake month has started. New registration is not confirmed open; the next intake requires verification.')
    return r

def apply_results(results,today=None,*,preserve_verified_fees=False):
    from .core import comparison_manifest
    specs=comparison_manifest();out=[]
    for original in results:
        if original.get('university_id')!='UK010':out.append(original);continue
        record=status_for(original.get('course_id'),specs.get(original.get('course_id')),today)
        if record is None:out.append(original);continue
        row=copy.deepcopy(original)
        row.update(registration_status=record['status'],registration_message=record['message'],registration_checked_on=record['checked_on'],registration_recheck_after=record['recheck_after'],registration_source_urls=record['source_urls'],intake_eligible_for_comparison=record['eligible_for_current_comparison'])
        # Scholarship questions are saved elsewhere, not asked on comparison.
        row['eligibility_questions']={'scholarship':[],'deposit':[]}
        if not record['eligible_for_current_comparison']:
            row['historical_fee_verified']=bool(row.get('fee_verified'))
            if preserve_verified_fees and row.get('fee_verified') is True:
                # The fee receipt remains valid for its stated year even when
                # a newer intake's registration status needs a fresh check.
                # Keep the dated fee visible and make the intake caveat clear.
                existing_note = str(row.get('fee_note') or '').strip()
                row.update(
                    fee_available=True,
                    fee_label='Verified fee; intake availability needs recheck',
                    fee_note=(existing_note + ' ' + record['message']).strip(),
                    fee_verification_status='verified_intake_availability_needs_recheck',
                    registration_message=record['message'],
                )
            else:
                row.update(fee_available=False,fee_label='Current intake unavailable',fee_note=record['message'],fee_verification_status='historical_verified_intake_unavailable' if row.get('fee_verified') else row.get('fee_verification_status'),scholarship_info='No current-intake deduction or deposit quotation is displayed. Previous evidence is retained for audit.')
                for key in ['tuition_fee','scholarship','net_tuition','tuition_deposit','scholarship_calculation','deposit_calculation']:row[key]=None
        out.append(row)
    return out

DATA_SHA='6289ce146098ffbf74aa7bf6c2ce66cffaaa185062a41078865d81eef975b897'
