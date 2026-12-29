"""Offline aggregation checks; no Django database required."""
import importlib.util
from pathlib import Path
root=Path(__file__).resolve().parents[4]
p=root/'app/scraping/uk/bangor/review_reconciliation.py'
spec=importlib.util.spec_from_file_location('review_reconciliation',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert m.classify(active=False,tuition_count=1,guard_error=None)=='inactive'
assert m.classify(active=True,tuition_count=1,guard_error='restricted',restricted=True)=='international_restricted'
assert m.classify(active=True,tuition_count=0,guard_error=None)=='review_required'
assert m.classify(active=True,tuition_count=1,guard_error=None,guard_exception='error')=='review_required'
assert m.classify(active=True,tuition_count=1,guard_error=None)=='verified_fee'
rows=[]
for state,count in [('verified_fee',17),('international_restricted',1),('review_required',61),('inactive',1)]:
 for i in range(count):rows.append(dict(status=state,is_active=state!='inactive',review_category='pending',academic_year='2026/27',fee_basis='annual_tuition',conditional_award_scope=state=='verified_fee',offer_letter_deposit_scope=state=='verified_fee',duration_followup=None))
s=m.summarize(rows)
assert s['total_course_records']==80 and s['active_courses']==79 and s['outstanding_active_fee_reviews']==61
assert s['verified_international_fees']==17 and s['international_restricted_courses']==1 and s['confirmed_applicant_awards_inferred']==0
assert len([v for v in m.REVIEW_REASONS.values() if v['category']=='undergraduate_2027_fee_pending'])==15
assert 'C_UK008_48' not in [k for k,v in m.REVIEW_REASONS.items() if v.get('category')=='undergraduate_2027_fee_pending']
print('PASS: mutually exclusive inventory states, missing/ambiguous fee guards, 80-record synthetic aggregation, 15 UG follow-ups retained. No database writes.')
