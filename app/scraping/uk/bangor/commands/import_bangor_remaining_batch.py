"""Audited combined remaining-course import and conditional award/deposit scope extension."""
import hashlib,json,re
from pathlib import Path
from decimal import Decimal
import requests
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bangor.calculation import IDS,OWNER,AWARD_SOURCE,PAYMENT_SOURCE
from app.scraping.uk.bangor.commands.import_bangor_january_two import make_rule,policy
from app.scraping.uk.bangor.remaining_bulk_plan import FEE_PLANS,DETAIL_PLAN
ROWS=[{'course_id':f['course_id'],'title':f['title'],'proposed':{'course_url':f['course_url'],'start_month':'January','start_year':2027,'duration':'1 Year','study_mode':'full_time','academic_year':'2026/27','fee_basis':'annual_tuition','tuition_fee':f['amount'],'currency':'GBP'},'band':f['band'],'source_discrepancy':f['note'],'fee_assessment':'Published January 2027 subject-band inference; not an individual quotation.','scholarship':'Exact applicable applicant offer-letter award and facts required.','deposit':'Offer-letter specific, subject to applicant assessment.'} for f in FEE_PLANS]
NEW={f['course_id'] for f in FEE_PLANS}
FEE='https://www.bangor.ac.uk/international/fees'
JAN='https://www.bangor.ac.uk/international/courses/january-start'
PG_NAME='Bangor International Scholarship — PG January 2027 — actual award'
def clean(x):return json.loads(json.dumps(x,cls=DjangoJSONEncoder,sort_keys=True))
def money(x):return str(Decimal(str(x)).quantize(Decimal('.01')))
def norm(x):return ' '.join(x.casefold().split())
class Command(BaseCommand):
 help='Preview/apply supported corrections from the full 60-course review, actual-amount award scope and offer-letter deposit scope.'
 def add_arguments(self,p):
  p.add_argument('--apply',action='store_true');p.add_argument('--accept-intake-change',action='store_true')
  p.add_argument('--source-dir',help='Reuse an earlier remaining-batch import sources folder, including manifest.json, instead of fetching sources.')
 def handle(self,*args,**o):
  if o['apply'] and not o['accept_intake_change']:raise CommandError('Use --accept-intake-change for the reviewed January 2027 intake corrections.')
  if not NEW<=set(IDS):raise CommandError('Run connect_remaining_batch.py --apply first.')
  if len(ROWS)!=2 or {x['course_id'] for x in ROWS}!=NEW:raise CommandError('Unexpected remaining-batch preview definitions.')
  root=Path(settings.BASE_DIR);folder=root/'logs/bangor'/('remaining-batch-import-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True)
  source_dir=folder/'sources';source_dir.mkdir()
  urls=list(dict.fromkeys([FEE,JAN,AWARD_SOURCE,PAYMENT_SOURCE,DETAIL_PLAN['course_url']]+[x['proposed']['course_url'] for x in ROWS]));pages={};manifest={}
  reuse=Path(o['source_dir']) if o.get('source_dir') else None
  cached=json.loads((reuse/'manifest.json').read_text(encoding='utf-8')) if reuse else {}
  for i,url in enumerate(urls):
   try:
    if reuse:
     meta=cached[url];name=meta['file']
     if Path(name).name!=name:raise ValueError('Invalid capture name')
     raw=(reuse/name).read_bytes()
     if hashlib.sha256(raw).hexdigest()!=meta['sha256']:raise ValueError('Capture hash mismatch')
    else:
     response=requests.get(url,timeout=45);response.raise_for_status();raw=response.content
    name='page-%02d.html'%i;(source_dir/name).write_bytes(raw)
    pages[url]=BeautifulSoup(raw,'html.parser');manifest[url]={'file':name,'sha256':hashlib.sha256(raw).hexdigest()}
   except Exception as exc:raise CommandError('Source capture failed for '+url+': '+str(exc)) from exc
  (source_dir/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
  jt=norm(pages[JAN].get_text(' ',strip=True))
  if '2027' not in jt or any(norm(x['title'].removeprefix('MSc ')) not in jt for x in ROWS):raise CommandError('January 2027 list no longer supports both fee routes.')
  bands={}
  for table in pages[FEE].find_all('table'):
   trs=table.find_all('tr')
   if not trs:continue
   headers=[norm(c.get_text(' ',strip=True)) for c in trs[0].find_all(['th','td'])]
   if not any('postgraduate taught' in c for c in headers):continue
   col=next((j for j,c in enumerate(headers) if 'january 2027' in c),None)
   if col is None:continue
   for tr in trs[1:]:
    cells=[c.get_text(' ',strip=True) for c in tr.find_all(['th','td'])]
    for item in ROWS:
     if cells and norm(cells[0]).rstrip('* ').strip()==norm(item['band']) and len(cells)>col:
      bands.setdefault(item['band'],[]).append(re.sub(r'[^0-9.]','',cells[col]))
  for item in ROWS:
   if bands.get(item['band'])!=[str(int(Decimal(item['proposed']['tuition_fee'])))]:raise CommandError('January subject band changed or is ambiguous: '+item['band'])
  biology=norm(pages[DETAIL_PLAN['course_url']].get_text(' ',strip=True))
  if '2027 entry' not in biology or 'september' not in biology or '1 year' not in biology:raise CommandError('Biology September 2027 detail evidence changed.')
  for item in ROWS:
   text=norm(pages[item['proposed']['course_url']].get_text(' ',strip=True))
   if norm(item['title'].removeprefix('MSc ')) not in text or not ('full time' in text or 'full-time' in text):raise CommandError('Course award/mode evidence requires review.')
  for url in (AWARD_SOURCE,PAYMENT_SOURCE):
   text=norm(pages[url].get_text(' ',strip=True))
   if 'offer letter' not in text:raise CommandError('Offer-letter policy wording changed: '+url)
  report={'university_id':'UK008','importer':'bangor_remaining_bulk_import_v1','database_changes':False,'sources':manifest,'courses':[]}
  with transaction.atomic():
   plans=[]
   for item in ROWS:
    cid=item['course_id'];proposed=item['proposed']
    if proposed['tuition_fee'] not in ('19000.00','22500.00') or proposed['academic_year']!='2026/27' or proposed['start_year']!=2027 or proposed['start_month']!='January':raise CommandError('Preview definition differs from reviewed plan.')
    c=Course.objects.select_for_update().get(pk=cid,university_id='UK008',is_active=True)
    ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
    if norm(c.title)!=norm(item['title']) or c.level not in ('PG','PGT') or len(ts)!=1 or ts[0].currency!='GBP':raise CommandError(cid+': identity or international tuition requires review.')
    t=ts[0]
    if t.scholarship_source_id is not None:raise CommandError(cid+': linked legacy award needs review.')
    source=TuitionSource.objects.select_for_update().filter(tuition=t).first()
    if source and (not isinstance(source.raw_fees,dict) or source.raw_fees.get('importer')!=OWNER):raise CommandError(cid+': another workflow owns the fee source.')
    desired={k:proposed[k] for k in ('start_month','start_year','duration','course_url')};desired['intake_months']='January'
    raw={'importer':OWNER,'verified':True,'remaining_bulk_review':True,'academic_year':'2026/27','currency':'GBP','fee_amount':proposed['tuition_fee'],'fee_basis':'annual_tuition','course_url':desired['course_url'],'location':c.location,'course_kind':'postgraduate_taught','study_mode':'full_time','duration_evidence':'individual_course_text','source_discrepancy':item['source_discrepancy'],'fee_note':item['fee_assessment'],'scholarship_note':item['scholarship'],'deposit_note':item['deposit'],'evidence_sha256':{u:v['sha256'] for u,v in manifest.items()}}
    defaults={'academic_year':'2026/27','source_url':FEE,'source_course_code':c.ucas_cao_code or '', 'source_course_name':c.title,'fee_basis':'annual_tuition','student_contribution':None,'published_total':None,'raw_fees':raw}
    before={'course':{k:getattr(c,k) for k in desired},'tuition_fee':money(t.tuition_fee),'scholarship':money(t.scholarship),'tuition_deposit':str(t.tuition_deposit) if t.tuition_deposit is not None else None,'source':{k:getattr(source,k) for k in defaults} if source else None}
    after={'course':desired,'tuition_fee':proposed['tuition_fee'],'scholarship':'0.00','tuition_deposit':before['tuition_deposit'],'source':defaults}
    # Content hashes are evidence history; identical reviewed fields do not force repeated writes when pages change only navigation.
    def semantic(x):
     y=clean(x)
     if y['source']:y['source']['raw_fees'].pop('evidence_sha256',None)
     return y
    changed=semantic(before)!=semantic(after)
    plans.append((c,t,defaults,before,after,changed));report['courses'].append({'course_id':cid,'changed':changed,'before':clean(before),'after':clean(after)})
   dc=Course.objects.select_for_update().get(pk=DETAIL_PLAN['course_id'],university_id='UK008',is_active=True)
   if dc.title!=DETAIL_PLAN['title'] or dc.level not in ('PG','PGT'):raise CommandError('Biology title differs from the reviewed route.')
   dts=list(Tuition.objects.select_for_update().filter(course=dc,residency='INTL'))
   if len(dts)!=1:raise CommandError('Expected one Biology international tuition row for the detail audit.')
   dt=dts[0];desired_detail={k:v for k,v in DETAIL_PLAN.items() if k not in ('course_id','title')}
   dbefore={k:getattr(dc,k) for k in desired_detail};detail_changed=dbefore!=desired_detail
   money_snapshot={'tuition_fee':str(dt.tuition_fee),'scholarship':str(dt.scholarship),'tuition_deposit':str(dt.tuition_deposit) if dt.tuition_deposit is not None else None,'currency':dt.currency}
   report['course_detail_only']={'course_id':dc.pk,'changed':detail_changed,'before':dbefore,'after':desired_detail,'money_unchanged':money_snapshot,'reason':'September 2027 route details supported; 2027/28 fee and award remain unverified. No policy scope added.'}
   award=Scholarship.objects.select_for_update().get(university_id='UK008',name=PG_NAME)
   rule=ScholarshipRule.objects.select_for_update().get(scholarship=award)
   expected=make_rule();old=rule.rules
   if not isinstance(old,dict):raise CommandError('Malformed existing award rule.')
   comparable={**old,'conditions':expected['conditions']}
   old_conditions=old.get('conditions',{})
   if not rule.verified or rule.source_url!=AWARD_SOURCE or comparable!=expected or set(old_conditions)!={'course_id','fee_status'} or old_conditions['fee_status']!=['INTL'] or not set(old_conditions['course_id'])<=set(IDS):raise CommandError('Existing award rule differs from supported state.')
   new_rule={**old,'conditions':{**old_conditions,'course_id':sorted(set(old_conditions['course_id'])|NEW)}}
   p=DepositPolicy.objects.select_for_update().get(university_id='UK008',academic_year='2026/27')
   expected_policy=policy()
   if not isinstance(p.rules,dict) or not p.verified or p.currency!='GBP' or p.source_url!=PAYMENT_SOURCE or {**p.rules,'course_ids':expected_policy['course_ids']}!=expected_policy or not set(p.rules.get('course_ids',[]))<=set(IDS):raise CommandError('Existing deposit policy differs from supported state.')
   new_policy={**p.rules,'course_ids':sorted(set(p.rules['course_ids'])|NEW)}
   rc=rule.rules!=new_rule;pc=p.rules!=new_policy
   if o['apply']:
    for c,t,defaults,before,after,changed in plans:
     if not changed:continue
     for k,v in after['course'].items():setattr(c,k,v)
     c.save(update_fields=[*after['course'],'updated_at'])
     t.tuition_fee=Decimal(after['tuition_fee']);t.scholarship=Decimal('0');t.save(update_fields=['tuition_fee','scholarship'])
     TuitionSource.objects.update_or_create(tuition=t,defaults=defaults)
     TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.pk,residency='INTL',before=clean(before),after=clean(after))
    if detail_changed:
     for k,v in desired_detail.items():setattr(dc,k,v)
     dc.save(update_fields=[*desired_detail,'updated_at'])
     TuitionUpdateAudit.objects.create(tuition=dt,course_identifier=dc.pk,residency='INTL',before=clean({'course':dbefore,'money':money_snapshot}),after=clean({'course':desired_detail,'money':money_snapshot,'importer':'bangor_remaining_bulk_detail_v1','fee_verified':False}))
    if rc:rule.rules=new_rule;rule.reviewed_at=now();rule.save(update_fields=['rules','reviewed_at'])
    if pc:p.rules=new_policy;p.checked_at=now();p.save(update_fields=['rules','checked_at','updated_at'])
   report.update(changed_courses=sum(x[-1] for x in plans),rule_changed=rc,policy_changed=pc,database_changes=bool(o['apply']))
  report['detail_changes']=int(detail_changed)
  output=folder/'reconciliation.json';output.write_text(json.dumps(report,indent=2),encoding='utf-8')
  self.stdout.write('Course changes: %s; rule changes: %s; policy changes: %s'%(report['changed_courses'],int(rc),int(pc)))
  self.stdout.write('Electronic Engineering: GBP 22,500 including published bench fee; Public Health: GBP 19,000. Both annual January 2027 / 2026/27 subject-band fees. Biology September 2027 details only; tuition remains pending.')
  self.stdout.write('Confirmed saved offer-letter amount can be deducted on the scholarship page; missing confirmation or invalid amount blocks deduction. Deposit remains offer-letter specific.')
  self.stdout.write('Legacy discounts cleared with audit on apply. Numeric deposits and EU tuition preserved.')
  self.stdout.write('Report: '+str(output));self.stdout.write('Applied.' if o['apply'] else 'Preview only. No database records changed.')
