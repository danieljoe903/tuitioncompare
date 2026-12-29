"""Birkbeck-only cumulative register update with backups and drift protection."""
import copy,hashlib,json,os,re
from pathlib import Path
UID='UK011'
PRIOR=['UK%03d'%i for i in range(1,11)]
START='<!-- university-audit:UK011:final:start -->'
END='<!-- university-audit:UK011:final:end -->'
def sha(blob):return hashlib.sha256(blob).hexdigest()
def validate_previous(previous,text):
    if not isinstance(previous,dict) or not isinstance(previous.get('universities'),dict):raise ValueError('Malformed combined JSON register; preserve and review it.')
    for uid in PRIOR:
        if not isinstance(previous['universities'].get(uid),dict) or not previous['universities'][uid] or uid not in text:raise ValueError('Previous ten university entries, including BIMM, Bangor and Bath Spa, must exist in both registers.')

def merge_json(previous,report):
    if not isinstance(previous,dict) or not isinstance(previous.get('universities'),dict) or any(not previous['universities'].get(uid) for uid in PRIOR):raise ValueError('Previous ten JSON entries are required.')
    result=copy.deepcopy(previous);result['universities'][UID]={'audit_path':report['audit_path'],'audit_timestamp':report['audit_timestamp'],'report':report};result.update(updated_at=report['generated_at'],database_changes=False)
    if any(result['universities'].get(uid)!=entry for uid,entry in previous['universities'].items() if uid!=UID):raise ValueError('Another university entry changed.')
    return result

def cell(x):return str(x).replace('|','/').replace('\n',' ')
def section(r):
    s=r['summary'];lines=[START,'## UK — Birkbeck, University of London (UK011): final saved-data audit','','Generated: '+r['generated_at'],'','Status: **reviewed with outstanding cases**. All 32 active pending records retain reasons and required evidence.','','| Measure | Audited count |','|---|---:|']
    for k in ['total_course_records','active_courses','inactive_courses','verified_international_fees','eligible_for_current_comparison','verified_needs_individual_confirmation_or_recheck','outstanding_active_fee_reviews','retired_duplicate_courses']:lines.append('| '+k.replace('_',' ')+' | '+str(s[k])+' |')
    lines+=['','### Evidence, availability and validation','','74 scoped fee receipts are retained; this does not mean all 74 applicants/intakes are unconditionally open. Effective comparison counts use the current Lagos date, exact mode/delivery selection and no applicant confirmation session. January quotes require the confirmed deadline category. Online and part-time selection guards remain active.','','The handoff re-ran '+str(r['validation']['total_real_comparison_api_calls'])+' actual comparison-view calls using test scenarios, eight captured-evidence tests and the CSV preflight regression. Fee regression dates are per receipt; the effective comparison checks use the actual run date. No real applicant award or offer-letter deposit is independently verified.','','This is a saved-data audit. Websites were not fetched by this command and no fee receipt was renewed. The remaining32 documentary assessment is dated 2 November 2026; 56 official HTTP captures and one labelled public-web summary are preserved, including the two recorded direct HTTP access failures. Missing pages and absent search matches are not permanent-closure findings.','','### Outstanding groups','','| Group | Courses |','|---|---:|']
    for k,v in r['pending_groups'].items():lines.append('| '+cell(k.replace('_',' '))+' | '+str(v)+' |')
    lines+=['','### All 32 outstanding cases','']
    for x in r['outstanding_cases']:lines+=['- **'+x['course_id']+' — '+x['stored_title']+'**: '+x['reason']+' Required evidence: '+x['next_action']]
    lines+=['','### Retirement and data retention','']
    for pair in r['retired_duplicates']:lines.append('- '+pair['course_id']+' remains inactive; canonical '+pair['canonical_candidate']+' remains active. Course IDs, tuition/source/audit rows and reference history are retained.')
    lines+=['','Original recovery receipt: `'+r['retirement']['original_recovery_receipt']+'`. Restoration remains a separate guarded action. No additional retirement or merge is approved.','','### Funding and product requirements','','- Scholarship eligibility questions and saved answers belong on the Scholarship page; no questions are added to comparison.','- Net tuition subtracts only a confirmed, applicable tuition award matching course, intake, mode, currency and comparison period. Advertised awards and alumni rates are not automatic deductions.','- Entry-year annual tuition does not guarantee later-year fees or a whole-programme total. Foundation-year scope and exact award/mode remain explicit.','- The January Excellence page has conflicting cohort/enrolment terms; obtain clarification before treating it as an applicant award. UBEL pre-registration closed 30 October; the 9 November preliminary deadline does not reopen registration.','- General CAS deposit guidance is conditional. Deposits are credited toward tuition, not added as another fee or deducted as another scholarship. Unknown amount/deadline/exemptions remain unknown.','- The partner online Computer Science route has its own institution/administration, 2–5 year duration and residence-based programme/module fees. April cannot automatically replace autumn.','- Scheduler and Scholarship-page implementation remain deferred until UK reviews are complete. Reopen scopes only after fresh official evidence; do not roll intake years or inherit old funding terms.','','### Follow-ups','','Review January deadline categories before the 9 November main deadline; the category requiring pre-CAS checks closed 26 October. Recheck each saved receipt by its own expiry date; no blanket renewal occurs here. Partner October 2027 applications are published to open 28 April 2027 and still require a fresh scope/fee check.','','All course scopes, source receipts, funding ledgers, saved questions, expiry dates and audit limitations are retained in the JSON audit and database snapshot.','','Audit file: `'+r['audit_path']+'`','','Next UK university from the current database: '+str(r.get('next_university_id') or 'none identified')+' '+r.get('next_university_name','')+'.',END]
    return '\n'.join(lines)

