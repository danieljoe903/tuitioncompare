"""Merge Bath Spa only; preserve every other university entry and narrative."""
import copy,json,re
PRIOR=['UK%03d'%i for i in range(1,9)]
START='<!-- university-audit:UK009:final:start -->';END='<!-- university-audit:UK009:final:end -->'
def merge_json(previous,report):
    if not isinstance(previous,dict) or not isinstance(previous.get('universities'),dict):raise ValueError('Malformed existing combined JSON register.')
    if any(uid not in previous['universities'] for uid in PRIOR):raise ValueError('Previous eight university entries, including Bangor, are required.')
    result=copy.deepcopy(previous);result['universities']['UK009']={'audit_path':report['audit_path'],'audit_timestamp':report['audit_timestamp'],'report':report};result.update(updated_at=report['generated_at'],database_changes=False)
    if any(result['universities'][uid]!=entry for uid,entry in previous['universities'].items() if uid!='UK009'):raise ValueError('Previous university entries changed.')
    return result

def section(report):
    lines=[START,'## UK — Bath Spa University (UK009): final saved-data audit','','Generated: '+report['generated_at'],'','Status: **reviewed with outstanding cases**. All 45 unresolved fee reviews remain open with specific evidence gaps.','','| Measure | Audited value |','|---|---:|']
    for k,v in report['summary'].items():lines.append('| '+k.replace('_',' ')+' | '+json.dumps(v,ensure_ascii=False)+' |')
    lines+=['','### Validation and evidence limits','','675 synthetic API scenarios were rerun by this audit command. No real applicant award or offer letter is independently verified. This is a saved-data audit; university sources are not re-fetched. Product Design TT18 used an explicitly recorded reviewed UCAS capture after HTTP403; its capture date/hash and live failure remain in fee provenance. The capture fallback expires after 14 days; this is separate from a future source refresh or scheduler policy.','','### Frontend and funding requirements','','- Scholarship eligibility questions, saved answers and confirmation messages belong on the scholarship page. No eligibility questions on compare_tuition.','- Compare_tuition displays verified gross tuition, the confirmed applicable tuition deduction, net tuition, and verified deposit information or confirmation guidance. Unknown amounts remain unknown, not zero.','- Net tuition subtracts only a confirmed matching tuition award for the exact course, intake, mode, currency and comparison period. No automatic GBP 2,000 deduction, stacking or later-year recurrence is inferred.','- Deposits are credited against tuition; they are not extra fees or a second scholarship/net deduction.','- The published GBP 3,000 minimum, potentially rising to full tuition, is general information, not every applicant’s required deposit or a verified September 2027 deadline.','- For PGCE Primary X100 and online Educational Leadership retain: **“Scholarship applicability awaiting confirmation.”** and **“Confirm deposit amount and deadline with Bath Spa.”**','- X100 cannot sponsor visas; an existing right to study in the UK is required. This does not exclude every Non-UK applicant.','- Online, part-time, low-residency and London routes retain their separate reviewed funding scopes. No campus rule is inherited merely from the university name.','- Scheduler implementation remains deferred until the UK university reviews are complete.','','### Outstanding fee reviews','','| Blocker | Courses |','|---|---:|']
    for k,v in report['pending_groups'].items():lines.append('| '+k+' | '+str(v)+' |')
    lines+=['','### All 45 outstanding cases — reasons and next action','']
    for r in report['outstanding_cases']:
        lines+=['- **'+r['course_id']+' — '+r['title']+'**: '+r['reason']+' Next action: '+r['next_action']]
    lines+=['','Three September 2027 closures are intake-specific. No all-years retirement or duplicate merge is inferred. Missing route evidence is not proof that every fee is unpublished or that a scholarship is unavailable.','','Full per-course details, saved scholarship rules/questions, source provenance and audit follow-ups are retained in the JSON audit and database snapshot.','','Audit file: `'+report['audit_path']+'`','','Next UK university: '+str(report.get('next_university_id') or 'none identified')+' '+report.get('next_university_name','')+'.',END]
    return '\n'.join(lines)

def merge_register(text,report,reviewed_count=9):
    if any(uid not in text for uid in PRIOR):raise ValueError('Previous eight university narratives/identifiers are required.')
    if START in text or END in text:
        if text.count(START)!=1 or text.count(END)!=1 or text.index(START)>text.index(END):raise ValueError('Malformed Bath Spa section markers.')
        a=text.index(START);b=text.index(END)+len(END);text=text[:a]+section(report)+text[b:]
    else:text=text.rstrip()+'\n\n'+section(report)+'\n'
    # Update only the existing country summary row, preserving its total source and previous university names.
    lines=text.splitlines(keepends=True)
    for i,line in enumerate(lines):
        if not re.match(r'^\|\s*UK\s*\|',line):continue
        cells=line.strip().split('|')
        if len(cells)<7 or not re.match(r'\s*146\b',cells[2]):continue
        old=cells[3].strip()
        if old not in {'8','9',str(reviewed_count)}:raise ValueError('Unexpected UK reviewed count in existing summary; no overwrite.')
        cells[3]=' '+str(reviewed_count)+' ';cells[4]=' '+str(146-reviewed_count)+' '
        if 'Bath Spa' not in cells[5]:cells[5]=cells[5].replace('Bangor reviewed','Bangor and Bath Spa reviewed')
        lines[i]='|'.join(cells)+'\n'
    text=''.join(lines).replace('The 138 UK universities are a pending queue','The '+str(146-reviewed_count)+' UK universities are a pending queue')
    return text
