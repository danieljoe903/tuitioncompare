"""Server-only signed verification contract for the future Scholarship page.
No endpoint is provided. Never sign unreviewed request/session answers as evidence.
"""
from django.core import signing
from app.scraping.uk.brunel import guarded10_preparation as E
from app.scraping.uk.brunel import scholarship10 as Calculator
SALT='tuitioncompare.brunel10.verified-applicant.v1'
def applicant_binding(request):
    user=getattr(request,'user',None)
    if user is not None and getattr(user,'is_authenticated',False) and user.pk is not None:return 'user:'+str(user.pk)
    key=getattr(getattr(request,'session',None),'session_key',None)
    return 'session:'+key if key else None

def receipt_binding(tuition,source):return dict(tuition_id=tuition.pk,source_id=source.pk,receipt_sha256=E.E.digest(source.raw_fees))
def seal_verified_assessment(plan,row,tuition,source,*,applicant,scheme,profile,verification_reference,confirmation=None):
    E.require(bool(applicant) and bool(verification_reference),'Verified applicant binding/reference required.')
    E.require(profile.get('course_id')==row['course_id'],'Wrong applicant course.')
    # This is an internal helper for a trusted server-side evidence-review workflow,
    # not a mechanism for users to self-confirm an award.
    return signing.dumps(dict(owner='brunel10_verified_assessment_v1',applicant=applicant,course_id=row['course_id'],plan_sha256=E.PLAN_SHA,receipt=receipt_binding(tuition,source),scheme=scheme,profile=profile,confirmation=confirmation,verification_reference=verification_reference),salt=SALT,compress=True)

def calculation(plan,row,tuition,source,request,today):
    try:
        session=getattr(request,'session',{});entry=session.get('scholarship_eligibility',{}).get('UK015',{}).get(row['course_id'],{})
        token=entry.get('brunel10_verified_award_token');binding=applicant_binding(request)
        if not token or not binding:return None
        payload=signing.loads(token,salt=SALT,max_age=7*86400)
        if not all([payload.get('owner')=='brunel10_verified_assessment_v1',payload.get('applicant')==binding,payload.get('course_id')==row['course_id'],payload.get('plan_sha256')==E.PLAN_SHA,payload.get('receipt')==receipt_binding(tuition,source),bool(payload.get('verification_reference'))]):return None
        return Calculator.assess(plan,row['course_id'],payload['scheme'],payload['profile'],today,payload.get('confirmation'))
    except (signing.BadSignature,KeyError,TypeError,ValueError,AttributeError):return None
