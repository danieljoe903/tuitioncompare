"""Read-only intake and applicant-window assessment for 88 reviewed BNU records."""
import copy
import hashlib
import json
import re
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

REL = Path("data/universities/uk/bnu/matched88")
PLAN_SHA = "ca81901399e0d04e94d5dca7a42345f6a7eaff83e93ba05e785f1be214c9d89d"
DATE = date(2026, 11, 10)
EXPIRY = DATE + timedelta(days=7)
VISA_NOTICE = "currently only accepting applications from individuals who do not require a visa"
LABELS = ("Study Mode", "Location", "Duration", "Start Date")


def today_local():
    return datetime.now(ZoneInfo("Africa/Lagos")).date()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def tidy(text):
    return " ".join(text.replace("\xa0", " ").split())


class Visible(HTMLParser):
    """Collect main content, course facts and public application links."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.main = 0
        self.ignored = 0
        self.text = []
        self.headings = []
        self.heading = None
        self.list_items = []
        self.buffers = []
        self.links = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "main":
            self.main += 1
        if tag in {"script", "style"}:
            self.ignored += 1
        if not self.main or self.ignored:
            return
        if tag == "h1":
            self.heading = []
        if tag == "li":
            self.buffers.append([])
        if tag == "a":
            self.anchor = [attrs.get("href", ""), []]

    def handle_endtag(self, tag):
        if self.main and not self.ignored:
            if tag == "h1" and self.heading is not None:
                self.headings.append(tidy(" ".join(self.heading)))
                self.heading = None
            if tag == "li" and self.buffers:
                self.list_items.append(tidy(" ".join(self.buffers.pop())))
            if tag == "a" and self.anchor is not None:
                self.links.append((self.anchor[0], tidy(" ".join(self.anchor[1]))))
                self.anchor = None
        if tag in {"script", "style"}:
            self.ignored = max(0, self.ignored - 1)
        if tag == "main":
            self.main = max(0, self.main - 1)

    def handle_data(self, data):
        if not self.main or self.ignored:
            return
        self.text.append(data)
        for buffer in self.buffers:
            buffer.append(data)
        if self.heading is not None:
            self.heading.append(data)
        if self.anchor is not None:
            self.anchor[1].append(data)


def projection(raw, url, kind):
    parser = Visible()
    parser.feed(raw.decode("utf-8"))
    text = tidy(" ".join(parser.text))
    require(parser.headings and text, "The source has no readable main heading or content.")
    notice = VISA_NOTICE in text.casefold()
    if kind == "course":
        summary = {}
        for label in LABELS:
            values = {item.split(":", 1)[1].strip() for item in parser.list_items if item.startswith(label + ":")}
            require(len(values) == 1, f"The course has a missing or conflicting {label} field.")
            summary[label] = values.pop()
        links = sorted({(label, urljoin(url, href)) for href, label in parser.links
                        if re.search(r"\bapply\b|placement|foundation|top.up", label, re.I)})
        conditions = sorted(set(
            tidy(text[max(0, match.start() - 70):match.end() + 100])
            for match in re.finditer(r"not available for the January 2027 intake|must be employed|named consultant supervisor", text, re.I)
        ))
        return dict(title=parser.headings[0], summary=summary, visa_notice=notice,
                    application_and_variant_links=links, conditions=conditions)
    if kind == "ucas":
        require(re.search(r"Buckinghamshire New University|Bucks New University", text), "UCAS provider mismatch.")
        # Keep the reviewed provider listing exact. This includes its route, year and mode.
        return dict(title=parser.headings[0], content_sha256=hashlib.sha256(text.encode()).hexdigest())
    if kind == "guide":
        markers = list(re.finditer(r"Applicants based in Pakistan and Bangladesh should note the following dates and deadlines", text))
        require(len(markers) == 1, "The applicant-category deadline headings changed.")
        boundary = markers[0].start()
        blocks = {"general_international_guidance": {}, "based_in_pakistan_or_bangladesh": {}}
        for match in re.finditer(r"(January|April|September) (202[67]) entry", text):
            start = match.end()
            end = re.search(r"(January|April|September) 202[67] entry", text[start:])
            body = text[start:start + end.start()] if end else text[start:start + 1300]
            dates = {}
            for label in ("Application Deadline", "CAS Request Deadline", "CAS Issuance Deadline", "Teaching Start Date"):
                found = re.search(re.escape(label) + r"(?:\s*\([^)]*\))?\s*:\s*(\d{1,2} [A-Z][a-z]+ 202\d)", body, re.I)
                if found:
                    dates[label] = datetime.strptime(found[1], "%d %B %Y").date().isoformat()
            if dates:
                category = "general_international_guidance" if match.start() < boundary else "based_in_pakistan_or_bangladesh"
                key = f"{match[1]} {match[2]}"
                require(key not in blocks[category], "Duplicate applicant-category intake deadline.")
                blocks[category][key] = dates
        require(all(blocks.values()), "The applicant-category dates are missing.")
        return dict(title=parser.headings[0], visa_notice=notice, intake_dates=blocks)
    require(kind in {"january_list", "application_guide"}, "Unrecognised evidence type.")
    links = sorted({urljoin(url, href) for href, _ in parser.links
                    if "/courses/" in href or "apply-direct" in href or "international-students-how-apply" in href})
    return dict(title=parser.headings[0], visa_notice=notice, course_and_application_links=links)


def load(root):
    folder = Path(root) / REL
    path = folder / "plan.json"
    require(not path.is_symlink(), "The BNU preview plan is a symlink.")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PLAN_SHA, "The BNU preview plan changed.")
    plan = json.loads(raw)
    ids = [row["course_id"] for row in plan["records"]]
    all_ids = {row["course_id"] for row in plan["baseline"]["courses"]}
    require(plan["university_id"] == "UK016" and len(ids) == len(set(ids)) == 88, "Expected the exact 88 reviewed IDs.")
    require(len(all_ids) == 205 and set(ids) <= all_ids, "The 205-course baseline differs.")
    for source in plan["sources"].values():
        p = folder / source["file"]
        require(not p.is_symlink() and p.resolve().is_relative_to(folder.resolve()), "Unsafe source capture path.")
        body = p.read_bytes()
        require(hashlib.sha256(body).hexdigest() == source["sha256"], "A saved BNU source changed.")
        require(digest(projection(body, source["url"], source["kind"])) == source["projection_sha256"],
                "A saved source differs from its reviewed facts.")
    return plan


def normalise(snapshot):
    """Compare equivalent decimal spellings without ignoring any stored fields."""
    from decimal import Decimal
    result = copy.deepcopy(snapshot)
    for rows, fields in (
        ("tuitions", ("tuition_fee", "scholarship", "tuition_deposit")),
        ("scholarships", ("award_value",)),
    ):
        for row in result[rows]:
            for key in fields:
                if row.get(key) is not None:
                    row[key] = str(Decimal(str(row[key])).normalize())
    for key in ("estimated_living_cost", "acceptance_rate", "graduation_rate", "avg_ug_tuition", "avg_pg_tuition"):
        value = result["university"].get(key)
        if value is not None:
            result["university"][key] = str(Decimal(str(value)).normalize())
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


def fetch_source(url):
    opener = build_opener(NoRedirect())
    result = None
    for attempt in range(1, 4):
        try:
            with opener.open(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=12) as response:
                body = response.read(5_000_001)
                require(len(body) <= 5_000_000, "The source exceeds the size limit.")
                return dict(status=response.status, final_url=response.url, body=body, attempts=attempt)
        except HTTPError as exc:
            result = dict(status=exc.code, final_url=exc.url, body=b"", attempts=attempt)
            if exc.code not in {500, 502, 503, 504}:
                return result
        except OSError as exc:
            result = dict(status=None, final_url=url, body=b"", attempts=attempt, error=type(exc).__name__)
        if attempt < 3:
            sleep(.5 * attempt)
    return result


def check_source(source, today, *, fetch, use_reviewed=False):
    try:
        response = fetch(source["url"])
    except OSError:
        response = dict(status=None, final_url=source["url"], body=b"", attempts=1)
    status = response["status"]
    base = dict(url=source["url"], http_status=status, attempts=response.get("attempts", 1),
                checked_on=source["checked_on"], expires_on=source["expires_on"])
    if response["final_url"] != source["url"]:
        return dict(base, status="blocked", reason="Source redirect or URL mismatch.")
    if status == 200:
        try:
            parsed = projection(response["body"], source["url"], source["kind"])
            require(digest(parsed) == source["projection_sha256"], "Intake, identity, application policy or route evidence changed.")
        except (ValueError, UnicodeError) as exc:
            return dict(base, status="blocked", reason=str(exc))
        return dict(base, status="live_projection_matched", fresh_check_on=today.isoformat())
    within_review = date.fromisoformat(source["checked_on"]) <= today <= date.fromisoformat(source["expires_on"])
    if use_reviewed and status in {None, 403, 429} and within_review:
        return dict(base, status="reviewed_capture_after_access_failure")
    return dict(base, status="blocked", reason="Official source is unavailable or the captured evidence needs renewal.")


def advertised_options(plan, row):
    facts = plan["sources"][row["course_source"]]["projection"]
    text = row["advertised_intake"] if row.get("ucas_source") else facts["summary"]["Start Date"]
    groups = re.findall(
        r"((?:(?:January|February|March|April|May|June|July|August|September|October|November|December)"
        r"(?:[,\s]+|\s+and\s+))+)(20\d{2})", text)
    options = {(month, int(year)) for part, year in groups for month in re.findall(r"[A-Z][a-z]+", part)}
    require(options, f"No exact dated intake options for {row['course_id']}.")
    notes = []
    if row["route"] == "placement":
        if any("not available for the January 2027 intake" in item for item in facts["conditions"]):
            options.discard(("January", 2027))
            notes.append("BNU excludes the January 2027 placement option.")
        notes.append("Confirm which advertised dates apply to the placement variant.")
    return sorted(options, key=lambda x: (x[1], datetime.strptime(x[0], "%B").month)), notes


def assess(plan, source_checks, today):
    guide = plan["sources"]["international_application_guide"]["projection"]
    require(guide["visa_notice"], "The reviewed application policy needs a new assessment.")
    current = DATE <= today <= EXPIRY
    policy_ok = all(source_checks[key]["status"] != "blocked"
                    for key in ("international_application_guide", "january_courses", "direct_application"))
    records = []
    for row in plan["records"]:
        dependencies = [row["course_source"], *row.get("other_sources", []),
                        "international_application_guide", "january_courses", "direct_application"]
        valid = current and policy_ok and all(source_checks[key]["status"] != "blocked" for key in dependencies)
        options, notes = advertised_options(plan, row)
        if row["route"] == "foundation":
            notes.append("The separate UCAS foundation option supplies the intake evidence.")
        notes.extend(row["scope_notes"])
        result = dict(
            course_id=row["course_id"], stored_course=row["stored_course"], exact_course_url=row["course_url"],
            qualification=plan["sources"][row["course_source"]]["projection"]["title"],
            route=row["route"], advertised_options=[dict(month=month, year=year) for month, year in options],
            stored_intake_is_advertised=(row["stored_course"]["start_month"], row["stored_course"]["start_year"]) in options,
            evidence_status="matched" if valid else "source_recheck_required",
            requires_visa="applications_restricted" if valid else "source_recheck_required",
            does_not_require_visa="exact_applicant_and_application_route_confirmation_required",
            fee_proposals=0, scholarship_deductions=0, deposit_quotes=0, notes=notes,
        )
        stored = row["stored_course"]
        if not valid:
            result["classification"] = "source_recheck_required"
        elif stored["start_year"] == 2027 and stored["start_month"] == "January":
            result["classification"] = "january2027_international_deadline_passed_no_visa_scope_confirmation"
        else:
            result["classification"] = "past_stored_intake_new_intake_requires_separate_approval"
        result["international_applicant_category"] = "confirmation_required"
        result["international_application_dates_by_category"] = {
            category: {f"{month} {year}": windows.get(f"{month} {year}") for month, year in options}
            for category, windows in guide["intake_dates"].items()
        }
        records.append(result)
    from collections import Counter
    return dict(
        university_id="UK016", assessed=88, assessment_date=DATE.isoformat(), run_date=today.isoformat(),
        evidence_expires_on=EXPIRY.isoformat(), evidence_recheck_required=not current or any(x["status"] == "blocked" for x in source_checks.values()),
        classification_counts=dict(Counter(row["classification"] for row in records)),
        exact_route_records_with_matched_evidence=sum(row["evidence_status"] == "matched" for row in records),
        source_status_counts=dict(Counter(row["status"] for row in source_checks.values())),
        visa_required_application_restriction=guide["visa_notice"],
        january2027_application_deadlines_by_category={
            category: windows["January 2027"]["Application Deadline"]
            for category, windows in guide["intake_dates"].items()
        },
        january2027_deadline_status="published_application_dates_passed",
        applicant_category_confirmation_required=True,
        proposed_intake_changes=0, actionable_import_proposals=0, fee_proposals=0,
        scholarship_deductions_inferred=0, applicant_deposit_quotes_inferred=0,
        database_changes=False, combined_register_changed=False, api_changes=False,
        other_records_preserved=117, records=records, source_checks=source_checks,
        status="read_only_intake_preview_completed",
    )
