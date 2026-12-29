"""Apply two previewed MBA routes and extend Bangor's reviewed policies."""
import hashlib,json,re
from pathlib import Path
from decimal import Decimal
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bangor.calculation import IDS,UG_IDS,MBA_IDS,OWNER,AWARD_SOURCE,PAYMENT_SOURCE,QUESTIONS
from app.scraping.uk.bangor.commands.import_bangor_january_two import make_rule as ug_rule,policy as ug_policy
FEE='https://www.bangor.ac.uk/international/fees'
ROUTES={'C_UK008_38':('MBA Banking and Finance','banking-and-finance-mba','Banking and Finance MBA','N3AD','6b5f66ac1e5f9dfc17e6baa391f5567668656e5ef140e51efb3df1fa0d5e23f6'),'C_UK008_39':('MBA International Business','international-business-mba','International Business MBA','N1AF','c5ae1e1746c7923822e4e1298e3a951a9d47d3256bdb3ae47855974f2ea255a6')}
# A source course code is optional here; the capture does not establish a UCAS code for every variant.
def canonical(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder,sort_keys=True))
def money(v):return str(Decimal(str(v or 0)).quantize(Decimal('.01')))
def pg_rule():
 r=ug_rule();r['conditions']={'course_id':sorted(MBA_IDS|{'C_UK008_13','C_UK008_25','C_UK008_50','C_UK008_46','C_UK008_49','C_UK008_24','C_UK008_45','C_UK008_36','C_UK008_37','C_UK008_66','C_UK008_67'}),'fee_status':['INTL']};return r
def expanded_policy():
 p=ug_policy();p['course_ids']=sorted(IDS);return p
def verify(p,folder):
 name=p.get('file','')
 if not name or Path(name).name!=name or p.get('http_status')!=200:raise CommandError('Source capture invalid.')
 try:raw=(folder/name).read_bytes()
 except OSError as exc:raise CommandError('Source capture missing: '+name) from exc
 if hashlib.sha256(raw).hexdigest()!=p.get('sha256'):raise CommandError('Source hash mismatch: '+name)
