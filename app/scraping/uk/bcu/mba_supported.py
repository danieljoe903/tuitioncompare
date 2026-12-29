"""One owned January MBA scope; no other correction candidate is activated."""
import copy,hashlib,json,re
from datetime import date,timedelta
from decimal import Decimal,InvalidOperation
from pathlib import Path
from django.conf import settings
from . import guarded4 as G,corrections16_preparation as P,january4 as J
OWNER='bcu_corrections16_MBA_v1'
CID='C_UK012_118'
REL='data/universities/uk/bcu/corrections16-resolution'
PLAN_SHA='d176dad6ecd7d1bef0069c934fa8b8b807a79c0a71d00d3a6fd4bd735ba102ff'
_cache=None
_stamp=None
def digest(v):return G.digest(v)
def stamp(root):
    paths=[p for rel in [REL,P.REL] for p in (root/rel).rglob('*') if p.is_file()]
    return tuple((str(p),p.stat().st_mtime_ns,p.stat().st_ctime_ns,p.stat().st_size,p.is_symlink()) for p in sorted(paths))
def review():
    global _cache,_stamp
    root=Path(settings.BASE_DIR);nowstamp=stamp(root)
    if _cache is not None and nowstamp==_stamp:return _cache
    folder=root/REL;blob=(folder/'resolution.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=PLAN_SHA:raise ValueError('Resolution plan changed; re-review code and evidence together.')
    r=json.loads(blob);prior=P.load_plan(root)
    if r['supported_fee_import_ids']!=[CID] or {x['course_id'] for x in r['records']}!={x['course_id'] for x in prior['records']}:raise ValueError('The16-record partition or supported subset changed.')
    if r['mba_proposal']!=next(x for x in prior['records'] if x['course_id']==CID):raise ValueError('MBA differs from the pinned preparation.')
    for k,s in r['sources'].items():
        if s['error']:continue
        for f,h in [('file','sha256'),('text_file','text_sha256')]:
            p=folder/s[f]
            if folder.resolve() not in p.resolve().parents or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=s[h]:raise ValueError('Resolution source changed/missing: '+k)
    s=r['mba_proposal'];key=s['course_source_key']
    course=[r['sources'][k] for k in r['mba_required_source_keys'] if r['sources'][k]['url']==s['final_url']]
    if len(course)!=1:raise ValueError('Missing exact MBA source dependency.')
    P.validate_course(s,(folder/course[0]['file']).read_bytes())
    if any(r['sources'][k]['error'] for k in r['mba_required_source_keys']):raise ValueError('MBA required source unavailable.')
    if stamp(root)!=nowstamp:raise ValueError('Resolution evidence changed while loading.')
    _cache=r;_stamp=nowstamp;return r
def spec():return review()['mba_proposal']
def expected_course():return {k:v for k,v in spec()['after_course'].items() if k not in {'created_at','updated_at'}}
def source_defaults(ev):
    s=spec();o=s['selected_option']
    raw=dict(importer=OWNER,verified=True,course_id=CID,proposal_sha256=digest(s),resolution_sha256=PLAN_SHA,qualification='MBA',amount='20370.00',currency='GBP',academic_year='2026/27',intake_month='January',intake_year=2027,study_mode='full_time',delivery='on_campus',duration_months=15,study_year=1,fee_basis='annual_tuition',comparison_period='annual',continuing_year_fees_guaranteed=False,course_total_verified=False,applicant_award_verified=False,deposit_quote_verified=False,evidence=ev)
    return dict(academic_year='2026/27',source_url=s['final_url'],source_course_code=o['application_form']['hidden_fields']['mcr'],source_course_name=s['course_observation']['heading'],fee_basis='annual_tuition',student_contribution=None,published_total=None,raw_fees=raw)
def evidence_error(ev,today=None):
    now=today or G.today_local()
    try:
        r=review();checked=date.fromisoformat(ev['checked_on']);expiry=date.fromisoformat(ev['expires_on'])
        if ev['proposal_sha256']!=digest(spec()) or ev['resolution_sha256']!=PLAN_SHA or expiry!=checked+timedelta(days=14):return 'MBA evidence binding/expiry changed.'
        if set(ev['sources'])!=set(r['mba_required_source_keys']):return 'MBA source dependencies changed.'
        dates=[]
        for k in r['mba_required_source_keys']:
            src=r['sources'][k];x=ev['sources'][k];d=date.fromisoformat(x['checked_on']);dates.append(d)
            if x['url']!=src['url'] or x['final_url']!=src['final_url'] or not re.fullmatch('[0-9a-f]{64}',x['sha256']):return 'MBA source identity changed.'
            if x['method']=='reviewed_capture_after_http_failure':
                if d.isoformat()!=r['assessment_date'] or x['sha256']!=src['sha256']:return 'MBA fallback changed source/date.'
            elif x['method']!='live_http_validated':return 'Unknown MBA verification method.'
        if checked!=min(dates) or any(d>now for d in dates) or not checked<=now<=expiry:return 'MBA evidence expired/future-dated; refresh sources.'
        if now>=date(2027,1,1):return 'January start month reached; continued admissions not established.'
    except (KeyError,ValueError,TypeError,OSError):return 'MBA evidence invalid or unavailable.'
    return None
def fee_error(t,src,today=None):
    try:
        if str(t.course_id)!=CID or any(getattr(t.course,k)!=v for k,v in expected_course().items()):return 'MBA identity/intake/duration/site scope changed.'
        if t.residency!='INTL' or t.currency!='GBP' or G.money(t.tuition_fee)!='20370.00' or G.money(t.scholarship)!='0.00' or t.tuition_deposit is not None or t.scholarship_source_id is not None or src is None:return 'MBA fee or inherited funding differs from the owned proposal.'
        want=source_defaults({})
        if any(getattr(src,k)!=v for k,v in want.items() if k!='raw_fees'):return 'MBA source scope changed.'
        raw=src.raw_fees
        if not isinstance(raw,dict) or set(raw)!=set(want['raw_fees']) or any(raw.get(k)!=v for k,v in want['raw_fees'].items() if k!='evidence'):return 'MBA fee receipt changed.'
        return evidence_error(raw.get('evidence'),today)
    except (KeyError,ValueError,TypeError,OSError,AttributeError,InvalidOperation):return 'MBA exact fee needs re-review.'
def semantic(v):
    v=copy.deepcopy(v)
    if v.get('source'):v['source']['raw_fees'].pop('evidence',None)
    return v
def state(t,src):
    from app.scraping.uk.birkbeck.retirement_audit import clean
    return clean(dict(course={k:getattr(t.course,k) for k in expected_course()},tuition_fee=G.money(t.tuition_fee),scholarship=G.money(t.scholarship),tuition_deposit=None if t.tuition_deposit is None else G.money(t.tuition_deposit),currency=t.currency,scholarship_source_id=t.scholarship_source_id,source={k:getattr(src,k) for k in source_defaults({})} if src else None))
def wanted(ev):return dict(course=expected_course(),tuition_fee='20370.00',scholarship='0.00',tuition_deposit=None,currency='GBP',scholarship_source_id=None,source=source_defaults(ev))
def normalize_owned(normalized,current,baseline):
    """Called by the original4-route scope validator; accept exactly one owned extension."""
    from app.models import Tuition,TuitionSource
    t=Tuition.objects.select_related('course').get(course_id=CID,residency='INTL');src=TuitionSource.objects.filter(tuition=t).first()
    if src is None:return normalized
    if not isinstance(src.raw_fees,dict) or src.raw_fees.get('importer')!=OWNER:raise ValueError('MBA provenance belongs to another workflow.')
    checked=date.fromisoformat(src.raw_fees['evidence']['checked_on'])
    if checked>G.today_local() or fee_error(t,src,today=checked):raise ValueError('MBA owned receipt/scope changed; refusing overwrite.')
    original=next(c for c in baseline['courses'] if c['course_id']==CID)
    actual=next(c for c in current['courses'] if c['course_id']==CID)
    if original['created_at']!=actual['created_at']:raise ValueError('MBA creation history changed.')
    normalized=copy.deepcopy(normalized)
    normalized['courses']=[copy.deepcopy(original) if c['course_id']==CID else c for c in normalized['courses']]
    old=next(x for x in baseline['tuitions'] if x['id']==t.pk and x['course_id']==CID and x['residency']=='INTL')
    normalized['tuitions']=[copy.deepcopy(old) if x['id']==t.pk else x for x in normalized['tuitions']]
    normalized['sources']=[x for x in normalized['sources'] if x['tuition_id']!=t.pk]
    original_state=dict(course={k:v for k,v in original.items() if k not in {'created_at','updated_at'}},tuition_fee=G.money(old['tuition_fee']),scholarship=G.money(old['scholarship']),tuition_deposit=None if old['tuition_deposit'] is None else G.money(old['tuition_deposit']),currency=old['currency'],scholarship_source_id=old['scholarship_source_id'],source=None)
    kept=[];audited=False
    for x in normalized['tuition_update_audits']:
        owned=x['course_identifier']==CID and x['residency']=='INTL' and x.get('tuition_id')==t.pk and x.get('after',{}).get('source',{}).get('raw_fees',{}).get('importer')==OWNER
        if owned:
            if semantic(x['after'])!=semantic(wanted({})):raise ValueError('MBA owned audit changed.')
            if semantic(x['before']) not in [original_state,semantic(wanted({}))]:raise ValueError('MBA recovery history changed.')
            audited=True
        else:kept.append(x)
    if not audited:raise ValueError('MBA audit history missing.')
    normalized['tuition_update_audits']=kept;return normalized
def saved_answers(request):
    root=getattr(request,'session',{}).get('scholarship_eligibility',{});uni=root.get('UK012',{}) if isinstance(root,dict) else {};e=uni.get(CID,{}) if isinstance(uni,dict) else {}
    scope=dict(academic_year='2026/27',currency='GBP',study_mode='full_time',delivery='on_campus',intake_year=2027,intake_month='January',comparison_period='annual',study_year=1,qualification='MBA',duration_months=15)
    return e['answers'] if isinstance(e,dict) and all(e.get(k)==v for k,v in scope.items()) and isinstance(e.get('answers'),dict) else {}
def selection_error(request,a,today=None):
    now=today or G.today_local();expected=dict(academic_year='2026/27',intake_year='2027',start_year='2027',intake_month='January',start_month='January',study_mode='full_time',delivery='on_campus',study_year='1',comparison_basis='annual',qualification='MBA',duration_months='15',duration='15 Months',work_placement='false',campus=spec()['before_course']['location'])
    for k,v in expected.items():
        if k in request.GET and request.GET[k].strip().casefold()!=v.casefold():return 'Select the exact MBA '+k.replace('_',' ')+': '+v+'.'
    if not G.fresh(a,'application_scope',now):return 'Confirm current applicant domicile and exact MBA application scope on the Scholarship page.'
    group=G.deadline_group(a)
    if group is None:return 'Confirm applicant deadline category; no default4December date.'
    if group=='Sri_Lanka':return 'Published Sri Lanka application restriction.'
    last=date.fromisoformat(review()['january_application_windows'][group]['applications_close'])
    if now>last:return 'MBA deadline passed for this applicant category.'
    if now==last:return 'Deadline today: confirm cut-off time and capacity.'
    return None
def comparison_result(course,request,unavailable,*,public_catalogue=False):
    try:
        from app.models import TuitionSource
        ts=[t for t in course.tuitions.all() if t.residency=='INTL']
        if str(course.pk)!=CID or len(ts)!=1:return unavailable('MBA unique exact international fee scope required.')
        t=ts[0]
        try:src=t.source_metadata
        except TuitionSource.DoesNotExist:src=None
        evidence_checked_on = None
        if public_catalogue and src and isinstance(src.raw_fees, dict):
            evidence_checked_on = src.raw_fees.get('evidence', {}).get('checked_on')
        checked_date = date.fromisoformat(evidence_checked_on) if evidence_checked_on else None
        reason=fee_error(t,src,today=checked_date)
        if reason:return unavailable(reason)
        if public_catalogue:
            gross=Decimal('20370.00');row=unavailable('')
            note='Verified 2026/27 entry-year tuition for the standard 15-month full-time January MBA. Application availability and personal offer status need confirmation; no award or deposit is inferred.'
            row.update(fee_available=True,fee_verified=True,fee_verification_status='verified',fee_label='Annual entry-year international tuition',fee_note=note,academic_year='2026/27',currency='GBP',source_fee_category='International',fee_source_url=spec()['final_url'],tuition_fee=float(gross),scholarship=0.0,net_tuition=float(gross),tuition_deposit=None,deposit_calculation=dict(available=False,amount=None,deadline=None,note='Confirm any deposit amount and deadline in the individual offer.'),scholarship_calculation=dict(gross=float(gross),discount=0.0,net=float(gross),eligibility_location='scholarship_page',notes=['No applicant-specific award was confirmed; no deduction was made.']),scholarship_info='No applicant-specific award confirmed. Visit the scholarship page for eligibility and confirmation.',eligibility_questions={'scholarship':[],'deposit':[]},fee_basis='annual_tuition',comparison_period='annual',fee_study_year=1,study_mode='full_time',delivery='on_campus',delivery_country='UK',intake_year=2027,intake_month='January',duration_months=15,qualification='MBA',intake_status='application_availability_needs_recheck',evidence_expires_on=src.raw_fees['evidence']['expires_on'])
            return row
        a=saved_answers(request);reason=selection_error(request,a)
        if reason:return unavailable(reason)
        s={'amount':'20370.00'};gross=Decimal('20370');discount=G.award(s,a);dep=G.deposit(s,a,G.deadline_group(a));ev=src.raw_fees['evidence'];row=unavailable('')
        row.update(fee_available=True,fee_verified=True,fee_verification_status='verified',fee_label='Annual entry-year international tuition',fee_note='2026/27 entry-year annual fee for the standard15month January2027 MBA. Whole-programme total and later-year fees are not verified.',academic_year='2026/27',currency='GBP',source_fee_category='International',fee_source_url=spec()['final_url'],tuition_fee=float(gross),scholarship=float(discount),net_tuition=float(gross-discount),tuition_deposit=dep['amount'],deposit_calculation=dep,scholarship_calculation=dict(gross=float(gross),discount=float(discount),net=float(gross-discount),applied=[dict(id=a['award_key'],amount=float(discount))] if discount else [],eligibility_location='scholarship_page',notes=['One confirmed tuition award; no stacking.' if discount else 'Scholarship applicability and applicant award awaiting confirmation.']),scholarship_info='Confirmed applicant award deducted.' if discount else 'Scholarship applicability awaiting confirmation.',eligibility_questions={'scholarship':[],'deposit':[]},fee_basis='annual_tuition',comparison_period='annual',fee_study_year=1,study_mode='full_time',delivery='on_campus',delivery_country='UK',intake_year=2027,intake_month='January',duration_months=15,qualification='MBA',intake_status='applications_advertised_for_confirmed_domicile_category',application_deadline=review()['january_application_windows'][G.deadline_group(a)]['applications_close'],intake_assessed_on=ev['checked_on'],evidence_expires_on=ev['expires_on'],eligible_for_current_comparison=True)
        return row
    except (OSError,KeyError,ValueError,TypeError,AttributeError,InvalidOperation):return unavailable('MBA exact scope/evidence needs review; monetary quotes withheld.')
