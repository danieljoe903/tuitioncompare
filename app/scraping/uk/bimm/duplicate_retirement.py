"""Only the two reviewed BIMM duplicate retirements; no deletion or fee approval."""
import copy
from . import detail_corrections as D
OWNER='bimm_duplicate_retirement_v1'
KEY='bimm_duplicate_retirement'
PAIRS=(('C_UK010_46','C_UK010_53'),('C_UK010_50','C_UK010_52'))
def read_retirement(course,source):
    if source is None or not isinstance(source.raw_fees,dict) or course.is_active:return None
    value=source.raw_fees.get(KEY)
    if not isinstance(value,dict) or value.get('owner')!=OWNER:return None
    pair=next((p for p in PAIRS if p[1]==course.pk),None)
    if pair is None or value.get('canonical_course_id')!=pair[0] or value.get('retired_course_id')!=pair[1] or value.get('fee_verified') is not False:return None
    spec=next(s for s in D.plan()['items'] if s['course_id']==course.pk)
    if value.get('original_expected_course')!=D.expected(spec) or value.get('proposal_sha256')!=D.digest(spec):return None
    # Validate the existing correction receipt against its original active scope.
    active=copy.copy(course);active.is_active=True
    if D.read_review(active,source) is None:return None
    return value

def marker(spec,canonical,when):return {'owner':OWNER,'canonical_course_id':canonical,'retired_course_id':spec['course_id'],'proposal_sha256':D.digest(spec),'original_expected_course':D.expected(spec),'retired_at':when,'fee_verified':False,'reason':'Duplicate of the same reviewed award, campus, mode and intake. Marked inactive; tuition/source/audit records retained and no references repointed.'}
