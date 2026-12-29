"""Guarded import for five confirmed Bayes UK020 September 2027 routes (batch 11)."""
import csv, hashlib, json, re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from app.models import Course, Tuition
ROOT=Path(__file__).resolve().parents[5]
BATCH=ROOT/"data/universities/uk/city_st_georges/import_batch_20261215_batch11"
MANIFEST=BATCH/"uk020_verified_import_batch11_20261215.json"
COURSES=BATCH/"uk020_courses_import.csv"; FEES=BATCH/"uk020_tuition_import.csv"; LEDGER=BATCH/"uk020_course_verification_ledger_batch11.csv"
SOURCE_COURSES=ROOT/"data/courses.csv"; SOURCE_FEES=ROOT/"data/tuition_fees.csv"
IDS={"C_UK020_126","C_UK020_127","C_UK020_128","C_UK020_130","C_UK020_131"}
AMOUNTS={"C_UK020_126":("22000.00","32500.00"),"C_UK020_127":("17000.00","31000.00"),"C_UK020_128":("22000.00","33500.00"),"C_UK020_130":("17000.00","32500.00"),"C_UK020_131":("22000.00","32500.00")}
TITLES={"C_UK020_126":"Energy, Trade and Finance MSc","C_UK020_127":"International Business MSc","C_UK020_128":"Management MSc","C_UK020_130":"Marketing Strategy and Consumer Insights MSc","C_UK020_131":"Shipping, Trade and Finance MSc"}
EXPECTED_STATUS="financial_match_verified_pending_import_review"

def rows(path):
    with path.open(newline="",encoding="utf-8-sig") as f:return list(csv.DictReader(f))
def amount(value,label,blank=False):
    if value is None or not str(value).strip():
        if blank:return None
        raise CommandError(f"Missing amount: {label}")
    try:return Decimal(str(value).replace(",","").replace("£","").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation,ValueError) as e:raise CommandError(f"Invalid amount for {label}: {value!r}") from e
