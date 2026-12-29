"""Add UK011 branches atomically; preserve prior universities and local newline style."""
import argparse,ast,os
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
MARKER='# Birkbeck guarded taught65 comparison v1'
def patch(original):
    s=original.replace('\r\n','\n')
    required=['birkbeck_fee_error(tuition, source)','birkbeck_calculate if birkbeck else','birkbeck_selection_error(request, course.course_id)','metadata.update(birkbeck_metadata(source, raw))','birkbeck_deposit(tuition=tuition']
    if MARKER in s:
        if s.count(MARKER)!=1 or any(x not in s for x in required):raise ValueError('Incomplete Birkbeck integration; no overwrite.')
        ast.parse(s);return original
    for marker in ['# BIMM guarded bulk comparison v1','# BIMM current-intake availability v1']:
        if marker not in s:raise ValueError('Expected existing reviewed BIMM integration before Birkbeck: '+marker)
    def rep(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError('Expected exactly one Birkbeck connector anchor: '+repr(a[:100]))
        s=s.replace(a,b,1)
    rep('def compare_tuition(request):','def compare_tuition(request):\n    '+MARKER+'\n    from app.scraping.uk.birkbeck.core import fee_error as birkbeck_fee_error, selection_error as birkbeck_selection_error\n    from app.scraping.uk.birkbeck.calculation import (calculate as birkbeck_calculate, deposit as birkbeck_deposit, saved_profile as birkbeck_profile, metadata as birkbeck_metadata)')
    rep('    def reviewed_fee_error(tuition, source):','    def reviewed_fee_error(tuition, source):\n        if str(tuition.course.university_id) == "UK011":\n            return birkbeck_fee_error(tuition, source)')
    rep('        bangor = country == "UK" and university_id == "UK008"','        bangor = country == "UK" and university_id == "UK008"\n        birkbeck = country == "UK" and university_id == "UK011"')
    rep('        if aub and source is not None:', '        if birkbeck:\n            reason = birkbeck_selection_error(request, course.course_id)\n            if reason:\n                results.append(unavailable(reason))\n                continue\n\n        if aub and source is not None:')
    rep('        if aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa or bimm:', '        if aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa or bimm or birkbeck:')
    rep('        metadata = {} if (arden or aub or aup or aston or bangor or bath_spa or bimm) else dict(fee_metadata(tuition) or {})','        metadata = {} if (arden or aub or aup or aston or bangor or bath_spa or bimm or birkbeck) else dict(fee_metadata(tuition) or {})')
    rep('            metadata.update(bimm_metadata(source, raw))','            metadata.update(bimm_metadata(source, raw))\n        if birkbeck:\n            metadata.update(birkbeck_metadata(source, raw))')
    rep('            course_profile.update(bimm_profile(request, course.course_id, academic_year))','            course_profile.update(bimm_profile(request, course.course_id, academic_year))\n        if birkbeck:\n            course_profile.update(birkbeck_profile(request, course.course_id, academic_year))')
    rep('calculation = (bimm_calculate if bimm else','calculation = (birkbeck_calculate if birkbeck else bimm_calculate if bimm else')
    rep('"UK007", "UK008", "UK009", "UK010"}','"UK007", "UK008", "UK009", "UK010", "UK011"}')
    rep('        elif bimm:\n            deposit_calculation = bimm_deposit(tuition=tuition, academic_year=academic_year, profile=course_profile)','        elif birkbeck:\n            deposit_calculation = birkbeck_deposit(tuition=tuition, academic_year=academic_year, profile=course_profile)\n\n        elif bimm:\n            deposit_calculation = bimm_deposit(tuition=tuition, academic_year=academic_year, profile=course_profile)')
    rep('        verified_fee = abertay or aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa or bimm','        if birkbeck:\n            eligibility_questions = {"scholarship": [], "deposit": []}\n            scholarship_info = "Confirmed individual tuition award deducted." if discount > 0 else "Scholarship applicability and award confirmation required. Visit the scholarship page."\n\n        verified_fee = abertay or aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa or bimm or birkbeck')
    # Do not expose saved Scholarship-page questions even on an unavailable route.
    anchor='        if abertay:\n            reason = abertay_fee_verification_error(tuition, source)'
    rep(anchor,'        if birkbeck:\n            eligibility_questions = {"scholarship": [], "deposit": []}\n\n'+anchor)
    ast.parse(s)
    return s.replace('\n','\r\n') if '\r\n' in original else s
def install(root,apply=False):
    p=root/'app/views.py';blob=p.read_bytes();old=blob.decode('utf-8-sig');new=patch(old)
    if new==old:return 'Birkbeck comparison guard already connected; zero changes.'
    if not apply:return 'Preview passed: Birkbeck comparison branches; no files changed. Use --apply.'
    backup=root/'logs/birkbeck'/('connector-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    backup.mkdir(parents=True);(backup/'views.py').write_bytes(blob)
    temp=p.with_name('views.py.birkbeck-tmp')
    try:
        temp.write_bytes((b'\xef\xbb\xbf' if blob.startswith(b'\xef\xbb\xbf') else b'')+new.encode('utf-8'));os.replace(temp,p)
    finally:
        if temp.exists():temp.unlink()
    return 'Birkbeck guard connected. Original views.py backup: '+str(backup/'views.py')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');args=p.parse_args();print(install(ROOT,args.apply))
