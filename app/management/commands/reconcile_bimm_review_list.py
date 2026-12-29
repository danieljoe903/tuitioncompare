"""Current BIMM status: verified, active pending, scoped restrictions, inactive."""
import json
from collections import Counter
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils.timezone import now
from app.models import Course,Tuition,TuitionSource
from app.scraping.uk.bimm.core import plan,comparison_manifest,fee_error
from app.scraping.uk.bimm.extension16 import plan as extra_plan
from app.scraping.uk.bimm.detail_corrections import read_review
from app.scraping.uk.bimm import remaining47 as X
from app.scraping.uk.bimm.duplicate_retirement import read_retirement
class Command(BaseCommand):
    help='Read-only BIMM reconciliation with validated correction/restriction metadata; combined register unchanged.'
    def handle(self,*args,**options):
        p=plan();specs=comparison_manifest();courses=list(Course.objects.filter(university_id='UK010'))
        if {c.pk for c in courses}!={c['course_id'] for c in p['snapshot']['courses']}:raise CommandError('BIMM course inventory changed; refresh review.')
        pending={x['course_id']:x for x in extra_plan()['pending']};pending.update({x['course_id']:x for x in X.plan()['reviewed_records']});verified=[];outstanding=[];restricted=[];inactive=[]
        for c in courses:
            fees=list(Tuition.objects.filter(course=c,residency='INTL'));source=TuitionSource.objects.filter(tuition=fees[0]).first() if len(fees)==1 else None
            error=fee_error(fees[0],source) if len(fees)==1 else 'Missing or ambiguous INTL tuition row.'
            meta=read_review(c,source)
            entry={**pending.get(c.pk,{'course_id':c.pk,'category':'verified_scope_drift_or_source_blocked'}),'current_title':c.title,'current_guard_reason':error,'course_review_metadata':meta,'retirement_metadata':read_retirement(c,source),'delivery_country':X.country_for(c),'remaining47_detail_applied':X.valid_detail(c,source)}
            if not c.is_active:inactive.append(entry)
            elif error is None:verified.append(specs[c.pk])
            elif meta and meta['details'].get('international_admissions')=='not_accepted':restricted.append(entry)
            else:outstanding.append(entry)
        summary={'total_course_records':len(courses),'active_courses':sum(c.is_active for c in courses),'inactive_courses':len(inactive),'retired_duplicate_courses':sum(bool(x['retirement_metadata']) for x in inactive),'verified_international_fees':len(verified),'international_restricted_courses':len(restricted),'outstanding_active_fee_reviews':len(outstanding),'all_fee_unverified_records':len(outstanding)+len(restricted)+len(inactive),'verified_delivery_countries':dict(Counter(s['delivery_country'] for s in verified)),'verified_fee_years':dict(Counter(s['academic_year'] for s in verified)),'verified_fee_bases':dict(Counter(s['fee_basis'] for s in verified)),'confirmed_applicant_awards_inferred':0,'numeric_deposit_quotes_inferred':0,'database_changes':False,'combined_register_changed':False,'status':'in_progress'}
        folder=Path(settings.BASE_DIR)/'logs/bimm'/('overall-review-reconciliation-'+now().strftime('%Y%m%dT%H%M%S%fZ'));folder.mkdir(parents=True);target=folder/'reconciliation.json'
        target.write_text(json.dumps({'summary':summary,'verified':verified,'outstanding':outstanding,'international_restricted':restricted,'inactive':inactive,'prior_pending_reasons_all51':list(pending.values()),'frontend_contract':p['frontend_contract'],'notes':p['notes'],'duplicate_policy':'Only validated 53→46 and 52→50 retirements are recognised; online 62/99 remains unresolved.'},indent=2,ensure_ascii=False),encoding='utf-8')
        self.stdout.write(json.dumps(summary,indent=2));self.stdout.write('JSON: '+str(target));self.stdout.write('In progress; no database or combined-register changes. Restriction classification is not fee verification.')
