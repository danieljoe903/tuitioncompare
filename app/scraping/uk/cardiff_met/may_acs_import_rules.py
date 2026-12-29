"""Pure financial and request scope for one reviewed May MSc fee."""
CID='C_UK018_93'
OWNER='cardiff_met_may_acs_v1'
MARKER='        # Cardiff Met May ACS published course fee v1\n'


def after_fee(before):
    return {**before,'tuition_fee':'17600.00','scholarship':'0.00','tuition_deposit':None,
        'currency':'GBP','scholarship_source_id':None}


def scope_error(query):
    residency=query.get('residency','INTL').strip().upper()
    if residency not in {'INTL','EU'}:return 'Select the reviewed international fee scope.'
    scope={'academic_year':'2026/27','comparison_basis':'programme_total','comparison_period':'programme_total',
        'study_period':'programme_total','study_year':'1','intake_year':'2027','start_year':'2027',
        'intake_month':'May','start_month':'May','study_mode':'full_time','delivery':'on_campus',
        'work_placement':'false','campus':'Llandaff Campus','residency':residency,
        'duration_months':'12','duration':'1 Year','currency':'GBP','qualification':'MSc'}
    if query.get('intake_start') or any(any(v.strip().casefold()!=value.casefold() for v in query.getlist(k)) for k,value in scope.items() if k in query):
        return 'Select the reviewed May 2027 one-year full-time MSc course fee (programme total).'
    forbidden={'scholarship','scholarship_amount','discount','eu_scholarship_confirmed','applicant_award_confirmed',
        'tuition_fee','net_tuition','deposit_amount','tuition_deposit'}
    if forbidden & set(query):return 'An applicant award or deposit amount cannot be supplied through comparison filters.'
    if len({c.strip().casefold() for c in query.getlist('applicant_country')})>1:
        return 'Conflicting applicant-country values require review.'
    return None
