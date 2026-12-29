"""Capture missing Bangor candidate pages and targeted catalogue searches, read-only."""
import hashlib,json,re
from pathlib import Path
from urllib.parse import urlencode
import requests
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now
from app.scraping.uk.bangor.commands.inspect_bangor_sources import fetch,links_from,official,course_link

class Command(BaseCommand):
    help='Collect missing Bangor candidate evidence and search unmatched courses. No mappings approved or database writes.'
    def add_arguments(self,p):
        p.add_argument('--evidence',help='Existing source-review.json; newest by default.')
        p.add_argument('--max-pages',type=int,default=100,help='Maximum pages to fetch, 1–200.')
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);limit=options['max_pages']
        if not 1<=limit<=200:raise CommandError('--max-pages must be between 1 and 200.')
        if options.get('evidence'):
            path=Path(options['evidence']);path=path if path.is_absolute() else root/path
        else:
            files=sorted((root/'logs/bangor').glob('source-review-*/source-review.json'))
            if not files:raise CommandError('Bangor source review not found.')
            path=files[-1]
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if data.get('university_id')!='UK008' or not isinstance(data.get('courses'),list):raise CommandError('Expected Bangor source review.')
        existing={p['source_url'] for p in data.get('pages',[]) if p.get('http_status')==200}
        remaining=[r for r in data['courses'] if r['database_course']['course_id'] not in {'C_UK008_26','C_UK008_27'}]
        if len(remaining)!=78:raise CommandError('Expected 78 remaining Bangor records in the evidence snapshot.')
        requests_by_url={}
        def add(url,cid,kind):
            if not official(url):return
            row=requests_by_url.setdefault(url,{'url':url,'course_ids':[],'kinds':[]})
            if cid not in row['course_ids']:row['course_ids'].append(cid)
            if kind not in row['kinds']:row['kinds'].append(kind)
        for r in remaining:
            c=r['database_course'];cid=c['course_id'];candidates=r.get('candidates',[])
            if not candidates:
                title=re.sub(r'\b(?:BSc|BA|BEng|LLB|MSc|MA|MBA|MRes|MPhil|PhD|Hons|Research)\b',' ',c['title'],flags=re.I)
                title=' '.join(re.sub(r'[^\w\s]',' ',title).split())
                add('https://www.bangor.ac.uk/courses?'+urlencode({'term':title}),cid,'unmatched_course_search')
            for candidate in candidates:
                url=candidate.get('source_url','')
                if url and url not in existing:add(url,cid,'uncaptured_candidate')
        queue=list(requests_by_url.values());folder=root/'logs/bangor'/('missing-evidence-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
        pages=[];issues=[];seen=set()
        with requests.Session() as session:
            session.headers['User-Agent']='UniversityTuitionCompare targeted public evidence review/1.0'
            while queue and len(seen)<limit:
                item=queue.pop(0);url=item['url']
                if url in seen:continue
                seen.add(url);self.stdout.write('Reading: '+url)
                try:
                    status,actual,headers,raw,redirects=fetch(session,url)
                    suffix='.pdf' if raw.startswith(b'%PDF') else '.html';name=f'page-{len(pages)+1:03d}'+suffix
                    (folder/name).write_bytes(raw)
                    page=dict(requested_url=url,source_url=actual,http_status=status,redirects=redirects,file=name,sha256=hashlib.sha256(raw).hexdigest(),course_ids=item['course_ids'],kinds=item['kinds'])
                    if suffix=='.html':
                        soup=BeautifulSoup(raw,'html.parser');heading=soup.find('h1');links=links_from(soup,actual)
                        for el in soup(['script','style','nav','footer']):el.decompose()
                        page.update(heading=heading.get_text(' ',strip=True) if heading else '',text=' '.join(soup.get_text(' ',strip=True).split()),links=links)
                        # Search results remain candidates. Queue public course links only; no automatic mapping.
                        if 'unmatched_course_search' in item['kinds']:
                            for link in links:
                                if course_link(link) and link['url'] not in existing and link['url'] not in seen and link['url'] not in requests_by_url:
                                    requests_by_url[link['url']]={'url':link['url'],'course_ids':item['course_ids'],'kinds':['search_result_candidate']};queue.append(requests_by_url[link['url']])
                    else:page.update(heading='PDF capture',text='',links=[]);issues.append({'source_url':url,'reason':'PDF saved; manual text extraction required.'})
                    pages.append(page)
                    if status!=200:issues.append({'source_url':url,'status':status,'reason':'Capture requires review; not proof of closure.'})
                except Exception as exc:
                    issues.append({'source_url':url,'reason':type(exc).__name__+': public capture failed or redirect blocked; no authentication attempted.'})
        report=dict(university_id='UK008',generated_at=now().isoformat(),database_changes=False,mappings_approved=False,
            original_evidence_path=str(path.resolve()),remaining_course_count=len(remaining),pages=pages,issues=issues,
            uncollected_requests=queue,notes=['All search links and similarity matches are candidates only.',
              'Review award, level, route, campus, intake, duration and exact fee year before any import.',
              'MRes and MPhil are distinct awards. An authentication redirect or 404 is not proof of closure.',
              'International scholarship is discretionary; use the actual offer-letter award, not an assumed minimum.',
              'Deposits are specified in the offer letter and may be subject to sponsorship or funding exceptions.'])
        output=folder/'evidence.json';output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        self.stdout.write(json.dumps({'remaining_records':len(remaining),'pages_collected':len(pages),'collection_issues':len(issues),'queued_pages_not_collected':len(queue)},indent=2))
        self.stdout.write('Report: '+str(output));self.stdout.write('Evidence only. No mappings approved or database records changed.')