def merge_register(text,previous,r):
    validate_previous(previous,text)
    eol='\r\n' if '\r\n' in text else '\n';block=section(r).replace('\n',eol)
    if START in text or END in text:
        if text.count(START)!=1 or text.count(END)!=1 or text.index(START)>text.index(END):raise ValueError('Malformed Birkbeck final section markers; preserve existing files.')
        a=text.index(START);b=text.index(END)+len(END);text=text[:a]+block+text[b:]
    else:
        if re.search(r'^#{1,4} .*UK011.*(?:final|reviewed with outstanding)',text,re.M|re.I):raise ValueError('Unmarked existing final Birkbeck section requires review; no duplicate append.')
        text+=('' if text.endswith(('\n','\r')) else eol)+eol+block+eol
    old_count=sum(bool(re.fullmatch(r'UK\d{3}',uid)) for uid in previous['universities']);new_count=old_count+(UID not in previous['universities'])
    lines=text.splitlines(keepends=True);found=[]
    for i,line in enumerate(lines):
        if not re.match(r'^\|\s*UK\s*\|',line):continue
        cells=line.rstrip('\r\n').split('|')
        if len(cells)<7:raise ValueError('Malformed UK progress summary.')
        m=re.match(r'\s*(\d+)\b',cells[2])
        if not m or cells[3].strip()!=str(old_count) or not cells[4].strip().isdigit():raise ValueError('UK summary and JSON reviewed-university count disagree.')
        total=int(m.group(1))
        if total<new_count or int(cells[4].strip())!=total-old_count:raise ValueError('UK queue totals disagree; no overwrite.')
        cells[3]=' '+str(new_count)+' ';cells[4]=' '+str(total-new_count)+' '
        if 'Birkbeck' not in cells[5]:cells[5]=cells[5].rstrip()+'; Birkbeck reviewed with outstanding cases '
        ending='\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
        lines[i]='|'.join(cells)+ending;found.append(total)
    if len(found)!=1:raise ValueError('Expected exactly one existing UK summary row.')
    text=''.join(lines)
    if new_count!=old_count:text=text.replace('The '+str(found[0]-old_count)+' UK universities are a pending queue','The '+str(found[0]-new_count)+' UK universities are a pending queue')
    return text

