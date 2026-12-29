"""Patch only Bath Spa comparison handling, with backup and idempotence guard."""
import ast,argparse
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[4];MARK='# Bath Spa bulk comparison v1'
def patch(text):
    if MARK in text:return text
    # Windows raw bytes retain CRLF; all multiline anchors use LF.
    # Normalize before matching; untouched already-integrated files return above.
    text=text.replace("\r\n","\n").replace("\r","\n")
    def rep(old,new):
        nonlocal text
        if text.count(old)!=1:raise ValueError('Expected one comparison anchor: '+old)
        text=text.replace(old,new,1)
    rep('    # Bangor January 2027 comparison v1','    '+MARK+'\n    from app.scraping.uk.bath_spa.calculation import (fee_error as bath_spa_fee_error, fee_metadata as bath_spa_metadata, saved_profile as bath_spa_profile, calculate as bath_spa_calculate, deposit as bath_spa_deposit)\n    # Bangor January 2027 comparison v1')
    rep('        bangor = country == "UK" and university_id == "UK008"','        bangor = country == "UK" and university_id == "UK008"\n        bath_spa = country == "UK" and university_id == "UK009"')
    rep('        if str(tuition.course.university_id) == "UK008":','        if str(tuition.course.university_id) == "UK009":\n            return bath_spa_fee_error(tuition, source)\n        if str(tuition.course.university_id) == "UK008":')
    rep('if aberystwyth or aru or arden or aub or aup or aston or bangor:', 'if aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa:')
    rep('metadata = {} if (arden or aub or aup or aston or bangor)', 'metadata = {} if (arden or aub or aup or aston or bangor or bath_spa)')
    rep('        if bangor:\n            metadata.update(bangor_metadata(source, raw))','        if bangor:\n            metadata.update(bangor_metadata(source, raw))\n        if bath_spa:\n            metadata.update(bath_spa_metadata(source, raw))')
    rep('        if bangor:\n            course_profile.update(bangor_profile(request, course.course_id, academic_year))','        if bangor:\n            course_profile.update(bangor_profile(request, course.course_id, academic_year))\n        if bath_spa:\n            course_profile.update(bath_spa_profile(request, course.course_id, academic_year))')
    rep('(bangor_calculate if bangor else aston_calculate', '(bath_spa_calculate if bath_spa else bangor_calculate if bangor else aston_calculate')
    rep('"UK007", "UK008"}', '"UK007", "UK008", "UK009"}')
    rep('        elif bangor:\n            deposit_calculation', '        elif bath_spa:\n            deposit_calculation = bath_spa_deposit(tuition=tuition, academic_year=academic_year)\n\n        elif bangor:\n            deposit_calculation')
    rep('        verified_fee = abertay or aberystwyth or aru or arden or aub or aup or aston or bangor','        if bath_spa:\n            eligibility_questions = {"scholarship": [], "deposit": []}\n            scholarship_info = "Bath Spa scholarship eligibility and cohort scope are under review. Visit the scholarship page; no legacy deduction applied."\n\n        verified_fee = abertay or aberystwyth or aru or arden or aub or aup or aston or bangor or bath_spa')
    ast.parse(text);return text
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');o=parser.parse_args();p=ROOT/'app/views.py';raw=p.read_bytes();old=raw.decode('utf-8-sig');new=patch(old)
    print('Bath Spa comparison integration:', 'unchanged' if new==old else 'update')
    if o.apply and new!=old:
        backup=ROOT/'script_backups'/('bath-spa-bulk-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))/'app/views.py';backup.parent.mkdir(parents=True);backup.write_bytes(raw);p.write_text(new,encoding='utf-8');print('Applied. Backup:',backup)
    else:print('No files changed.')
