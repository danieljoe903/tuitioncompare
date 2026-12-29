"""Read-only evidence checks for 52 reviewed CCCU September 2027 options."""

import hashlib
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

PLAN = Path("data/universities/uk/cccu/september52.json")
PLAN_SHA = '04338dc9d95648c664773e37b1121e68ac3f87fdb0d9c8ba05efb0101b5cc106'
REVIEWED_REPORT = Path("scripts/universities/uk/cccu/september52-source-results.json")
REVIEWED_SHA = "ceddeb6be63666117e46ab0f2752893559fa9f12ab916b16921966eb914b735a"
INTAKE = "September 2027"
COURSE_FIELDS = (
    "course_id", "title", "level", "duration", "location", "start_year", "start_month",
    "intake_months", "course_url", "is_active", "work_placement", "ucas_cao_code",
)
UCAS_ID = re.compile(r"/(?:explore/courses|coursedisplay/courses)/([0-9a-f-]{36})(?:/|$)")
ALLOWED_HOSTS = {"www.canterbury.ac.uk", "studentrecords.canterbury.ac.uk", "www.ucas.com"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_plan(root):
    raw = (root / PLAN).read_bytes()
    require(hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == PLAN_SHA,
            "September preview plan differs from the reviewed version.")
    plan = json.loads(raw)
    ids = [row["stored"]["course_id"] for row in plan["records"]]
    require(len(ids) == len(set(ids)) == 52 and set(ids) <= set(plan["active_ids"]),
            "The plan must contain 52 unique active records.")
    return plan


def normalized(text):
    return re.sub(r"[^a-z0-9]+", "", text.casefold().replace("&", "and"))


def ucas_id(url):
    parts = urlsplit(url or "")
    match = UCAS_ID.match(parts.path)
    if parts.scheme == "https" and parts.netloc in {"www.ucas.com", "digital.ucas.com"} and match:
        return match.group(1)
    return None


def application_target(url):
    if not url:
        return None
    identifier = ucas_id(url)
    if identifier:
        return f"https://www.ucas.com/explore/courses/{identifier}/course?studyYear=2027"
    parts = urlsplit(url)
    if parts.scheme == "https" and parts.netloc == "studentrecords.canterbury.ac.uk":
        return url
    return None


class SourceAccessError(ValueError):
    """An access failure eligible for explicitly requested dated evidence."""


def load_reviewed(root, plan, now):
    raw = (root / REVIEWED_REPORT).read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(raw).hexdigest() == REVIEWED_SHA, "Dated source evidence failed integrity verification.")
    report = json.loads(raw)
    captured_at = datetime.fromisoformat(report["checked_at"])
    expires_at = captured_at + timedelta(days=7)
    if not captured_at <= now < expires_at:
        return None
    records = {row["course_id"]: row for row in report["records"]}
    require(set(records) == {row["stored"]["course_id"] for row in plan["records"]},
            "Dated evidence does not match the preview scope.")
    return dict(records=records, sources=report["source_checks"],
                checked_at=captured_at.isoformat(), expires_at=expires_at.isoformat())


def reviewed_application(application, now):
    result = dict(application)
    status = result["status"]
    if status == "ucas_international_vacancies_listed":
        deadline = datetime.fromisoformat(result["deadline"])
        result["status"] = ("ucas_international_vacancies_in_dated_evidence" if now < deadline
                            else "ucas_equal_consideration_deadline_reached")
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url):
    parts = urlsplit(url)
    require(parts.scheme == "https" and parts.netloc in ALLOWED_HOSTS, "Unexpected source URL.")
    opener = build_opener(NoRedirect)
    for attempt in range(1, 3):
        try:
            request = Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"})
            with opener.open(request, timeout=8) as response:
                raw = response.read(7_000_001)
                require(response.geturl() == url and response.status == 200 and len(raw) <= 7_000_000,
                        "Source response is outside the reviewed bounds.")
                return raw
        except HTTPError as exc:
            if exc.code == 403 or (exc.code == 429 and attempt == 2):
                raise SourceAccessError(f"HTTP {exc.code}") from exc
            if exc.code not in {408, 429, 502, 503, 504} or attempt == 2:
                raise ValueError(f"HTTP {exc.code}") from exc
        except (URLError, TimeoutError) as exc:
            if attempt == 2:
                raise SourceAccessError("Source network failure or timeout after two attempts.") from exc


