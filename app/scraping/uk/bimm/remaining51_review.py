"""Pure, read-only inventory assessment for the remaining 51 BIMM records."""
import hashlib,json
FIELDS=('title','level','is_active','course_url','start_month','start_year','intake_months','duration','location','work_placement','ucas_cao_code')
def assess(review,courses,verified_ids):
    rows={x['course_id']:x for x in courses}
    if len(rows)!=len(courses) or len(rows)!=102:raise ValueError('Expected exactly 102 unique BIMM records.')
    expected={x['course_id'] for x in review['items']};protected=set(review['protected_verified_ids']);verified=set(verified_ids)
    if len(expected)!=51 or len(protected)!=51 or expected&protected or expected|protected!=set(rows):raise ValueError('Reviewed BIMM inventory differs; refresh review before continuing.')
    if verified!=protected:raise ValueError('Verified-fee guards differ from the confirmed 51; inspect reconciliation before continuing.')
    original={x['course_id']:x for x in review['pending_snapshot']};drift=[]
    for cid in sorted(expected):
        changed={k:{'reviewed':original[cid].get(k),'current':rows[cid].get(k)} for k in FIELDS if original[cid].get(k)!=rows[cid].get(k)}
        if changed:drift.append({'course_id':cid,'fields':changed})
    return {'university_id':'UK010','status':'in_progress','total_course_records':102,'verified_international_fees':51,'outstanding_active_fee_reviews':51,'reviewed_remaining_records':51,'existing_verified_guards_passed':51,'pending_snapshot_drift':drift,'detail_correction_candidate_records':len([x for x in review['items'] if 'detail_correction_proposal' in x]),'published_international_restriction_records':len([x for x in review['items'] if 'admissions_followup' in x]),'new_fee_proposals':0,'database_changes':False,'combined_register_changed':False,'source_check_scope':review['source_check_scope'],'duplicate_pairs':review['duplicate_pairs'],'items':review['items']}
