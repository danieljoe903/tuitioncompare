"""Build exact-route annual tuition proposals; never changes database records."""
import json,re
from collections import Counter
from decimal import Decimal
from pathlib import Path
def select_fee(row,evidence):
    route=row['candidate_routes'][0]
    q=row['stored_title'].split()[0]
    foundation='Foundation Year' in row['stored_title']
    blocks=[]
    for b in evidence.get('fee_blocks',[]):
        h=b['heading'];t=b['text']
        if 'full-time' not in h or 'on campus' not in h:continue
        if ('Foundation Year' in h)!=foundation:continue
        if 'Placement' in h or 'with Internship' in h:continue
        if '/postgraduate/' in row['course_url'] and not h.startswith(q+':'):continue
        if '/undergraduate/' in row['course_url'] and not h.startswith(route['source_duration']):continue
        if f'{route["start_month"]} {route["start_year"]}' not in t:continue
        if not re.search(r'Academic year 2027[-/]28',t):continue
        # Ignore funding prose after the annual inflation statement.
        t=t.split('Students are charged')[0].strip()
        lines=[x for x in t.splitlines() if re.match(r'Full-time international students(?:, Year 1)?:',x)]
        if len(lines)!=1:continue
        m=re.fullmatch(r'Full-time international students(?:, Year 1)?: £([\d,]+(?:\.\d{2})?) per year',lines[0])
        if m:blocks.append((b['heading'],t,m.group(1).replace(',','')))
    if evidence.get('error') or len(blocks)!=1:
        return {'status':'fee_scope_unresolved','reason':f'Expected one exact annual international fee block; found {len(blocks)}.','amount':None}
    h,t,amount=blocks[0]
    return {'status':'supported_fee_proposal','amount':f'{Decimal(amount):.2f}','currency':'GBP','fee_basis':'annual_tuition','academic_year':'2027/28','applicant_fee_status':'international','study_mode':'full_time','delivery':'on_campus','start_month':route['start_month'],'start_year':route['start_year'],'source_duration':route['source_duration'],'quoted_study_year':1,'course_total':None,'continuing_year_fees_guaranteed':False,'foundation_year':foundation,'source_heading':h,'source_fee_block':t,'source_url':evidence['url'],'source_sha256':evidence['sha256'],'evidence_file':evidence['html_file']}

