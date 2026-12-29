"""Read-only audit of TCD 2027/28 exact international-fee candidates.

Run from the Django project root with:
    python manage.py shell -c "exec(open('scripts/universities/ireland/tcd/audit_tcd_candidate_records.py', encoding='utf-8').read())"

The script reads the latest matching fee preview and the local database. It does
not change database records. It writes a JSON report under logs/tcd-fees/.
"""

import json
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from app.models import Course, DepositPolicy, Scholarship, ScholarshipRule, Tuition
from app.fee_models import TuitionSource


ROOT = Path.cwd()
REPORT_DIR = ROOT / "logs" / "tcd-fees"
REPORT_PATH = REPORT_DIR / "preview-2027-28.json"


def decimal_text(value):
    return str(value) if value is not None else None


if not REPORT_PATH.exists():
    raise FileNotFoundError(
        f"Expected fee preview not found: {REPORT_PATH}. Run scrape_tcd_fees "
        "with --academic-year 2027/28 --report logs/tcd-fees/preview-2027-28.json first."
    )

source_report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
if source_report.get("university_id") not in {"IRL001", "TCD"}:
    raise ValueError(f"Unexpected university ID in preview: {source_report.get('university_id')!r}")
if source_report.get("academic_year") != "2027/28":
    raise ValueError(f"Expected 2027/28 preview, found {source_report.get('academic_year')!r}")

reported_candidate_rows = [
    row for row in source_report.get("records", [])
    if row.get("match_status") == "exact_source_candidate"
    and len(row.get("candidate_course_ids", [])) == 1
]


def normalized_title(value):
    value = unicodedata.normalize("NFKC", value or "").casefold()
    return " ".join(value.replace("\u2019", "'").split())


all_candidate_ids = {
    row["candidate_course_ids"][0] for row in reported_candidate_rows
}
courses = {
    course.course_id: course
    for course in Course.objects.filter(course_id__in=all_candidate_ids).select_related("university")
}

# Revalidate the preview's matching instead of trusting its status string.
# Older scraper builds accepted a URL shared by several fee-table titles and
# could assign multiple, conflicting fees to one database course.
titles_by_url = defaultdict(set)
for row in source_report.get("records", []):
    url = (row.get("course_url") or "").rstrip("/").casefold()
    if url:
        titles_by_url[url].add(normalized_title(row.get("course_name")))

safe_rows = []
excluded_rows = []
for row in reported_candidate_rows:
    course_id = row["candidate_course_ids"][0]
    course = courses.get(course_id)
    url = (row.get("course_url") or "").rstrip("/").casefold()
    reasons = []
    if not course:
        reasons.append("candidate course is missing from the database")
    if row.get("review_notes"):
        reasons.append("fee source has review notes")
    if row.get("amounts", {}).get("Non-EU Student Total Fee - Year 1") is None:
        reasons.append("no exact numeric non-EU fee")
    if not url:
        reasons.append("official course URL is missing")
    if len(titles_by_url.get(url, set())) > 1:
        title_matches = bool(course) and normalized_title(row.get("course_name")) == normalized_title(course.title)
        if row.get("match_basis") != "exact_title" or not title_matches:
            reasons.append("shared course URL is not resolved by an exact course-title match")
    if reasons:
        excluded_rows.append({
            "course_id": course_id,
            "source_course_name": row.get("course_name"),
            "source_course_url": row.get("course_url"),
            "reasons": reasons,
        })
    else:
        safe_rows.append(row)

fee_values_by_course = defaultdict(set)
for row in safe_rows:
    fee_values_by_course[row["candidate_course_ids"][0]].add(
        row.get("amounts", {}).get("Non-EU Student Total Fee - Year 1")
    )
conflicting_ids = {course_id for course_id, values in fee_values_by_course.items() if len(values) > 1}
for row in list(safe_rows):
    course_id = row["candidate_course_ids"][0]
    if course_id in conflicting_ids:
        excluded_rows.append({
            "course_id": course_id,
            "source_course_name": row.get("course_name"),
            "source_course_url": row.get("course_url"),
            "reasons": ["multiple exact candidate rows assign conflicting non-EU fees to this course"],
        })
        safe_rows.remove(row)

by_course = defaultdict(list)
for row in safe_rows:
    by_course[row["candidate_course_ids"][0]].append(row)

courses = {course_id: courses[course_id] for course_id in by_course if course_id in courses}
deposit_policies = list(
    DepositPolicy.objects.filter(university__courses__course_id__in=by_course)
    .distinct().order_by("academic_year", "pk")
)
policy_rows = [
    {
        "academic_year": policy.academic_year,
        "currency": policy.currency,
        "verified": policy.verified,
        "source_url": policy.source_url,
        "rules": policy.rules,
        "source_text": policy.source_text,
    }
    for policy in deposit_policies
]

