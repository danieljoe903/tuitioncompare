"""Pure final inventory projection, retaining all earlier documentary reasons."""
import copy
from collections import Counter
UID='UK012'
OWNED=frozenset({'C_UK012_116','C_UK012_119','C_UK012_123','C_UK012_124','C_UK012_118'})
def indexed(rows,name,count):
    out={x['course_id']:x for x in rows}
    if len(rows)!=count or len(out)!=count:raise ValueError('Wrong/duplicate '+name+' partition.')
    return out
def pending_records(initial,sep,remaining,preparation,resolution,plan,courses):
    old=indexed(initial['records'],'initial184',184);ss=indexed(sep['records'],'September71',71);rr=indexed(remaining['records'],'remaining109',109);pp=indexed(preparation['records'],'preparation16',16);res=indexed(resolution['records'],'resolution16',16);current=indexed(courses,'current184',184)
    canonical=set(plan['canonical_ids']);retired=set(plan['proposed_retire_ids']);january=OWNED-{'C_UK012_118'}
    if len(canonical)!=3 or len(retired)!=3 or canonical&retired or set(ss)&set(rr) or set(ss)|set(rr)|january!=set(old):raise ValueError('Original review partitions overlap or omit IDs.')
    if set(pp)!=set(res) or 'C_UK012_118' not in res or not set(res)<=set(rr):raise ValueError('Correction resolution partition changed.')
    if {cid for cid,c in current.items() if not c['is_active']}!=retired or not OWNED<=set(current):raise ValueError('Expected exact three retired aliases and all five retained scopes.')
    pending=set(current)-OWNED-retired;result=[]
    for cid in sorted(pending):
        item=dict(course_id=cid,stored_title=current[cid]['title'],current_course=copy.deepcopy(current[cid]),initial_assessment=copy.deepcopy(old[cid]),fee_verified=False,quote_authorized=False,scholarship_deduction_approved=False,numeric_deposit_quote_approved=False)
        if cid in ss:
            x=ss[cid];group=x['application_status'];reasons=['The exact September 2027 international applicant window is unconfirmed; the captured key-dates page says dates will be published in February 2027.']
            if x['documentary_fee_status']!='exact_annual_fee_observed':reasons.append('The exact international fee remains TBC; no other course/option fee may substitute.')
            if 'register_interest' in group:reasons.append('Register-interest is not evidence that applications are open.')
            if 'ucas' in group:reasons.append('A UCAS link/equal-consideration date does not establish the individual international window.')
            reasons+=list(x.get('notes',[]))
            item.update(review_partition='september71',group=group,reason=' '.join(reasons),next_action='Confirm the exact international application window and applicant restrictions, refresh the course/intake fee and applicable funding evidence, then prepare a separately guarded import.',documentary_fee_observation=copy.deepcopy(x),candidate_explicit_international_unavailability=False)
        else:
            x=rr[cid];item.update(review_partition='remaining109',original_remaining109_assessment=copy.deepcopy(x),group=x['assessment'],reason=x['reason'],next_action=x['next_action'],candidate_explicit_international_unavailability=x['candidate_explicit_international_unavailability'],candidate_banner_panel_conflict=x['candidate_banner_panel_conflict'])
            if cid in res:
                latest=res[cid];item.update(group='correction_candidate_still_held',reason=' '.join(latest['remaining_holds']),next_action='Resolve these remaining holds, confirm exact intake/applicant scope and refresh fee/funding evidence before a separately guarded correction. No correction is activated by this handoff.',correction_preparation=copy.deepcopy(pp[cid]),latest_mapping_resolution=copy.deepcopy(latest))
            elif cid in canonical:
                item.update(group='canonical_mres_international_route_and_fee_hold',reason='Canonical MRes identity retained following the owned retirement. The captured exact subject pages explicitly state international unavailability; the original stored intake is past and no current international fee/route is approved.',next_action='Obtain official exact-intake international admissions, supervision/duration and fee clarification; retain the canonical row quote-free. Confirm a broad internal subject classification separately where its link was cleared.',owned_duplicate_resolution=copy.deepcopy(next(p for p in plan['records'] if p['canonical_course_id']==cid)))
        result.append(item)
    if len(result)!=176 or Counter(x['review_partition'] for x in result)!={'september71':71,'remaining109':105}:raise ValueError('Expected 71 September +105 other active pending records.')
    return result

def summary(courses,verified,effective,pending):
    active=sum(c['is_active'] for c in courses);inactive=len(courses)-active
    if len(courses)!=184 or active!=181 or inactive!=3 or len(verified)!=5 or len(pending)!=176:raise ValueError('Expected final 184 /181 /3 /5 /176 partition.')
    return dict(total_course_records=184,active_courses=181,inactive_courses=3,retired_duplicate_courses=3,verified_international_fees=5,outstanding_active_fee_reviews=176,all_fee_unverified_records=179,eligible_for_current_comparison_without_applicant_confirmation=sum(x['eligible_for_current_comparison'] for x in effective),verified_needs_applicant_confirmation_or_recheck=sum(not x['eligible_for_current_comparison'] for x in effective),active_records_with_candidate_international_unavailability=sum(x.get('candidate_explicit_international_unavailability',False) for x in pending),active_records_with_candidate_banner_panel_conflict=sum(x.get('candidate_banner_panel_conflict',False) for x in pending),restriction_classifications_applied_by_handoff=0,verified_fee_years=dict(Counter(x['academic_year'] for x in verified)),verified_fee_bases=dict(Counter(x['fee_basis'] for x in verified)),verified_study_modes={'full_time':5},verified_delivery={'on_campus':5},confirmed_applicant_awards_inferred=0,numeric_deposit_quotes_inferred=0,database_changes=False,status='reviewed_with_outstanding_cases')
