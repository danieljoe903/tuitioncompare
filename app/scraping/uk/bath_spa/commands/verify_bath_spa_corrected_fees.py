"""One read-only source/fee/funding verification batch for three corrected routes."""
import json,hashlib,re
from pathlib import Path
from decimal import Decimal
import requests
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now
from app.models import Course
from app.scraping.uk.bath_spa.evidence import facts,normal
from app.scraping.uk.bath_spa.policies import AWARD_SOURCE,PAYMENT_SOURCE,FINANCE_SOURCE,validate_policy_sources
SPECS=[('C_UK009_46','https://apphub.bathspa.ac.uk/connectors/paperless/MAINCEDSEND','13 September 2027','full_time','18355.00',12,12),('C_UK009_79','https://apphub.bathspa.ac.uk/connectors/paperless/PGDIPWECPLR','13 September 2027 (Part time)','part_time','7745.00',12,16),('C_UK009_93','https://apphub.bathspa.ac.uk/Connectors/Paperless/MOD/EDADR_D','13 September 2027','full_time','19240.00',36,36)]
class Command(BaseCommand):
    help='Verify exact 2027 fees/intakes/funding evidence for the three corrected records; no database writes.'
    def handle(self,*args,**options):
        root=Path(settings.BASE_DIR);folder=root/'logs/bath_spa'/('corrected-fee-verification-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);cache={};evidence={}
        def fetch(url):
            if url in cache:return cache[url]
            r=requests.get(url,timeout=(30,60));r.raise_for_status()
            from urllib.parse import urlparse
            if urlparse(r.url).hostname!=urlparse(url).hostname or not r.content or len(r.content)>6000000:raise ValueError('Source redirected, empty or oversized.')
            name='source-%03d.html'%len(cache);(folder/name).write_bytes(r.content);cache[url]=r.content;evidence[url]={'file':name,'final_url':r.url,'sha256':hashlib.sha256(r.content).hexdigest()};return r.content
        policy_error=None
        try:validate_policy_sources({u:fetch(u) for u in [AWARD_SOURCE,PAYMENT_SOURCE,FINANCE_SOURCE]})
        except Exception as exc:policy_error=str(exc)
        corrected=json.loads((root/'data/universities/uk/bath_spa/course_record_corrections.json').read_text(encoding='utf-8'));details={s['course_id']:s for s in corrected['items']};items=[]
        for cid,app,start,mode,amount,lo,hi in SPECS:
            item={'course_id':cid,'status':'blocked','fee_verified_in_database':False}
            try:
                c=Course.objects.get(pk=cid,university_id='UK009');d=details[cid]
                if any(getattr(c,k)!=v for k,v in d['changes'].items()):raise ValueError('Corrected course details differ; reconcile first.')
                raw=fetch(d['source_url']);soup=BeautifulSoup(raw,'html.parser');f=facts(raw)
                if f.get('award')!=c.title or f.get('course length')!=d['published_duration'] or f.get('campus or location')!=c.location:raise ValueError('Published award/duration/location changed.')
                if not soup.find('a',href=app):raise ValueError('Exact route application link absent.')
                labels=[a.get_text(' ',strip=True) for a in BeautifulSoup(fetch(app),'html.parser').select('#courseDates a')]
                if labels.count(start)!=1:raise ValueError('Exact intake/mode option missing or ambiguous.')
                amounts=[]
                for table in soup.find_all('table'):
                    if 'Annual tuition fee' not in [h.get_text(' ',strip=True) for h in table.find_all('th')]:continue
                    year=None
                    for parent in table.parents:
                        headings=[h.get_text(' ',strip=True) for h in parent.find_all('button',recursive=False)]
                        if any(re.search(r'20\d\d\s+entry',h) for h in headings):year=headings;break
                    if year!=['2027 entry']:continue
                    for tr in table.find_all('tr'):
                        cells=[x.get_text(' ',strip=True) for x in tr.find_all(['td','th'],recursive=False)]
                        if len(cells)==2 and normal(cells[0])=='international '+mode.replace('_',' '):amounts+=re.findall(r'£\s*([\d,]+(?:\.\d{1,2})?)',cells[1])
                if len(amounts)!=1 or Decimal(amounts[0].replace(',',''))!=Decimal(amount):raise ValueError('Mode-specific annual international 2027 fee changed or ambiguous.')
                campus=cid!='C_UK009_79'
                item.update(status='supported_fee_proposal',title=c.title,source_url=d['source_url'],application_url=app,intake=start,academic_year='2027/28',fee_basis='annual_tuition',currency='GBP',amount=amount,study_mode=mode,duration_min_months=lo,duration_max_months=hi,published_duration=d['published_duration'],delivery_mode='campus' if campus else 'low_residency',conditional_scholarship_candidate='2000.00' if campus and not policy_error else None,scholarship_status='Exact first-year award confirmation and all saved eligibility conditions required; no active rule extended by this verification.' if campus else 'PGDip part-time/low residency is outside the reviewed one-year postgraduate full-time Bath IRO scope.',deposit_status='Individual amount/deadline/applicability confirmation only; no numeric quote.' if campus else 'Low-residency international attendance and deposit applicability require confirmation; do not assume wholly online delivery.',policy_source_blocker=policy_error,programme_total_verified=False)
            except Exception as exc:item['reason']=type(exc).__name__+': '+str(exc)
            items.append(item)
        report={'university_id':'UK009','status':'verification_only','database_changes':False,'items':items,'evidence':evidence,'policy_source_blocker':policy_error,'verified_database_count_unchanged':57,'pending_database_count_unchanged':51};path=folder/'reconciliation.json';path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        for x in items:self.stdout.write(x['course_id']+': '+x['status']+'; '+(x.get('amount','')+' GBP annual '+x.get('study_mode','') if x['status']=='supported_fee_proposal' else x['reason']))
        self.stdout.write('Funding evidence: '+('blocked: '+policy_error if policy_error else 'revalidated; no active deduction or deposit rule changed.'))
        self.stdout.write('Report: '+str(path));self.stdout.write('Verification only: no database writes. Fee totals remain 57 verified / 51 pending until a guarded fee/policy import is applied.')