def catalogue(raw, record):
    encoded = raw.decode("utf-8").split("window.REDUX_DATA = ", 1)[1]
    encoded = re.sub(r'(?<=[\[:,])undefined(?=[,}\]])', "null", encoded)
    encoded = re.sub(r'(?<=:)new Date\(("[^"]+")\)', r"\1", encoded)
    entry = json.JSONDecoder().raw_decode(encoded)[0]["routing"]["entry"]
    expected = record["course"]
    require(entry["sys"]["contentTypeId"] == "course" and entry["sys"]["id"] == expected["entry_id"],
            "University course identity changed.")
    title = entry.get("title") or entry["entryTitle"]
    awards = sorted(a["title"].split(" - ")[-1] for a in entry.get("awardLevel", []) if a)
    require(title == expected["title"] and awards == expected["awards"]
            and entry.get("subjectToValidation") is False, "Course title, qualification or approval changed.")
    matches = []
    for intake in entry.get("entryYears", []):
        if (intake.get("entryYear") or {}).get("year") != INTAKE:
            continue
        for mode in intake.get("courseModeDetails") or []:
            sits = mode.get("courseSITsDetails") or {}
            facts = dict(
                mode=(mode.get("modeOfStudy") or {}).get("modeTitle"),
                delivery=(mode.get("howYoullStudy") or {}).get("howYoullStudyTitle"),
                duration_years=(mode.get("courseDuration") or {}).get("durationYears"),
                duration_label=(mode.get("courseDuration") or {}).get("title"),
                campuses=[c.get("title") or c.get("entryTitle") or c.get("name")
                          for c in mode.get("locations") or [] if c],
                ucas_code=mode.get("ucasCode"),
                variant=mode.get("combinationTitle"),
                application_url=application_target(mode.get("applyLinkPath") or sits.get("sitsApplyURL")),
            )
            if facts == record["option"]:
                matches.append((intake, facts))
    require(len(matches) == 1, "The exact intake, option or application link changed or is ambiguous.")
    intake, facts = matches[0]
    fees = (intake.get("courseFees") or {}).get("feesTable") or ""
    return dict(facts, title=title, awards=awards, intake=INTAKE,
                university_fee_status="2027_28_fees_not_finalised"
                if "2027/28" in fees and "not yet been finalised" in fees.casefold()
                else "university_fee_source_requires_review")


