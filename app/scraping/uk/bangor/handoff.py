"""Append/update Bangor only; preserve earlier university narratives and reasons."""
from copy import deepcopy
START='<!-- university-audit:UK008:final:start -->'
END='<!-- university-audit:UK008:final:end -->'
PRIOR=['UK001','UK002','UK003','UK004','UK005','UK006','UK007']
def merge_json(previous,report):
    if not isinstance(previous,dict) or not isinstance(previous.get('universities'),dict):raise ValueError('Malformed existing combined register.')
    if any(uid not in previous['universities'] for uid in PRIOR):raise ValueError('Previous seven university entries are required.')
    result=deepcopy(previous)
    result['universities']['UK008']={'audit_path':report['audit_path'],'audit_timestamp':report['audit_timestamp'],'report':report}
    result.update(updated_at=report['generated_at'],database_changes=False)
    if any(result['universities'][uid]!=previous['universities'][uid] for uid in PRIOR):raise ValueError('Previous university entries changed.')
    return result

def merge_register(text,report):
    for uid in PRIOR:
        if uid not in text:raise ValueError('Previous university narrative missing: '+uid)
    if START in text or END in text:
        if text.count(START)!=1 or text.count(END)!=1 or text.index(START)>text.index(END):raise ValueError('Malformed Bangor section markers.')
    old='| UK | 146, confirmed by user database export | 7 | 139 | Abertay, Aberystwyth, ARU, Arden, AUB, AUP and Aston reviewed with outstanding cases retained |'
    new='| UK | 146, confirmed by user database export | 8 | 138 | Abertay, Aberystwyth, ARU, Arden, AUB, AUP, Aston and Bangor reviewed with outstanding cases retained |'
    text=text.replace(old,new).replace('The 139 UK universities are a pending queue','The 138 UK universities are a pending queue')
    lines=[START,'## UK — Bangor University (UK008): final saved-data audit','',
           'Generated: '+report['generated_at'],'','Status: **reviewed with outstanding cases**. Public-source review paused; unresolved cases are retained for confirmation.','',
           '| Measure | Audited value |','|---|---:|']
    for key,val in report['summary'].items():lines.append('| '+key.replace('_',' ')+' | '+str(val)+' |')
    lines+=['','### Validation and scope','',
            '- User-reported regression: 147 synthetic API scenarios passed across 21 verified courses. This audit does not verify real applicant awards or rerun those scenarios.',
            '- Verified fees: 2026/27 annual international tuition. All 21 have conditional actual offer-letter award scope and offer-letter-specific deposit scope.',
            '- Scholarships require saved eligibility facts and the exact confirmed award amount. Published maxima are not automatic deductions. Eligibility questions/messages are retained for later scholarship-page integration; net tuition belongs on compare_tuition.',
            '- Three verified courses retain duration follow-ups: C_UK008_45, C_UK008_46 and C_UK008_49.',
            '- MA Social Work C_UK008_69 remains international-restricted. C_UK008_56 remains a retired duplicate; canonical ABA C_UK008_16 stays active and pending.',
            '- Four September 2027 undergraduate detail corrections used explicitly labelled, pinned UCAS captures after HTTP403; detail verification did not approve 2027/28 fees.',
            '- The 13 identity cases have no approved current mapping; Genomics MSc and Translation Studies MA have historical exact-award evidence only.',
            '- Missing evidence does not establish closure, duplicate identity or scholarship ineligibility. Reopen a case when its missing course/intake/mode/fee evidence or institutional confirmation becomes available.',
            '', '### All outstanding active fee reviews — reasons retained','']
    for row in report['records']:
        if row['status']=='review_required':lines.append('- **'+row['course_id']+' — '+row['title']+'** ['+row['review_category']+']: '+row['reason'])
    lines+=['','Audit file: `'+report['audit_path']+'`','',
            'Per-course historical reasons, source discrepancies, identity questions and saved audit follow-ups are retained in the audit JSON.',
            'Next UK university: '+str(report.get('next_university_id') or 'not identified')+' '+report.get('next_university_name','')+'.',END]
    section='\n'.join(lines)
    if START in text:
        a=text.index(START);b=text.index(END)+len(END);return text[:a]+section+text[b:]
    return text.rstrip()+'\n\n'+section+'\n'
