"""Live verification of the published January 2027 facts used for the import."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from app.scraping.uk.cccu.september52 import ApplicationPage, NoRedirect


def visible(raw):
    return " ".join(" ".join(ApplicationPage(raw).visible).replace("\u200b", "").split())


def one(pattern, value, label):
    matches = re.findall(pattern, value, re.I | re.S)
    if len(matches) != 1:
        raise ValueError(f"Could not identify one {label}.")
    return matches[0]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fetch(url):
    if urlsplit(url).scheme != "https" or urlsplit(url).netloc != "www.cardiffmet.ac.uk":
        raise ValueError("Unexpected Cardiff Met source URL.")
    request = Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"})
    for attempt in range(2):
        try:
            with build_opener(NoRedirect).open(request, timeout=12) as response:
                raw = response.read(5_000_001)
                require(response.status == 200 and response.geturl() == url and len(raw) <= 5_000_000,
                        f"Invalid Cardiff Met source response for {url}.")
            return raw
        except HTTPError as exc:
            if attempt or exc.code not in {429, 502, 503, 504}:
                raise ValueError(f"Cardiff Met source returned HTTP {exc.code}: {url}") from exc
        except (OSError, URLError) as exc:
            if attempt:
                raise ValueError(f"Cardiff Met source access failed after two attempts: {url}") from exc


def validate(plan, bodies):
    listing = visible(bodies["january"])
    require("accepting international applications on the following undergraduate and postgraduate degree programmes for January 2027 intake" in listing,
            "The January international application notice changed.")
    for row in plan["records"]:
        course = row["january_course"]
        cid = row["course"]["course_id"]
        path = urlsplit(course["url"]).path
        links = re.findall(r'<a\b[^>]*href=["\']' + re.escape(path) + r'["\'][^>]*>(.*?)</a>',
                        bodies["january"].decode("utf-8"), re.I | re.S)
        require([visible(link.encode()) for link in links].count(course["title"]) == 1, f"The January programme title changed for {cid}.")
        page = bodies[cid].decode("utf-8")
        title = visible(one(r"<h1\b[^>]*>(.*?)</h1>", page, f"heading for {cid}").encode())
        expected_title = re.escape(course["title"].removeprefix("MSc ").replace(" & ", " and "))
        require(re.fullmatch(expected_title + r" Master's Degree - MSc(?:/PgD/PgC)?", title.replace(" & ", " and "), re.I),
                f"The course heading changed for {cid}.")
        details = visible(one(r'<ul\b[^>]*data-year="2027"[^>]*>(.*?)</ul>', page, f"course details for {cid}").encode())
        require(f'Location {course["campus"]}' in details and "Starting September and January intakes available" in details
                and re.search(r"\bDuration 1 year full time\b", details, re.I),
                f"The campus, intake or full-time duration changed for {cid}.")

    date_page = bodies["dates"].decode("utf-8")
    require("12noon UK TIME" in visible(bodies["dates"]), "The published deadline time changed.")
    january = one(r"<h2>January 2027 Intake</h2>(.*?)<h2>May 2027 Intake</h2>", date_page, "January deadline section")
    january_text = visible(january.encode())
    require("All Courses and Regions" in january_text
            and re.search(r"\bApplication 20 November 2026 Conditions\b", january_text)
            and "Undergraduate Start Date Postgraduate Start Date 18 January 2027 25 January 2027" in january_text,
            "The January application deadline or start date changed.")

    fee_page = one(r'<section\b[^>]*id="international"[^>]*>(.*?)</section>',
                   bodies["fee26"].decode("utf-8"), "international fee section")
    require("Academic Year 2026/2027" in visible(fee_page.encode()), "The international fee year changed.")
    fee_row = one(r'<tr\b[^>]*>\s*<td>Postgraduate Masters[^<]*</td>\s*<td>([^<]*)</td>\s*</tr>',
                  fee_page, "standard taught master's fee row")
    amount = visible(fee_row.encode()).replace(",", "")
    require(amount == str(plan["january"]["fee"]["amount_gbp"]), "The standard international master's fee changed.")


def recheck(plan, fetch_page=fetch):
    urls = {key: plan["sources"][key]["url"] for key in ("january", "dates", "fee26")}
    urls.update({row["course"]["course_id"]: row["january_course"]["url"] for row in plan["records"]})
    with ThreadPoolExecutor(max_workers=7) as pool:
        bodies = dict(zip(urls, pool.map(fetch_page, urls.values())))
    validate(plan, bodies)
    return {key: {"url": url, "sha256": sha256(bodies[key]).hexdigest()} for key, url in urls.items()}
