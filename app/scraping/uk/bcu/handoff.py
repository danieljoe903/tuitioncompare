"""BCU-only cumulative register update with backups and drift protection."""
import copy,hashlib,json,os,re
from pathlib import Path
UID='UK012'
PRIOR=['UK%03d'%i for i in range(1,12)]
START='<!-- university-audit:UK012:final:start -->'
END='<!-- university-audit:UK012:final:end -->'
def sha(blob):return hashlib.sha256(blob).hexdigest()
def validate_previous(previous,text):
    if not isinstance(previous,dict) or not isinstance(previous.get('universities'),dict):raise ValueError('Malformed combined JSON register; preserve and review it.')
    for uid in PRIOR:
        if not isinstance(previous['universities'].get(uid),dict) or not previous['universities'][uid] or uid not in text:raise ValueError('Previous eleven university entries, including Birkbeck, BIMM, Bangor and Bath Spa, must exist in both registers.')

def merge_json(previous,report):
    if not isinstance(previous,dict) or not isinstance(previous.get('universities'),dict) or any(not previous['universities'].get(uid) for uid in PRIOR):raise ValueError('Previous eleven JSON entries are required.')
    result=copy.deepcopy(previous);result['universities'][UID]={'audit_path':report['audit_path'],'audit_timestamp':report['audit_timestamp'],'report':report};result.update(updated_at=report['generated_at'],database_changes=False)
    if any(result['universities'].get(uid)!=entry for uid,entry in previous['universities'].items() if uid!=UID):raise ValueError('Another university entry changed.')
    return result

def cell(x):return str(x).replace('|','/').replace('\n',' ')
def section(r):
    s=r['summary'];lines=[START,'## UK — Birmingham City University (UK012): final saved-data audit','','Generated: '+r['generated_at'],'','Status: **reviewed with outstanding cases**. All 176 active pending reviews retain their reasons and required evidence.','','| Measure | Audited count |','|---|---:|']
    for k,v in s.items():
        if isinstance(v,int) and not isinstance(v,bool):lines.append('| '+k.replace('_',' ')+' | '+str(v)+' |')
    lines+=['','### Retained fees and current availability','','Five January 2027 receipts are retained: four standard one-year MSc scopes at GBP18,970 and a 15-month MBA at GBP20,370, annual 2026/27 entry-year tuition. These are not guaranteed whole-programme totals. All require exact applicant-category and evidence checks. The public comparison count above uses the actual Lagos date without applicant confirmations; it is not an assertion that five applicant routes are unconditionally open.','','The audit re-ran '+str(r['validation']['total_real_comparison_api_calls'])+' real comparison API scenarios, '+str(r['validation']['evidence_and_source_tests'])+' evidence/source tests and current-date public checks. Receipt-date regressions do not renew sources. No live source refresh or database writes occurred.','','### Outstanding groups','','| Group | Active records |','|---|---:|']
    for k,v in r['pending_groups'].items():lines.append('| '+cell(k.replace('_',' '))+' | '+str(v)+' |')
    lines+=['','### All 176 outstanding cases','']
    for x in r['outstanding_cases']:lines.append('- **'+cell(x['course_id']+' — '+x['stored_title'])+'**: '+cell(x['reason'])+' Required evidence: '+cell(x['next_action']))
    lines+=['','### Retired aliases and recovery','']
    for x in r['retired_duplicates']:lines.append('- '+x['duplicate_course_id']+' remains inactive; canonical '+x['canonical_course_id']+' remains active. Original financial/source/history rows and IDs are retained. Canonical subject classification changes: '+str(x['canonical_field_changes'])+'.')
    lines+=['','Recovery receipt: `'+r['retirement']['original_recovery_receipt']+'`. Restore remains a separate guarded action; import guards remain installed.','','### Funding and follow-up','','- Scholarship questions, answers and conditional policy messages remain saved for the Scholarship page; no comparison-page questions are added.','- Net tuition deducts only a confirmed applicable award for the exact scope; an advertised award is not an applicant deduction. Unknown deposit amount/deadline stays unknown, not zero. A deposit is a tuition credit, not an additional tuition charge.','- Seventy September fee observations and one fee TBC remain documentary findings; 67 direct options, two UCAS links and two interest-only options do not establish individual international application windows. Captured BCU guidance says September 2027 dates are to be published in February 2027; this audit did not recheck that page.','- Fifteen correction candidates remain held. The nine former uncertain mappings have six supported links and three still unconfirmed; qualification/revalidation and teaching-site/delivery conflicts remain explicit. The May masters-stage option does not inherit a January or September window or a full-MSc total.','- Candidate international-unavailability observations remain evidence attached to the mapped candidate pages. They are not new persisted restriction classifications or fee verification. Missing admissions pages are not permanent-closure findings.','- January application dates remain category-specific; review the saved deadlines and individual offer before quoting. No unknown applicant category gets a default deadline.','- Recheck source receipts and documentary reviews by their own expiry dates. Scheduler and later Scholarship-page implementation remain deferred until UK reviews are complete.','','Full original assessments, later resolution holds, source metadata, funding ledgers/questions and database snapshot are retained in the JSON audit.','','Audit: `'+r['audit_path']+'`','','Next UK university from the current database: '+str(r.get('next_university_id') or 'none identified')+' '+r.get('next_university_name','')+'.',END]
    return '\n'.join(lines)

def merge_register(text,previous,r):
    validate_previous(previous,text)
    eol='\r\n' if '\r\n' in text else '\n';block=section(r).replace('\n',eol)
    if START in text or END in text:
        if text.count(START)!=1 or text.count(END)!=1 or text.index(START)>text.index(END):raise ValueError('Malformed BCU final section markers; preserve existing files.')
        a=text.index(START);b=text.index(END)+len(END);text=text[:a]+block+text[b:]
    else:
        if re.search(r'^#{1,4} .*UK012.*(?:final|reviewed with outstanding)',text,re.M|re.I):raise ValueError('Unmarked existing final BCU section requires review; no duplicate append.')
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
        if 'BCU' not in cells[5]:cells[5]=cells[5].rstrip()+'; BCU reviewed with outstanding cases '
        ending='\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
        lines[i]='|'.join(cells)+ending;found.append(total)
    if len(found)!=1:raise ValueError('Expected exactly one existing UK summary row.')
    text=''.join(lines)
    if new_count!=old_count:text=text.replace('The '+str(found[0]-old_count)+' UK universities are a pending queue','The '+str(found[0]-new_count)+' UK universities are a pending queue')
    return text

# Share the existing writer/lock so this command cooperates with prior handoffs.
from app.scraping.uk.birkbeck.handoff import write_registers
from app.scraping.uk.birkbeck.handoff import require_no_pending_update as prior_pending

def require_no_pending_update(base):
    prior_pending(base)
    for p in Path(base).glob('bcu-handoff-*/register-update.json'):
        try:r=json.loads(p.read_text(encoding='utf-8'))
        except (OSError,ValueError) as exc:raise ValueError('Unreadable BCU register journal: '+str(p)) from exc
        if r.get('state') not in {'applied','rolled_back'}:raise ValueError('A previous BCU register update needs recovery review: '+str(p))
