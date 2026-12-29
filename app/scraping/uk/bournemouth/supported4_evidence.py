"""Exact evidence for four September candidates and the January hold decision."""
import hashlib
import json
from datetime import date, timedelta
from urllib.parse import urlsplit

from app.scraping.uk.bcu.january4 import Tree, one
from app.scraping.uk.bournemouth import guarded7, september45

PLAN = 'data/universities/uk/bournemouth/supported4/plan.json'
PLAN_SHA = '3af7d9fcb63958f9eebe9af4ce01370a866a556170a429a383c4afdf234a0c10'
IDS = {f'C_UK014_{i}' for i in (13, 28, 33, 86)}
INTAKE = date(2027, 9, 1)


def load_plan(root):
    raw = (root / PLAN).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN_SHA:
        raise ValueError('Supported-four plan changed.')
    plan = json.loads(raw)
    if len(plan['records']) != 4 or {r['course_id'] for r in plan['records']} != IDS:
        raise ValueError('Expected exactly four September records.')
    return plan


def project(url, spec, html):
    if spec['kind'] != 'ucas':
        return guarded7.project(url, spec, html)
    root = Tree(html.decode('utf-8-sig')).root
    heading = one(root.all('h1'), 'UCAS course heading').text()
    options = one([n for n in root.all('select') if n.attrs.get('aria-label') == '2 study options'],
                  'UCAS study options')
    option_values = [
        dict(id=n.attrs.get('value'), label=n.text()) for n in options.all('option')
        if n.attrs.get('value') != '_none'
    ]
    year_links = [n for n in root.all('a') if n.text() == '2027-2028'
                  and n.attrs.get('href') == urlsplit(url).path + '?studyYear=2027']
    one(year_links, 'UCAS 2027 entry link')
    if 'Bournemouth University' not in root.text() or 'B50' not in root.text():
        raise ValueError('UCAS provider identity changed.')
    return dict(heading=heading, entry_year='2027-2028', provider='B50', options=option_values)


def check_source(url, spec, today, use_reviewed):
    # Share the canonical-host / official www1 alias fetch used by the main
    # September review. Projection validation below still binds facts to the
    # original reviewed source URL.
    response, fetch_url, attempts = september45.fetch_source(url)
    if response.url != fetch_url:
        raise ValueError('Official URL changed.')
    if response.status_code == 403 and use_reviewed:
        cap = spec['capture']
        checked = date.fromisoformat(cap['checked_on'])
        expires = checked + timedelta(days=7)
        if not checked <= today <= expires:
            raise ValueError('Reviewed capture expired.')
        if (cap['status'], cap['url'], cap['final_url']) != (200, url, url):
            raise ValueError('Capture does not bind to the official URL.')
        return dict(method='reviewed_capture_after_http_403', http_status=403,
                    checked_on=checked.isoformat(), expires_on=expires.isoformat(), sha256=cap['sha256'])
    if response.status_code != 200:
        raise ValueError(
            f'Official source returned HTTP {response.status_code}. '
            f'Attempts: {"; ".join(attempts)}'
        )
    if project(url, spec, response.content) != spec['projection']:
        raise ValueError('Reviewed course, price, application or UCAS option changed.')
    return dict(method='live_http_validated', http_status=200, checked_on=today.isoformat(),
                sha256=hashlib.sha256(response.content).hexdigest(), fetch_url=fetch_url)


def collect(plan, today, use_reviewed):
    from concurrent.futures import ThreadPoolExecutor
    import requests
    def check(item):
        url, spec = item
        try:
            value = check_source(url, spec, today, use_reviewed)
        except (ValueError, requests.RequestException) as exc:
            value = dict(method='blocked', reason=str(exc))
        return url, value
    with ThreadPoolExecutor(max_workers=6) as pool:
        return dict(pool.map(check, plan['sources'].items()))
