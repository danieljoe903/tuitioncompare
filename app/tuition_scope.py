"""Explicit comparison periods, intake dates and duration bounds.

Academic fee year is source evidence, never inferred from intake calendar year.
Annual fees are never multiplied or divided to invent programme prices.
"""
from datetime import date
from decimal import Decimal,InvalidOperation
import re
BASES={'annual_tuition':'annual','tuition_year_1':'first_year','total_programme':'total_programme'}
def money(value):
    try:amount=Decimal(str(value))
    except (InvalidOperation,TypeError,ValueError) as exc:raise ValueError('Invalid money amount.') from exc
    try:
        valid=amount.is_finite() and amount>=0 and amount==amount.quantize(Decimal('.01'))
    except InvalidOperation:valid=False
    if not valid:raise ValueError('Money must be finite, non-negative and at most two decimal places.')
    return amount

def validate_scope(scope):
    if not isinstance(scope,dict):raise ValueError('Structured comparison scope required.')
    required={'academic_year','currency','fee_status','fee_basis','comparison_period','study_year','study_mode','delivery_mode','intake_date','duration_min_months','duration_max_months'}
    if not required.issubset(scope):raise ValueError('Incomplete comparison scope.')
    if not all(isinstance(scope[k],str) for k in ['academic_year','currency','fee_status','fee_basis','comparison_period','study_mode','delivery_mode','intake_date']):raise ValueError('Scope labels and intake date must be strings.')
    year=scope['academic_year']
    if not isinstance(year,str) or not re.fullmatch(r'20\d{2}/\d{2}',year) or int(year[-2:])!=(int(year[:4])+1)%100:raise ValueError('Invalid source academic year.')
    if scope['fee_basis'] not in BASES or scope['comparison_period']!=BASES[scope['fee_basis']]:raise ValueError('Fee basis and comparison period do not match.')
    if scope['currency'] not in {'GBP','EUR','USD'} or scope['fee_status'] not in {'INTL','EU','HOME'}:raise ValueError('Explicit supported currency and residency required.')
    if type(scope['study_year']) is not int or scope['study_year']<1:raise ValueError('Positive integer study year required.')
    if scope['fee_basis']=='tuition_year_1' and scope['study_year']!=1:raise ValueError('First-year fee cannot price a later study year.')
    if scope['study_mode'] not in {'full_time','part_time'} or scope['delivery_mode'] not in {'campus','distance_learning','low_residency','blended'}:raise ValueError('Explicit study and delivery modes required.')
    try:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',scope['intake_date']):raise ValueError()
        start=date.fromisoformat(scope['intake_date'])
    except (ValueError,TypeError) as exc:raise ValueError('Exact ISO intake date required.') from exc
    lo,hi=scope['duration_min_months'],scope['duration_max_months']
    if type(lo) is not int or type(hi) is not int or not 0<lo<=hi:raise ValueError('Verified positive duration bounds in months required.')
    return {**scope,'intake_month':start.strftime('%B'),'intake_year':start.year,'duration_is_range':lo!=hi}

def metadata(scope,published_duration=''):
    s=validate_scope(scope)
    return {'academic_year':s['academic_year'],'fee_basis':s['fee_basis'],'comparison_period':s['comparison_period'],'fee_label':{'annual':'Annual tuition fee','first_year':'First-year tuition fee','total_programme':'Total programme tuition fee'}[s['comparison_period']],'study_mode':s['study_mode'],'delivery_mode':s['delivery_mode'],'intake_date':s['intake_date'],'intake_month':s['intake_month'],'intake_year':s['intake_year'],'duration_verified':True,'duration_min_months':s['duration_min_months'],'duration_max_months':s['duration_max_months'],'duration_is_range':s['duration_is_range'],'published_duration':published_duration,'comparison_scope':s}

def confirmed_net(gross,award,fee_scope,award_scope):
    """Apply a confirmed award only to the exact documented comparison period."""
    fee=money(gross);deduction=money(award);validate_scope(fee_scope);validate_scope(award_scope)
    keys=['academic_year','currency','fee_basis','comparison_period','study_year','study_mode','delivery_mode','intake_date']
    if not isinstance(award_scope,dict) or any(award_scope.get(k)!=fee_scope.get(k) for k in keys):raise ValueError('Scholarship scope differs from the priced fee period or route.')
    if deduction>fee:raise ValueError('Confirmed tuition reduction exceeds the verified fee.')
    return {'tuition':fee,'scholarship':deduction,'net':fee-deduction}
