"""Small, exact-anchor, newline-tolerant, atomic BIMM-only comparison patch."""
import argparse,ast,hashlib,os,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4]
MARKER='# BIMM guarded bulk comparison v1'
def patch(original):
    text=original.replace('\r\n','\n')
    if MARKER in text:
        if all(x in text for x in ['bimm_fee_error(tuition, source)','bimm_calculate if bimm else','bimm_deposit(tuition=tuition','metadata.update(bimm_metadata(source, raw))']):ast.parse(text);return original
        raise ValueError('Incomplete existing BIMM integration; inspect before changing anything.')
    def rep(old,new):
        nonlocal text
        if text.count(old)!=1:raise ValueError('Expected exactly one comparison anchor: '+repr(old))
        text=text.replace(old,new,1)
    rep('def compare_tuition(request):','def compare_tuition(request):\n    '+MARKER+'\n    from app.scraping.uk.bimm.calculation import (calculate as bimm_calculate, deposit as bimm_deposit, saved_profile as bimm_profile, metadata as bimm_metadata)\n    from app.scraping.uk.bimm.core import fee_error as bimm_fee_error')
    rep('    def reviewed_fee_error(tuition, source):','    def reviewed_fee_error(tuition, source):\n        if str(tuition.course.university_id) == "UK010":\n            return bimm_fee_error(tuition, source)')
    rep('        bath_spa = country == "UK" and university_id == "UK009"','        bath_spa = country == "UK" and university_id == "UK009"\n        bimm = country == "UK" and university_id == "UK010"')
    rep('        if aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa:','        if aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa or bimm:')
    rep('(arden and arden_filter(raw, comparison_basis)) or (aub and aub_filter(raw, comparison_basis))', '(arden and arden_filter(raw, comparison_basis)) or (aub and aub_filter(raw, comparison_basis)) or bimm')
    rep('        if arden:\n            reason = arden_selection_error(request, raw)', '        if bimm:\n            from app.scraping.uk.bimm.core import manifest as bimm_manifest\n            spec = bimm_manifest().get(course.course_id)\n            expected_basis = "programme_total" if spec and spec["fee_basis"] == "full_time_course_fee" else "annual"\n            if comparison_basis != expected_basis:\n                results.append(unavailable("Select " + expected_basis + " to compare this verified BIMM fee period."))\n                continue\n\n        if arden:\n            reason = arden_selection_error(request, raw)')
    rep('        metadata = {} if (arden or aub or aup or aston or bangor or bath_spa) else dict(fee_metadata(tuition) or {})','        metadata = {} if (arden or aub or aup or aston or bangor or bath_spa or bimm) else dict(fee_metadata(tuition) or {})')
    rep('            metadata.update(bath_spa_metadata(source, raw))','            metadata.update(bath_spa_metadata(source, raw))\n        if bimm:\n            metadata.update(bimm_metadata(source, raw))')
    rep('            course_profile.update(bath_spa_profile(request, course.course_id, academic_year))','            course_profile.update(bath_spa_profile(request, course.course_id, academic_year))\n        if bimm:\n            course_profile.update(bimm_profile(request, course.course_id, academic_year))')
    rep('calculation = (bath_spa_calculate if bath_spa else','calculation = (bimm_calculate if bimm else bath_spa_calculate if bath_spa else')
    rep('"UK007", "UK008", "UK009"}','"UK007", "UK008", "UK009", "UK010"}')
    rep('        elif bath_spa:\n            deposit_calculation = bath_spa_deposit(tuition=tuition, academic_year=academic_year)','        elif bimm:\n            deposit_calculation = bimm_deposit(tuition=tuition, academic_year=academic_year, profile=course_profile)\n\n        elif bath_spa:\n            deposit_calculation = bath_spa_deposit(tuition=tuition, academic_year=academic_year)')
    rep('        verified_fee = abertay or aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa','        if bimm:\n            eligibility_questions = {"scholarship": [], "deposit": []}\n            scholarship_info = "Confirmed BIMM tuition reduction deducted." if discount > 0 else "Scholarship applicability and award confirmation required. Visit the scholarship page."\n\n        verified_fee = abertay or aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa or bimm')
    ast.parse(text)
    return text.replace('\n','\r\n') if '\r\n' in original else text
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');o=p.parse_args();path=ROOT/'app/views.py';blob=path.read_bytes();old=blob.decode('utf-8-sig');new=patch(old)
    if old==new:print('BIMM comparison guard already connected; zero changes.');sys.exit(0)
    if o.apply:
        folder=ROOT/'logs/bimm'/('comparison-backup-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);(folder/'views.py').write_bytes(blob)
        temp=path.with_name('views.py.bimm-tmp');temp.write_bytes((b'\xef\xbb\xbf' if blob.startswith(b'\xef\xbb\xbf') else b'')+new.encode('utf-8'));os.replace(temp,path);print('BIMM guard connected. Original views.py backup: '+str(folder/'views.py'))
    else:print('BIMM comparison guard preview passed; use --apply to install.')