class ApplicationPage(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=True)
        self.script_id = None
        self.nuxt = []
        self.visible = []
        self.heading = []
        self.in_heading = False
        self.start_dates = []
        self.hidden = False
        self.feed(raw.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h1":
            self.in_heading = True
        if tag == "input" and attrs.get("name") == "IPO_BEGD.IPO.SRS.1-1":
            self.start_dates.append(attrs.get("value"))
        if tag == "script":
            self.script_id = attrs.get("id")
        if tag in {"script", "style"}:
            self.hidden = True

    def handle_endtag(self, tag):
        if tag == "h1":
            self.in_heading = False
        if tag in {"script", "style"}:
            self.script_id = None
            self.hidden = False

    def handle_data(self, data):
        if self.script_id == "__NUXT_DATA__":
            self.nuxt.append(data)
        elif not self.hidden:
            self.visible.append(data)
            if self.in_heading:
                self.heading.append(data)


def award_key(text):
    return re.sub(r"hons?$", "", normalized(text))


def campus_matches(town, location_name, expected):
    return any(
        (normalized(campus) in {"canterbury", "canterburycampus"}
         and town == "Canterbury" and location_name in {"Main Site", "Canterbury Campus"})
        or (normalized(campus) in {"medway", "medwaycampus"}
            and town == "Chatham" and location_name == "Medway Campus")
        or normalized(campus) == normalized(location_name or "")
        for campus in expected
    )


def check_ucas(raw, record, now):
    data = json.loads("".join(ApplicationPage(raw).nuxt))

    def resolve(index):
        return data[index] if type(index) is int and index >= 0 else None

    def get(obj, field):
        return resolve(obj.get(field))

    facts = record["option"]
    target = facts["application_url"]
    identifier = ucas_id(target)
    profiles = [v for v in data if isinstance(v, dict) and f"{identifier}-2027" in v]
    require(len(profiles) == 1, "No unique UCAS listing for the 2027 cycle.")
    listing = get(profiles[0], f"{identifier}-2027")
    profile = get(listing, "courseProfile")
    provider = get(listing, "provider")
    require(get(listing, "academicYearId") in (2027, "2027") and get(provider, "institutionCode") == "C10",
            "UCAS provider or academic cycle mismatch.")
    require(normalized(get(profile, "courseTitle")) == normalized(record["course"]["title"]),
            "UCAS title differs from the reviewed university title.")
    options = []
    for index in get(profile, "courseOptions"):
        option = resolve(index)
        admission = get(option, "courseOptionAdmission") or {}
        location = get(option, "location") or {}
        mode = get(option, "studyMode") or {}
        qualification = get(option, "outcomeQualification") or {}
        features = [get(resolve(item), "description") or "" for item in get(option, "courseFeatures") or []]
        if (get(admission, "courseCode") == facts["ucas_code"]
                and get(option, "startDate") == INTAKE
                and campus_matches(get(location, "town"), get(location, "locationName"), facts["campuses"])
                and get(option, "durationMin") == facts["duration_years"]
                and get(option, "durationMax") in (None, facts["duration_years"])
                and get(get(option, "durationType") or {}, "description") == "Years"
                and normalized(get(mode, "description") or "") == "fulltime"
                and get(option, "distanceLearning") is False
                and any(award_key(get(qualification, "abbreviatedName") or "") == award_key(award)
                        for award in record["course"]["awards"])
                and not any("time abroad" in f.casefold() for f in features)
                and any("placement" in f.casefold() for f in features) == record["stored"]["work_placement"]):
            options.append((option, admission, get(location, "locationName")))
    if len(options) > 1:
        campus_names = sorted({campus or "unknown campus" for _, _, campus in options})
        raise ValueError("Multiple matching UCAS options require campus selection: " + ", ".join(campus_names))
    require(len(options) == 1, "No UCAS option matches code, intake, campus, award, duration and variant.")
    option, admission, campus_name = options[0]
    deadline = get(get(admission, "businessRule") or {}, "deadline")
    deadline_at = datetime.fromisoformat(deadline) if deadline else None
    vacancies = [get(resolve(i), "hasVacancies") for i in get(admission, "vacancies") or []
                 if get(resolve(i), "domicile") == "int"]
    available = (
        get(listing, "cycleActive") is True and get(admission, "availableForApplication") is True
        and get(admission, "restrictedEligibility") is False and vacancies == [True]
        and get(option, "discontinued") is False and get(option, "suspended") is False
        and get(option, "subjectToApproval") is False
    )
    identifier = get(option, "courseOptionGuid")
    require(isinstance(identifier, str) and re.fullmatch(r"[0-9a-f-]{36}", identifier),
            "UCAS option identifier is missing.")
    parts = urlsplit(target)
    exact_url = urlunsplit(parts._replace(query=urlencode([*parse_qsl(parts.query), ("optionId", identifier)])))
    status = "ucas_international_vacancies_listed"
    if not available:
        status = "ucas_international_availability_not_confirmed"
    elif not deadline_at or not deadline_at.tzinfo:
        status = "ucas_equal_consideration_deadline_unconfirmed"
    elif now >= deadline_at:
        status = "ucas_equal_consideration_deadline_reached"
    fees = []
    for index in get(option, "courseFees") or []:
        fee = resolve(index)
        if get(get(fee, "feeLocale") or {}, "caption") == "International":
            fees.append(dict(amount=get(fee, "amount"),
                             currency_label=get(get(fee, "currency") or {}, "caption"),
                             basis=get(get(fee, "feeBasis") or {}, "caption"),
                             state=get(get(fee, "feeState") or {}, "caption"),
                             import_authorised=False))
    return dict(status=status, exact_url=exact_url, campus=campus_name, deadline=deadline,
                deadline_kind="UCAS equal consideration", ucas_international_vacancy_flags=vacancies,
                student_visa_sponsorship_confirmed=False, ucas_fee_observations=fees)


def check_portal(raw, record):
    page = ApplicationPage(raw)
    visible = " ".join(" ".join(page.visible).split())
    require(len(page.start_dates) == 1 and page.start_dates[0] in visible,
            "The direct application start date was not found.")
    start = datetime.strptime(page.start_dates[0], "%d/%b/%Y").date()
    expected = {normalized(record["course"]["title"] + " " + award) for award in record["course"]["awards"]}
    expected.update(normalized(award + " " + record["course"]["title"]) for award in record["course"]["awards"])
    require(normalized(" ".join(page.heading)) in expected and start.year == 2027 and start.month == 9,
            "Direct application course or start date differs from the reviewed option.")
    require(re.search(r"new user|create (?:an|a new) account", visible, re.I) is not None,
            "The direct application registration entry point was not found.")
    return dict(status="direct_form_matched_international_window_unconfirmed",
                start_date=start.isoformat(), student_visa_sponsorship_confirmed=False)


def read_source(url, fetch_source):
    try:
        return fetch_source(url), None
    except (ValueError, OSError) as exc:
        return None, exc


def preview(plan, now=None, fetch_source=fetch, reviewed=None):
    now = now or datetime.now(timezone.utc)
    rows = plan["records"]
    urls = sorted({url for row in rows for url in (row["course"]["url"], row["option"]["application_url"]) if url})
    with ThreadPoolExecutor(max_workers=6) as pool:
        sources = dict(zip(urls, pool.map(lambda url: read_source(url, fetch_source), urls)))
    results = []
    for row in rows:
        course_url = row["course"]["url"]
        url = row["option"]["application_url"]
        result = dict(course_id=row["stored"]["course_id"], stored=row["stored"], course_url=course_url,
                      application_url=url, course_details=None, proposed_course_changes=None,
                      fee_import_authorised=False, scholarship_deduction=None, net_tuition=None, deposit=None)
        saved = reviewed["records"][result["course_id"]] if reviewed else {}
        raw, error = sources[course_url]
        try:
            if isinstance(error, SourceAccessError) and saved.get("course_details"):
                require(saved["course_url"] == course_url and saved["stored"] == row["stored"],
                        "Dated course evidence differs from the reviewed plan.")
                result["course_details"] = saved["course_details"]
                result["course_evidence"] = "dated_capture"
            else:
                require(raw is not None, error)
                result["course_details"] = catalogue(raw, row)
                result["course_evidence"] = "live"
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            result.update(status="course_source_recheck_required", reason=str(exc))
            results.append(result)
            continue
        changes = {"start_year": 2027, "course_url": course_url}
        if row["option"]["ucas_code"]:
            changes["ucas_cao_code"] = row["option"]["ucas_code"]
        result["proposed_course_changes"] = {
            field: {"before": row["stored"][field], "after": value}
            for field, value in changes.items() if row["stored"][field] != value
        }
        if not url:
            result.update(status="no_exact_application_link_published",
                          reason="The reviewed university option has no supported application link.")
        else:
            raw, error = sources[url]
            try:
                if isinstance(error, SourceAccessError) and saved.get("application_url") == url:
                    if not saved.get("application"):
                        result["application_evidence"] = "dated_capture"
                        raise ValueError(saved.get("reason") or str(error))
                    application = reviewed_application(saved["application"], now)
                    result["application_evidence"] = "dated_capture"
                else:
                    require(raw is not None, error)
                    application = check_ucas(raw, row, now) if ucas_id(url) else check_portal(raw, row)
                    result["application_evidence"] = "live"
                    if result["course_evidence"] == "dated_capture" and application["status"] == "ucas_international_vacancies_listed":
                        application["status"] = "ucas_vacancies_listed_course_details_from_dated_evidence"
                result.update(status=application["status"], application=application)
            except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
                result.update(status="application_source_recheck_required", reason=str(exc))
        results.append(result)
    dated_urls = {
        row[url_key] for row in results
        for evidence_key, url_key in (("course_evidence", "course_url"), ("application_evidence", "application_url"))
        if row.get(evidence_key) == "dated_capture"
    }
    return dict(university_id="UK017", intake=INTAKE, assessed=len(results), checked_at=now.isoformat(),
                dated_evidence_checked_at=reviewed["checked_at"] if dated_urls else None,
                dated_evidence_expires_at=reviewed["expires_at"] if dated_urls else None,
                course_details_from_dated_evidence=sum(row.get("course_evidence") == "dated_capture" for row in results),
                application_checks_from_dated_evidence=sum(row.get("application_evidence") == "dated_capture" for row in results),
                classification_counts=dict(Counter(row["status"] for row in results)),
                course_details_matched=sum(row["course_details"] is not None for row in results),
                ucas_international_fee_observation_count=sum(
                    bool(row.get("application", {}).get("ucas_fee_observations")) for row in results),
                other_active_records_outside_preview=len(plan["active_ids"]) - len(results),
                database_changes=False, comparison_changes=False, combined_register_changed=False,
                actionable_import_proposals=0, records=results,
                source_checks={
                    url: {
                        "error": str(error) if error else None,
                        "sha256": hashlib.sha256(raw).hexdigest() if raw else None,
                        "dated_capture_sha256": reviewed["sources"][url]["sha256"] if url in dated_urls else None,
                    }
                    for url, (raw, error) in sources.items()
                })