class Command(BaseCommand):
 help='Preview/apply Bangor January MBA tuition and extend conditional award/deposit scopes.'
 def add_arguments(self,p):p.add_argument('--preview');p.add_argument('--apply',action='store_true')
 def handle(self,*args,**o):
  root=Path(settings.BASE_DIR)
  if o.get('preview'):path=Path(o['preview']);path=path if path.is_absolute() else root/path
  else:
   files=sorted((root/'logs/bangor').glob('january-mba-preview-*/preview.json'))
   if not files:raise CommandError('Run preview_bangor_january_mbas first.')
   path=files[-1]
  preview=json.loads(path.read_text(encoding='utf-8-sig'))
  if preview.get('university_id')!='UK008' or preview.get('blocked') or {p['course_id'] for p in preview.get('proposals',[])}!=MBA_IDS:raise CommandError('Expected unblocked two-record MBA preview.')
  ep=Path(preview['evidence_path']);op=Path(preview['original_evidence_path'])
  ep=ep if ep.is_absolute() else root/ep;op=op if op.is_absolute() else root/op
  evidence=json.loads(ep.read_text(encoding='utf-8-sig'));original=json.loads(op.read_text(encoding='utf-8-sig'))
  if evidence.get('university_id')!='UK008' or original.get('university_id')!='UK008':raise CommandError('Wrong university source.')
  fee=next(p for p in original['pages'] if p['source_url']==FEE);verify(fee,op.parent)
  tables=[t for t in fee['tables'] if t and 'Postgraduate Taught' in ' '.join(t[0]) and 'January 2027' in ' '.join(t[0])]
  if len(tables)!=1:raise CommandError('January 2027 fee table not unique.')
  col=next(i for i,v in enumerate(tables[0][0]) if 'January 2027' in v);mba=[r for r in tables[0] if r and r[0]=='MBA']
  if len(mba)!=1 or mba[0][col].replace(',','').strip()!='£20500':raise CommandError('MBA fee changed or unavailable.')
  pages={p['source_url']:p for p in evidence['pages']}
  for row in preview['proposals']:
   cid=row['course_id'];title,slug,heading,code,digest=ROUTES[cid];url='https://www.bangor.ac.uk/courses/postgraduate-taught/'+slug
   p=pages.get(url)
   if not p:raise CommandError(cid+': course evidence missing.')
   verify(p,ep.parent);h=' '.join(p.get('heading','').split());t=' '.join(p.get('text','').split())
   if p['sha256']!=digest or row['source_sha256']!=digest or row['fee_source_sha256']!=fee['sha256'] or row['source_url']!=url or row['fee_source']!=FEE:raise CommandError(cid+': preview source differs.')
   if heading.casefold() not in h.casefold() or 'January 2027' not in h or not re.search(r'Qualification\s+MBA\b',t,re.I) or not re.search(r'Duration\s+1\s+year',t,re.I) or not re.search(r'Study Mode\s+Full Time',t,re.I):raise CommandError(cid+': route or intake not verified.')
   expected=dict(start_month='January',start_year=2027,duration='1 Year',course_url=url,tuition_fee='20500.00',currency='GBP',academic_year='2026/27',fee_basis='annual_tuition',study_mode='full_time')
   if row['proposed']!=expected or row['before']['title']!=title or row['before']['level']!='PG' or row['before']['start_month']!='January':raise CommandError(cid+': preview data changed.')
  report=dict(university_id='UK008',courses=[])
  with transaction.atomic():
   plans=[]
   for row in preview['proposals']:
    cid=row['course_id'];title,slug,heading,code,digest=ROUTES[cid];url=row['source_url'];c=Course.objects.select_for_update().get(university_id='UK008',course_id=cid)
    ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
    if len(ts)!=1:raise CommandError(cid+': expected one international tuition.')
    t=ts[0];ss=list(TuitionSource.objects.select_for_update().filter(tuition=t))
    if len(ss)>1:raise CommandError(cid+': multiple tuition sources.')
    src=ss[0] if ss else None;owned=bool(src and isinstance(src.raw_fees,dict) and src.raw_fees.get('importer')==OWNER)
    if src and not owned:raise CommandError(cid+': existing source belongs to another workflow.')
    desired=dict(start_year=2027,start_month='January',intake_months='January',duration='1 Year',course_url=url)
    keys=set(desired)|{'title','level','location','is_active'};before_c={k:getattr(c,k) for k in keys}
    b=row['before']; expected={k:(b[k] if k in b else getattr(c,k)) for k in keys};expected.update(desired if owned else {})
    if before_c!=expected or c.title!=title or c.level!='PG' or not c.is_active or t.currency!='GBP':raise CommandError(cid+': course changed since preview.')
    if money(t.tuition_fee)!=('20500.00' if owned else money(b['tuition_fee'])) or money(t.scholarship)!=('0.00' if owned else money(b['stored_scholarship'])) or t.scholarship_source_id is not None:raise CommandError(cid+': tuition/award changed since preview.')
    raw=dict(importer=OWNER,verified=True,academic_year='2026/27',currency='GBP',fee_amount='20500.00',fee_basis='annual_tuition',course_url=url,location=c.location,course_kind='postgraduate_taught',source_sha256=fee['sha256'],course_sha256=digest,scholarship_note='Actual offer-letter award required.',deposit_note='Amount in offer letter; credited to tuition.')
    # Preserve existing UCAS code; do not infer one from a related route.
    defaults=dict(academic_year='2026/27',source_url=FEE,source_course_code=c.ucas_cao_code or '',source_course_name=title,fee_basis='annual_tuition',student_contribution=None,published_total=None,raw_fees=raw)
    before=dict(course=before_c,tuition_fee=money(t.tuition_fee),scholarship=money(t.scholarship),scholarship_source_id=t.scholarship_source_id,source={k:getattr(src,k) for k in defaults} if src else None)
    after=dict(course={**before_c,**desired},tuition_fee='20500.00',scholarship='0.00',scholarship_source_id=None,source=defaults)
    changed=canonical(before)!=canonical(after);plans.append((c,t,desired,defaults,before,after,changed));report['courses'].append(dict(course_id=cid,changed=changed,before=canonical(before),after=canonical(after)))
   name='Bangor International Scholarship — PG January 2027 — actual award'
   awards=list(Scholarship.objects.select_for_update().filter(university_id='UK008',name=name))
   if len(awards)>1:raise CommandError('Duplicate managed PG scholarship.')
   award=awards[0] if awards else None;rule=ScholarshipRule.objects.select_for_update().filter(scholarship=award).first() if award else None
   if award and (not rule or not isinstance(rule.rules,dict) or rule.rules.get('importer')!=OWNER):raise CommandError('PG scholarship ownership conflict.')
   desired_rule=pg_rule();rule_changed=not rule or not rule.verified or rule.source_url!=AWARD_SOURCE or rule.rules!=desired_rule
   policies=list(DepositPolicy.objects.select_for_update().filter(university_id='UK008',academic_year='2026/27'))
   if len(policies)!=1:raise CommandError('Expected existing reviewed Bangor 2026/27 deposit policy.')
   pol=policies[0]
   if not pol.verified or pol.currency!='GBP' or pol.source_url!=PAYMENT_SOURCE or pol.rules not in (ug_policy(),expanded_policy()):raise CommandError('Bangor deposit policy differs from reviewed state.')
   pol_changed=pol.rules!=expanded_policy()
   if o['apply']:
    for c,t,desired,defaults,before,after,changed in plans:
     if not changed:continue
     for k,v in desired.items():setattr(c,k,v)
     c.save(update_fields=[*desired,'updated_at']);t.tuition_fee=Decimal('20500');t.scholarship=0;t.scholarship_source_id=None;t.save(update_fields=['tuition_fee','scholarship','scholarship_source'])
     TuitionSource.objects.update_or_create(tuition=t,defaults=defaults);TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.course_id,residency='INTL',before=canonical(before),after=canonical(after))
    if rule_changed:
     if not award:award=Scholarship.objects.create(university_id='UK008',name=name,level='PG',eligibility='International fee status; self-funded or partially funded; actual award confirmed by Bangor.',award_type='Conditional tuition reduction',award_value='Actual amount in offer letter',currency='GBP',deadline=None,requirements='Bangor offer and actual award amount for this exact course and intake.',description='Discretionary postgraduate taught award; applicant amount confirmed by Bangor.',url=AWARD_SOURCE)
     ScholarshipRule.objects.update_or_create(scholarship=award,defaults={'verified':True,'source_url':AWARD_SOURCE,'rules':desired_rule,'reviewed_at':now()})
    if pol_changed:
     pol.rules=expanded_policy();pol.checked_at=now();pol.save(update_fields=['rules','checked_at','updated_at'])
   report.update(changed_courses=sum(p[-1] for p in plans),changed_items=sum(p[-1] for p in plans)+int(bool(rule_changed))+int(bool(pol_changed)),database_changes=bool(o['apply']),scholarship_rule=desired_rule,deposit_policy=expanded_policy(),preview_path=str(path))
  folder=root/'logs/bangor'/('january-mba-import-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);out=folder/'reconciliation.json';out.write_text(json.dumps(report,cls=DjangoJSONEncoder,indent=2),encoding='utf-8')
  self.stdout.write('Course changes: '+str(report['changed_courses'])+'; total changed items: '+str(report['changed_items']))
  self.stdout.write('January 2027 MBA: GBP 20,500 annual, one year full-time. Actual scholarship amount and deposit require offer-letter confirmation.')
  self.stdout.write('Report: '+str(out));self.stdout.write('Applied.' if o['apply'] else 'Preview only. No database records changed.')
