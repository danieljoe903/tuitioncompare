"""BIMM-only combined register merge, guarded against drift and partial writes."""
import copy,json,re,os
PRIOR=['UK%03d'%i for i in range(1,10)]
START='<!-- university-audit:UK010:final:start -->';END='<!-- university-audit:UK010:final:end -->'
def merge_json(previous,report):
    if not isinstance(previous,dict) or not isinstance(previous.get('universities'),dict):raise ValueError('Malformed existing combined JSON register.')
    if any(not isinstance(previous['universities'].get(uid),dict) or not previous['universities'][uid] for uid in PRIOR):raise ValueError('All previous nine university entries, including Bangor and Bath Spa, are required.')
    result=copy.deepcopy(previous);result['universities']['UK010']={'audit_path':report['audit_path'],'audit_timestamp':report['audit_timestamp'],'report':report};result.update(updated_at=report['generated_at'],database_changes=False)
    if any(result['universities'][uid]!=entry for uid,entry in previous['universities'].items() if uid!='UK010'):raise ValueError('Another university entry changed.')
    return result

def section(r):
    s=r['summary'];lines=[START,'## UK — BIMM University (UK010): final saved-data audit','','Generated: '+r['generated_at'],'','Status: **reviewed with outstanding cases**. All 43 unresolved fee/intake reviews retain reasons and next actions.','','| Measure | Audited count |','|---|---:|']
    for k in ['total_course_records','active_courses','verified_international_fees','eligible_for_current_comparison','verified_intake_unavailable_or_needs_recheck','outstanding_active_fee_reviews','international_restricted_courses','retired_duplicate_courses']:lines.append('| '+k.replace('_',' ')+' | '+str(s[k])+' |')
    lines+=['','### Evidence and availability','','This is a saved-data final audit. University websites were not re-fetched. All 55 fee guards passed; 358 plus 82 real-endpoint calls using synthetic scenarios were rerun. Test dates are fixed to 31 October 2026 for reproducibility; effective availability in this report uses the actual Lagos date. No real applicant award, offer-letter deposit or visa entitlement is independently verified.','','The 55 verified scopes comprise 33 for 2026/27 and 22 for 2027/28. At the 31 October assessment, 22 qualified for current comparison and 33 historical scopes had current quotes suppressed. Later expiry or scope changes must reduce availability until rechecked, without erasing historical evidence.','','The source observations include explicit reviewed-page fallbacks after HTTP failures. Their method, dates and hashes remain in tuition provenance. A passed fee guard is not a fresh source check.','','### Funding and product requirements','','- Scholarship eligibility questions and saved answers belong on the scholarship page. No eligibility questions are added to comparison.','- Net tuition subtracts only a confirmed, applicable tuition award matching course, intake, mode, currency and comparison period. Unknown applicability is not proof that no scholarship exists.','- Deposits are credited toward tuition, not added as a separate fee or subtracted as another scholarship. Unknown deposit requirements remain unknown.','- W410 retains provisional GBP23,950 annual tuition for year one only; no second-year fee or two-year total is inferred. Scholarship/deposit applicability remains awaiting confirmation.','- Berlin Documentary retains EUR20,500 for the whole one-year full-time September 2027 programme. Conditional EUR1,000 alumni rules are saved; no applicant award is assumed. Deposit applicability/amount/deadline remain unconfirmed.','- Course-country routing keeps Berlin in Germany and Dublin in Ireland, separate from the university’s UK address.','- Berlin CertHE’s visa condition is not a blanket prohibition on international applicants. No nationality-based visa inference is made.','- 53→46 and 52→50 retirements are retained. Online 62/99 remain active unresolved records; no additional retirement or transfer is inferred.','- Professional registration messages distinguish closed cycles, past intakes and unconfirmed availability.','- Scheduler implementation remains deferred until UK university reviews are complete. Reopen only from fresh official intake evidence and verify matching fees, duration and funding; never roll a year forward with assumed terms.','','### Follow-ups','','Recheck the linked CAO 2027 route on or after 5 November 2026 and separately establish the applicable international window. That opening date does not activate any fee. Original availability assessments require refresh after their recorded 13/14 November dates.','','### Outstanding groups','','| Reason group | Courses |','|---|---:|']
    for k,v in r['pending_groups'].items():lines.append('| '+k.replace('_',' ')+' | '+str(v)+' |')
    lines+=['','### All 43 outstanding cases','']
    for x in r['outstanding_cases']:lines+=['- **'+x['course_id']+' — '+x['title']+'**: '+x['reason']+' Next action: '+x['next_action']]
    lines+=['','Full scope, source URL, scholarship questions, audit receipts, restrictions and retirement provenance are preserved in the JSON audit and database snapshot.','','Audit file: `'+r['audit_path']+'`','','Next UK university from the current database: '+str(r.get('next_university_id') or 'none identified')+' '+r.get('next_university_name','')+'.',END]
    return '\n'.join(lines)