class Command(BaseCommand):
    help="Preview or import guarded UK020 batch 11 (five September 2027 routes)."
    def add_arguments(self,parser):parser.add_argument("--apply",action="store_true",help="Apply after reviewing the preflight.")
    def handle(self,*args,**opts):
        m=json.loads(MANIFEST.read_text(encoding="utf-8"))
        if m.get("university_id")!="UK020" or m.get("batch")!="11" or m.get("database_write_performed") is not False:raise CommandError("Batch manifest identity/state failed.")
        for key,path in (("courses_sha256",COURSES),("tuition_sha256",FEES),("ledger_sha256",LEDGER),("importer_sha256",Path(__file__))):
            if hashlib.sha256(path.read_bytes()).hexdigest()!=m.get(key):raise CommandError(f"Batch integrity check failed for {path.name}.")
        if set(m.get("included_course_ids",[]))!=IDS or m.get("included_course_count")!=5:raise CommandError("Batch ID scope differs from fixed reviewed IDs.")
        course_rows=self.unique(COURSES,IDS); ledger=self.unique(LEDGER,IDS); source=self.unique(SOURCE_COURSES,IDS)
        target_fees=self.fee_rows(); seed={cid:{} for cid in IDS}
        for r in rows(SOURCE_FEES):
            if r.get("course_id") in IDS and r.get("residency") in ("HOME","INTL"):
                if r["residency"] in seed[r["course_id"]]:raise CommandError("Duplicate seeded tuition row.")
                seed[r["course_id"]][r["residency"]]=r
        plan=[]
        for cid in sorted(IDS):
            r=course_rows[cid]; e=ledger[cid]; old=source[cid]
            if e.get("route_status")!="confirmed_match" or e.get("review_status")!=EXPECTED_STATUS or e.get("database_import_authorized")!="false":raise CommandError(f"{cid} not in the reviewed import-ready state.")
            if e.get("matched_official_title")!=TITLES[cid] or r.get("title")!=TITLES[cid] or r.get("course_url")!=e.get("official_course_url") or not r.get("overview", "").strip():raise CommandError(f"Route/title/overview mismatch for {cid}.")
            if r.get("university_id")!="UK020" or r.get("start_year")!="2027" or r.get("start_month")!="September" or r.get("duration_years")!="12 months full-time":raise CommandError(f"Intake or duration mismatch for {cid}.")
            if e.get("verified_fee_academic_year")!="2027/28" or e.get("home_fee_2027_28_gbp")!=AMOUNTS[cid][0] or e.get("international_fee_2027_28_gbp")!=AMOUNTS[cid][1] or amount(e.get("deposit_amount_gbp"),f"{cid} deposit")!=Decimal("2000.00"):raise CommandError(f"Financial ledger mismatch for {cid}.")
            if e.get("scholarship_amount_gbp")!="0.00" or "rolling" not in e.get("application_deadline_type","").lower() or "at least 5 days" not in e.get("registration_deadline","").lower():raise CommandError(f"Scholarship or deadline facts changed for {cid}.")
            course=Course.objects.filter(pk=cid,university_id="UK020").first()
            if course is None or not course.is_active:raise CommandError(f"Missing/inactive course: {cid}.")
            allowed_titles={old.get("title"),TITLES[cid]}
            if course.title not in allowed_titles:raise CommandError(f"Current title outside reviewed values: {cid}.")
            old_year=int(old.get("start_year") or 0);old_month=old.get("start_month", "")
            if course.start_year not in {old_year,2027} or course.start_month not in {old_month,"September"}:raise CommandError(f"Current intake outside reviewed before/after values: {cid}.")
            if course.duration not in {old.get("duration_years"),"12 mo FT","12 months full-time"}:raise CommandError(f"Current duration outside reviewed values: {cid}.")
            planned=[]
            for index,res in enumerate(("HOME","INTL")):
                fee=target_fees[cid][res]; val=amount(fee.get("tuition_fee"),f"{cid}/{res}")
                expected=Decimal(AMOUNTS[cid][index])
                if val!=expected or amount(fee.get("scholarship_amount"),f"{cid}/{res} scholarship")!=Decimal("0.00") or amount(fee.get("tuition_deposit"),f"{cid}/{res} deposit")!=Decimal("2000.00") or fee.get("academic_year")!="2027" or fee.get("currency")!="GBP":raise CommandError(f"Fee row mismatch for {cid}/{res}.")
                existing=list(Tuition.objects.filter(course=course,residency=res).order_by("pk"))
                if len(existing)>1:raise CommandError(f"Duplicate database tuition rows for {cid}/{res}.")
                current=existing[0] if existing else None
                seedrow=seed[cid].get(res)
                if current:
                    if current.scholarship_source_id is not None:raise CommandError(f"Linked scholarship for {cid}/{res}; manual review required.")
                    allowed_fee={expected}; allowed_award={Decimal("0.00")}; allowed_dep={Decimal("2000.00"),None}
                    if seedrow:
                        allowed_fee.add(amount(seedrow.get("tuition_fee"),"seed fee"));allowed_award.add(amount(seedrow.get("scholarship_amount"),"seed award"));allowed_dep.add(amount(seedrow.get("tuition_deposit"),"seed deposit",True))
                    if amount(current.tuition_fee,"current fee") not in allowed_fee or amount(current.scholarship,"current scholarship") not in allowed_award or (None if current.tuition_deposit is None else amount(current.tuition_deposit,"current deposit")) not in allowed_dep or current.currency!="GBP":raise CommandError(f"Current tuition changed outside reviewed values for {cid}/{res}.")
                planned.append({"residency":res,"amount":expected,"record":current})
            plan.append({"cid":cid,"course":course,"title":TITLES[cid],"overview":r["overview"],"url":r["course_url"],"fees":planned})
        for item in plan:
            self.stdout.write(f"{item['cid']} | {item['title']} | September 2027 | HOME £{item['fees'][0]['amount']:.2f}, INTL £{item['fees'][1]['amount']:.2f} | deposit £2,000 | scholarship deduction £0.00")
        self.stdout.write(f"Preflight passed: {len(plan)} courses; {sum(len(x['fees']) for x in plan)} tuition rows.")
        if not opts["apply"]:
            self.stdout.write(self.style.WARNING("Dry run only; no database changes made."));self.stdout.write("Re-run with --apply after reviewing this output.");return
        with transaction.atomic():
            for item in plan:
                c=item["course"];c.title=item["title"];c.overview=item["overview"];c.duration="12 mo FT";c.start_year=2027;c.start_month="September";c.intake_months="September";c.course_url=item["url"];c.save(update_fields=["title","overview","duration","start_year","start_month","intake_months","course_url","updated_at"])
                for f in item["fees"]:
                    q=f["record"]
                    if q is None:q=Tuition(course=c,residency=f["residency"])
                    q.tuition_fee=f["amount"];q.scholarship=Decimal("0.00");q.scholarship_source=None;q.tuition_deposit=Decimal("2000.00");q.currency="GBP";q.save()
        self.stdout.write(self.style.SUCCESS(f"Imported {len(plan)} UK020 course records and {sum(len(x['fees']) for x in plan)} Home/International tuition records."))
    def unique(self,path,ids):
        found={}
        for r in rows(path):
            cid=r.get("course_id","")
            if cid in ids:
                if cid in found:raise CommandError(f"Duplicate batch row: {cid}")
                found[cid]=r
        if set(found)!=ids:raise CommandError(f"Missing batch rows: {sorted(ids-set(found))}")
        return found
    def fee_rows(self):
        found={cid:{} for cid in IDS}
        for r in rows(FEES):
            cid,res=r.get("course_id",""),r.get("residency","")
            if cid not in IDS or res not in ("HOME","INTL") or res in found[cid]:raise CommandError("Unexpected or duplicate tuition row.")
            found[cid][res]=r
        if len(rows(FEES))!=10 or any(set(v)!={"HOME","INTL"} for v in found.values()):raise CommandError("Expected exactly two fee rows per course.")
        return found