verified_rules = []
for rule in ScholarshipRule.objects.filter(
    verified=True,
    scholarship__university__courses__course_id__in=by_course,
).select_related("scholarship").distinct():
    scholarship = rule.scholarship
    verified_rules.append({
        "scholarship_id": scholarship.pk,
        "name": scholarship.name,
        "level": scholarship.level,
        "academic_year": scholarship.academic_year,
        "source_status": scholarship.source_status,
        "source_url": rule.source_url,
        "rules": rule.rules,
    })

audited = []
counts = Counter()
for course_id, rows in sorted(by_course.items()):
    course = courses.get(course_id)
    fee_values = sorted({
        row.get("amounts", {}).get("Non-EU Student Total Fee - Year 1")
        for row in rows
    }, key=lambda value: "" if value is None else value)
    if course is None:
        counts["candidate_course_missing_from_database"] += 1
        audited.append({
            "course_id": course_id,
            "source_course_names": [row.get("course_name") for row in rows],
            "status": "candidate_course_missing_from_database",
            "fee_values_eur": fee_values,
        })
        continue

    tuition_rows = []
    for tuition in Tuition.objects.filter(course=course, residency="INTL").order_by("pk"):
        source = TuitionSource.objects.filter(tuition=tuition).first()
        tuition_rows.append({
            "tuition_id": tuition.pk,
            "currency": tuition.currency,
            "tuition_fee": decimal_text(tuition.tuition_fee),
            "stored_scholarship": decimal_text(tuition.scholarship),
            "stored_net_tuition": decimal_text(tuition.net_tuition_fee),
            "deposit": decimal_text(tuition.tuition_deposit),
            "source": None if source is None else {
                "academic_year": source.academic_year,
                "fee_basis": source.fee_basis,
                "source_url": source.source_url,
                "source_course_name": source.source_course_name,
                "published_total": decimal_text(source.published_total),
                "raw_fees": source.raw_fees,
            },
        })

    item = {
        "course_id": course.course_id,
        "database_title": course.title,
        "official_course_url": course.course_url,
        "level": course.level,
        "active": course.is_active,
        "duration": course.duration,
        "start_month": course.start_month,
        "start_year": course.start_year,
        "intake_months": course.intake_months,
        "source_course_names": [row.get("course_name") for row in rows],
        "candidate_fee_values_eur": fee_values,
        "candidate_fee_rows": len(rows),
        "intl_tuition_records": tuition_rows,
    }
    if not course.duration:
        counts["duration_missing"] += 1
    if not course.start_month or not course.start_year:
        counts["intake_missing_or_incomplete"] += 1
    if not tuition_rows:
        counts["intl_tuition_missing"] += 1
    elif any(row["source"] is None or row["source"]["academic_year"] != "2027/28" for row in tuition_rows):
        counts["intl_tuition_source_not_2027_28"] += 1
    audited.append(item)

output = {
    "run_at_utc": datetime.now(timezone.utc).isoformat(),
    "university_id": source_report.get("university_id"),
    "academic_year": "2027/28",
    "scope": "international / non-EU undergraduate candidates only",
    "source_preview": str(REPORT_PATH),
    "database_changes": False,
    "summary": {
        "preview_match_counts": source_report.get("match_counts", {}),
        "preview_exact_candidate_rows": len(reported_candidate_rows),
        "safe_exact_fee_rows_after_revalidation": len(safe_rows),
        "unique_candidate_course_ids": len(by_course),
        "candidate_courses_found": len(courses),
        "excluded_rows_after_revalidation": len(excluded_rows),
        "course_field_counts": dict(counts),
        "deposit_policy_records": len(policy_rows),
        "verified_scholarship_rules": len(verified_rules),
    },
    "deposit_policies": policy_rows,
    "verified_scholarship_rules": verified_rules,
    "excluded_candidate_rows": excluded_rows,
    "courses": audited,
    "limitations": [
        "Fee candidates come from the official 2027/28 TCD fee preview; this audit does not apply them.",
        "An exact fee match does not by itself verify course duration or September 2027 intake.",
        "TCD offer-holder deposits are course/visa-specific; a stored deposit is reported as-is and not inferred.",
        "Discretionary or separately applied scholarships are not counted as guaranteed net-fee deductions.",
    ],
}

REPORT_DIR.mkdir(parents=True, exist_ok=True)
output_path = REPORT_DIR / "course-field-audit-2027-28.json"
output_path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

print("TCD 2027/28 candidate field audit complete. No database changes made.")
print(json.dumps(output["summary"], indent=2))
print(f"Report: {output_path}")