def merge_register(text,r):
    if any(uid not in text for uid in PRIOR):raise ValueError('Previous nine Markdown university identifiers are required.')
    # Refuse an unmarked existing final BIMM section rather than silently duplicating it.
    if START in text or END in text:
        if text.count(START)!=1 or text.count(END)!=1 or text.index(START)>text.index(END):raise ValueError('Malformed BIMM final section markers.')
        a=text.index(START);b=text.index(END)+len(END);text=text[:a]+section(r)+text[b:]
    else:
        if re.search(r'^#{1,4} .*UK010.*(?:final|reviewed with outstanding)',text,re.M|re.I):raise ValueError('Existing unmarked final BIMM section requires reconciliation; no append.')
        text=text.rstrip()+'\n\n'+section(r)+'\n'
    lines=text.splitlines(keepends=True);summary_rows=0
    for i,line in enumerate(lines):
        if not re.match(r'^\|\s*UK\s*\|',line):continue
        cells=line.rstrip('\r\n').split('|')
        if len(cells)<7:continue
        total=re.match(r'\s*(\d+)\b',cells[2]);reviewed=cells[3].strip();pending=cells[4].strip()
        if not total or reviewed not in {'9','10'} or not pending.isdigit():raise ValueError('Unexpected UK summary row; no overwrite.')
        total=int(total.group(1))
        if total<10 or int(pending)!=total-int(reviewed):raise ValueError('UK summary totals inconsistent; no overwrite.')
        cells[3]=' 10 ';cells[4]=' '+str(total-10)+' '
        if 'BIMM' not in cells[5]:cells[5]=cells[5].rstrip()+'; BIMM reviewed with outstanding cases '
        lines[i]='|'.join(cells)+'\n';summary_rows+=1
    if summary_rows!=1:raise ValueError('Expected exactly one existing UK progress summary row.')
    text=''.join(lines)
    # Preserve prior narrative, updating only the known UK queue-count statement.
    total=int(next(re.match(r'\s*(\d+)\b',l.split('|')[2]).group(1) for l in lines if re.match(r'^\|\s*UK\s*\|',l)))
    text=re.sub(r'The '+str(total-9)+r' UK universities are a pending queue','The '+str(total-10)+' UK universities are a pending queue',text)
    return text

def write_registers(md,jp,oldmd,oldjson,newmd,newjson):
    if md.read_bytes()!=oldmd or jp.read_bytes()!=oldjson:raise ValueError('Combined register changed during audit; no overwrite. Rerun against current files.')
    mt=md.with_name(md.name+'.bimm.tmp');jt=jp.with_name(jp.name+'.bimm.tmp')
    mt.write_bytes(newmd);jt.write_bytes(newjson)
    first=False
    try:
        os.replace(mt,md);first=True;os.replace(jt,jp)
    except BaseException:
        if first:md.write_bytes(oldmd)
        raise
    finally:
        mt.unlink(missing_ok=True);jt.unlink(missing_ok=True)
