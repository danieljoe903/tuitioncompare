"""Read-only correction/restriction guards; run through manage.py shell."""
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.bimm.core import comparison_manifest,fee_error
from app.scraping.uk.bimm.detail_corrections import plan,read_review,KEY,duplicate_audit
p=plan();verified=0;applied=0;restricted=0
for cid in __import__('app.scraping.uk.bimm.remaining47',fromlist=['plan']).plan()['protected_verified_ids']:
    rows=list(Tuition.objects.filter(course_id=cid,residency='INTL'));assert len(rows)==1,cid
    source=TuitionSource.objects.filter(tuition=rows[0]).first();assert fee_error(rows[0],source) is None,cid
    verified+=1
for s in p['items']:
    c=Course.objects.get(pk=s['course_id']);rows=list(Tuition.objects.filter(course=c,residency='INTL'));assert len(rows)==1,c.pk
    source=TuitionSource.objects.filter(tuition=rows[0]).first();value=read_review(c,source)
    if source and KEY in source.raw_fees:assert value is not None,c.pk+': correction metadata drift'
    assert fee_error(rows[0],source) is not None,c.pk+': correction must not approve a fee'
    if value:
        applied+=1;assert source.raw_fees.get('verified') is False,c.pk
        restricted+=int(value['details'].get('international_admissions')=='not_accepted')
        print('PASS',c.pk,'course/restriction metadata; fee remains unverified.')
    else:print('RETAINED',c.pk,'correction not applied; inspect its source-blocker report.')
audit=duplicate_audit({c.pk:c for c in Course.objects.filter(university_id='UK010')});assert len(audit)==3 and all(not a['retirement_applied'] and not a['references_repointed'] for a in audit)
assert verified==51
print('Passed: 51 verified fee guards; applied correction metadata:',applied,'of 9; scoped restrictions:',restricted,'of 3; three duplicate relationship audits. No writes or real applicant awards verified.')
