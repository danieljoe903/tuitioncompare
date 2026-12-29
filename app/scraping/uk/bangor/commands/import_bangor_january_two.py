"""Preview/apply reviewed Bangor January 2027 fees, scholarship and deposit."""
import hashlib,json
from pathlib import Path
from decimal import Decimal
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource,TuitionUpdateAudit,Scholarship,ScholarshipRule,DepositPolicy
from app.scraping.uk.bangor.calculation import UG_IDS as IDS,OWNER,AWARD_SOURCE,PAYMENT_SOURCE,QUESTIONS
FEE='https://www.bangor.ac.uk/international/fees'
JAN='https://www.bangor.ac.uk/international/courses/january-start'
COURSES={'C_UK008_26':('BSc (Hons) Accounting and Finance','NN4H','https://www.bangor.ac.uk/courses/undergraduate/nn4h-accounting-and-finance-bsc-hons','Accounting, Banking & Finance'), 'C_UK008_27':('BSc (Hons) Business Management','N200','https://www.bangor.ac.uk/courses/undergraduate/n200-business-management-bsc-hons','Business')}
def canon(v):return json.loads(json.dumps(v,cls=DjangoJSONEncoder))
def money(v):return str(Decimal(str(v or 0)).quantize(Decimal('.01')))
def make_rule():return dict(importer=OWNER,benefit='tuition',kind='confirmed_amount',value='0',currency='GBP',academic_year='2026/27',study_years=[1],conditions={'course_id':sorted(IDS),'fee_status':['INTL']},award_status='conditional',stacking='exclusive',compatible_ids=[],percentage_basis='original_tuition',fee_basis_confirmed=True,fee_basis='annual_tuition',eligibility_questions=QUESTIONS,questions_location='scholarship_page',note='Actual annual amount must be confirmed in applicant offer; published minimum is not automatically awarded.')
def policy():return dict(importer=OWNER,kind='offer_letter',academic_year='2026/27',currency='GBP',course_ids=sorted(IDS),amount=None,included_in_tuition=True,note='Deposit amount is specified in the offer letter and credited against first-year tuition. CAS and sponsorship conditions require confirmation.')
class Command(BaseCommand):
 help='Preview/apply two Bangor January 2027 routes and conditional policies.'
 def add_arguments(self,p):p.add_argument('--evidence');p.add_argument('--apply',action='store_true')
 def handle(self,*args,**o):
  root=Path(settings.BASE_DIR)
  paths=sorted((root/'logs/bangor').glob('source-review-*/source-review.json'))
  if o.get('evidence'):path=Path(o['evidence']);path=path if path.is_absolute() else root/path
  elif paths:path=paths[-1]
  else:raise CommandError('Bangor source review missing.')
  data=json.loads(path.read_text(encoding='utf-8-sig'))
  if data.get('university_id')!='UK008':raise CommandError('Wrong evidence university.')
  pages={p['source_url']:p for p in data['pages'] if p['http_status']==200}
  for url in [FEE,JAN,AWARD_SOURCE,PAYMENT_SOURCE,*[v[2] for v in COURSES.values()]]:
   p=pages.get(url)
   if not p or Path(p['file']).name!=p['file'] or hashlib.sha256((path.parent/p['file']).read_bytes()).hexdigest()!=p['sha256']:raise CommandError('Source missing or changed: '+url)
  table=pages[FEE]['tables'][0]
  if 'January 2027' not in ' '.join(table[0]):raise CommandError('January 2027 fee table missing.')
  for cid,(title,code,url,band) in COURSES.items():
   found=[r for r in table if r and r[0].strip()==band]
   if len(found)!=1 or len(found[0])<3 or found[0][2].replace(',','').strip()!='£19000':raise CommandError('Fee band mismatch: '+cid)
   page=pages[url];structured=json.dumps(page.get('structured_data',[])).casefold()
   if code.casefold() not in structured or 'bsc' not in structured:raise CommandError('Course award or UCAS code mismatch: '+cid)
  jt=pages[JAN]['text'].casefold()
  if 'accounting and finance bsc' not in jt or 'business management bsc' not in jt or '2027' not in jt:raise CommandError('January course or intake evidence missing.')
  if 'offer letter' not in pages[AWARD_SOURCE]['text'].casefold() or 'offer letter' not in pages[PAYMENT_SOURCE]['text'].casefold():raise CommandError('Offer-letter policies need review.')
  if o['apply'] and not any('# Bangor January 2027 comparison v1' in p.read_text(encoding='utf-8-sig') for p in (root/'app').rglob('*.py')):raise CommandError('Connect the Bangor comparison first.')
  snapshot={c['course_id']:c for c in data['database_snapshot']['courses']};old_t={t['course_id']:t for t in data['database_snapshot']['tuitions'] if t['residency']=='INTL' and t['course_id'] in IDS}
  report={'university_id':'UK008','database_changes':False,'courses':[]}
  with transaction.atomic():
   plans=[]
   for cid,(title,code,url,band) in COURSES.items():
    c=Course.objects.select_for_update().get(university_id='UK008',course_id=cid);ts=list(Tuition.objects.select_for_update().filter(course=c,residency='INTL'))
    if len(ts)!=1:raise CommandError(cid+': expected one international tuition.')
    t=ts[0];ss=list(TuitionSource.objects.select_for_update().filter(tuition=t));source=ss[0] if len(ss)==1 else None
    if len(ss)>1:raise CommandError(cid+': multiple sources.')
    owned=bool(source and isinstance(source.raw_fees,dict) and source.raw_fees.get('importer')==OWNER)
    if source and not owned:raise CommandError(cid+': existing source requires review.')
    desired=dict(start_year=2027,start_month='January',intake_months='January',duration='3 Years',course_url=url,ucas_cao_code=code)
    keys=set(desired)|{'title','level','location','is_active'};before={k:getattr(c,k) for k in keys}
    expected={k:snapshot[cid][k] for k in keys};expected.update(desired if owned else {})
    if before!=expected or c.title!=title or c.level!='UG' or t.currency!='GBP':raise CommandError(cid+': course changed since source review.')
    old=old_t[cid]
    if money(t.tuition_fee)!=('19000.00' if owned else money(old['tuition_fee'])) or money(t.scholarship)!=('0.00' if owned else money(old['scholarship'])) or t.scholarship_source_id!=(None if owned else old['scholarship_source_id']):raise CommandError(cid+': tuition or stored discount changed.')
    raw=dict(importer=OWNER,verified=True,academic_year='2026/27',currency='GBP',fee_amount='19000.00',fee_basis='annual_tuition',course_url=url,location=c.location,course_kind='undergraduate_taught',source_sha256=pages[FEE]['sha256'],course_sha256=pages[url]['sha256'],intake_source=JAN,scholarship_note='Actual offer-letter award required.',deposit_note='Amount in offer letter; credited to tuition.')
    defaults=dict(academic_year='2026/27',source_url=FEE,source_course_code=code,source_course_name=title,fee_basis='annual_tuition',student_contribution=None,published_total=None,raw_fees=raw)
    b=dict(course=before,tuition_fee=money(t.tuition_fee),scholarship=money(t.scholarship),scholarship_source_id=t.scholarship_source_id,source={k:getattr(source,k) for k in defaults} if source else None)
    a=dict(course={**before,**desired},tuition_fee='19000.00',scholarship='0.00',scholarship_source_id=None,source=defaults)
    changed=canon(b)!=canon(a);plans.append((c,t,desired,defaults,b,a,changed));report['courses'].append(dict(course_id=cid,changed=changed,before=canon(b),after=canon(a)))
   name='Bangor International Scholarship — UG January 2027 — actual award'
   awards=list(Scholarship.objects.select_for_update().filter(university_id='UK008',name=name))
   if len(awards)>1:raise CommandError('Duplicate managed scholarship.')
   award=awards[0] if awards else None;rule=ScholarshipRule.objects.select_for_update().filter(scholarship=award).first() if award else None
   if award and (not rule or not isinstance(rule.rules,dict) or rule.rules.get('importer')!=OWNER):raise CommandError('Scholarship ownership conflict.')
   desired_rule=make_rule();rule_changed=not rule or not rule.verified or rule.source_url!=AWARD_SOURCE or rule.rules!=desired_rule
   policies=list(DepositPolicy.objects.select_for_update().filter(university_id='UK008',academic_year='2026/27'))
   if len(policies)>1 or (policies and (not isinstance(policies[0].rules,dict) or policies[0].rules.get('importer')!=OWNER)):raise CommandError('Existing Bangor deposit policy needs review.')
   pol=policies[0] if policies else None
   if pol and set(pol.rules.get('course_ids',[]))-IDS:raise CommandError('Deposit scope has been expanded; use the newer reconciliation command.')
   pol_changed=not pol or not pol.verified or pol.source_url!=PAYMENT_SOURCE or pol.rules!=policy()
   if o['apply']:
    for c,t,desired,defaults,b,a,changed in plans:
     if not changed:continue
     for k,v in desired.items():setattr(c,k,v)
     c.save(update_fields=[*desired,'updated_at']);t.tuition_fee=Decimal('19000');t.scholarship=0;t.scholarship_source_id=None;t.save(update_fields=['tuition_fee','scholarship','scholarship_source'])
     TuitionSource.objects.update_or_create(tuition=t,defaults=defaults);TuitionUpdateAudit.objects.create(tuition=t,course_identifier=c.course_id,residency='INTL',before=canon(b),after=canon(a))
    if rule_changed:
     if not award:award=Scholarship.objects.create(university_id='UK008',name=name,level='UG',eligibility='International fee status; self-funded or partially funded; actual award confirmed by Bangor.',award_type='Conditional tuition reduction',award_value='Actual amount in offer letter',currency='GBP',deadline=None,requirements='Bangor offer and actual award amount for this exact course and intake.',description='Discretionary international undergraduate award. Published minimum is not a confirmed award.',url=AWARD_SOURCE)
     ScholarshipRule.objects.update_or_create(scholarship=award,defaults={'verified':True,'source_url':AWARD_SOURCE,'rules':desired_rule,'reviewed_at':now()})
    if pol_changed:DepositPolicy.objects.update_or_create(university_id='UK008',academic_year='2026/27',defaults={'currency':'GBP','rules':policy(),'source_url':PAYMENT_SOURCE,'source_text':policy()['note'],'source_sha256':pages[PAYMENT_SOURCE]['sha256'],'verified':True,'checked_at':now()})
   report.update(changed_courses=sum(p[-1] for p in plans),changed_items=sum(p[-1] for p in plans)+int(bool(rule_changed))+int(bool(pol_changed)),database_changes=bool(o['apply']),scholarship_rule=desired_rule,deposit_policy=policy(),evidence_path=str(path))
  folder=root/'logs/bangor'/('january-two-import-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);out=folder/'reconciliation.json';out.write_text(json.dumps(report,cls=DjangoJSONEncoder,indent=2),encoding='utf-8')
  self.stdout.write('Course changes: '+str(report['changed_courses'])+'; total changed items: '+str(report['changed_items']))
  self.stdout.write('Both: GBP 19,000 annual; January 2027; three years. Scholarship requires actual offer-letter award; deposit offer-specific.')
  self.stdout.write('Report: '+str(out));self.stdout.write('Applied.' if o['apply'] else 'Preview only. No database records changed.')
