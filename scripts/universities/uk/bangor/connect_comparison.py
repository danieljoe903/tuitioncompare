import ast,shutil,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];MARK='# Bangor January 2027 comparison v1'
def patch(text):
 if MARK in text:return text
 def rep(a,b):
  nonlocal text
  if text.count(a)!=1:raise ValueError('Comparison layout changed: '+a)
  text=text.replace(a,b,1)
 rep('    # Aston first30 comparison v1','    '+MARK+'\n    from app.scraping.uk.bangor.calculation import (fee_error as bangor_fee_error, fee_metadata as bangor_metadata, saved_profile as bangor_profile, calculate as bangor_calculate, deposit as bangor_deposit)\n    # Aston first30 comparison v1')
 rep('        aston = country == "UK" and university_id == "UK007"','        aston = country == "UK" and university_id == "UK007"\n        bangor = country == "UK" and university_id == "UK008"')
 rep('        if str(tuition.course.university_id) == "UK007":','        if str(tuition.course.university_id) == "UK008":\n            return bangor_fee_error(tuition, source)\n        if str(tuition.course.university_id) == "UK007":')
 rep('if aberystwyth or aru or arden or aub or aup or aston:', 'if aberystwyth or aru or arden or aub or aup or aston or bangor:')
 rep('metadata = {} if (arden or aub or aup or aston)', 'metadata = {} if (arden or aub or aup or aston or bangor)')
 rep('        if aston:\n            metadata.update(aston_metadata(source, raw))','        if aston:\n            metadata.update(aston_metadata(source, raw))\n        if bangor:\n            metadata.update(bangor_metadata(source, raw))')
 rep('        # Aston reviewed30 awards v1','        if bangor:\n            course_profile.update(bangor_profile(request, course.course_id, academic_year))\n        # Aston reviewed30 awards v1')
 rep('(aston_calculate if aston else aup_calculate', '(bangor_calculate if bangor else aston_calculate if aston else aup_calculate')
 rep('"UK006", "UK007"}', '"UK006", "UK007", "UK008"}')
 rep('        elif aston:\n            deposit_calculation', '        elif bangor:\n            deposit_calculation = bangor_deposit(tuition=tuition, academic_year=academic_year)\n\n        elif aston:\n            deposit_calculation')
 rep('        verified_fee = abertay or aberystwyth or aru or arden or aub or aup or aston','        if bangor:\n            eligibility_questions = {"scholarship": [], "deposit": []}\n            scholarship_info = "Confirmed Bangor award deducted." if discount > 0 else "Bangor award amount requires confirmation. Visit the scholarship page."\n\n        verified_fee = abertay or aberystwyth or aru or arden or aub or aup or aston or bangor')
 ast.parse(text);return text
def run(apply=False):
 matches=[]
 for p in (ROOT/'app').rglob('*.py'):
  t=p.read_text(encoding='utf-8-sig')
  if 'def compare_tuition(' in t and '# Aston first30 comparison v1' in t:matches.append((p,t))
 if len(matches)!=1:raise ValueError('Expected one Aston-integrated comparison view.')
 p,old=matches[0];new=patch(old);print('Bangor comparison integration:', 'unchanged' if new==old else 'update')
 if apply and new!=old:
  backup=ROOT/'script_backups'/('bangor-comparison-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))/p.relative_to(ROOT);backup.parent.mkdir(parents=True);shutil.copy2(p,backup);p.write_text(new,encoding='utf-8');print('Applied. Backup:',backup)
 elif not apply:print('No files changed.')
if __name__=='__main__':run('--apply' in sys.argv)