def write_registers(md,jp,oldmd,oldjson,newmd,newjson,folder):
    """Cooperating runs lock; detect drift, journal, replace, and roll back errors.

    Two files cannot be crash-atomically swapped. A pending journal blocks later
    runs until the exact backups/hashes are reviewed; it never silently resumes.
    """
    folder=Path(folder);base=md.parent;lock=base/'.birkbeck-register-update.lock';fd=None;changed=[];created=[]
    mt=md.with_name(md.name+'.birkbeck.tmp');jt=jp.with_name(jp.name+'.birkbeck.tmp')
    journal=folder/'register-update.json'
    def record(state):
        value={'state':state,'register_paths':[str(md),str(jp)],'before_sha256':[sha(oldmd),sha(oldjson)],'after_sha256':[sha(newmd),sha(newjson)],'backups':[str(folder/'previous-progress-register.md'),str(folder/'previous-progress-register.json')],'database_changes':False}
        p=journal.with_suffix('.json.tmp')
        with p.open('w',encoding='utf-8') as h:json.dump(value,h,indent=2);h.flush();os.fsync(h.fileno())
        os.replace(p,journal)
    try:
        fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        os.write(fd,(str(folder)+'\n').encode('utf-8'));os.fsync(fd)
        if md.read_bytes()!=oldmd or jp.read_bytes()!=oldjson:raise ValueError('Combined register changed during audit; no overwrite. Rerun against current files.')
        for p in [mt,jt]:
            if p.exists():raise ValueError('A previous temporary register exists; review before retrying: '+str(p))
        (folder/'previous-progress-register.md').write_bytes(oldmd);(folder/'previous-progress-register.json').write_bytes(oldjson)
        for p,blob in [(mt,newmd),(jt,newjson)]:
            with p.open('xb') as h:
                created.append(p);h.write(blob);h.flush();os.fsync(h.fileno())
        record('prepared')
        if md.read_bytes()!=oldmd or jp.read_bytes()!=oldjson:raise ValueError('Combined register changed before replacement; no overwrite.')
        os.replace(mt,md);changed.append((md,oldmd,newmd));os.replace(jt,jp);changed.append((jp,oldjson,newjson))
        record('applied')
    except BaseException:
        rollback_errors=[]
        for p,old,new in reversed(changed):
            try:
                if p.read_bytes()!=new:raise ValueError('Concurrent edit prevents automatic rollback: '+str(p))
                temp=p.with_name(p.name+'.birkbeck.rollback')
                with temp.open('wb') as h:h.write(old);h.flush();os.fsync(h.fileno())
                os.replace(temp,p)
            except BaseException as exc:rollback_errors.append(str(exc))
        if changed:
            try:record('recovery_required' if rollback_errors else 'rolled_back')
            except BaseException as exc:rollback_errors.append(str(exc))
        if rollback_errors:raise RuntimeError('Register update needs recovery from exact backups in '+str(folder)+': '+'; '.join(rollback_errors))
        raise
    finally:
        if fd is not None:
            os.close(fd)
            for p in created:p.unlink(missing_ok=True)
            lock.unlink(missing_ok=True)

def require_no_pending_update(base):
    if (base/'.birkbeck-register-update.lock').exists():raise ValueError('A register-update lock exists. Another handoff may be running or interrupted; review its recorded audit folder before retrying.')
    for p in base.glob('birkbeck-handoff-*/register-update.json'):
        try:r=json.loads(p.read_text(encoding='utf-8'))
        except (ValueError,OSError) as exc:raise ValueError('Unreadable register-update journal: '+str(p)) from exc
        if r.get('state') not in {'applied','rolled_back'}:raise ValueError('A previous register update needs review: '+str(p))
