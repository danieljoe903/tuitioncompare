"""Revalidate Bournemouth September 2027 documentary evidence."""
import hashlib
import json
import re
from datetime import date, timedelta
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests

from app.scraping.uk.bcu.january4 import Node, Tree, one

PLAN = 'data/universities/uk/bournemouth/september45/plan.json'
PLAN_SHA = 'e1555f960718b7f95f905d1b860a78f7052b0fe629a9de70eabc5703a9d17d68'
FULL_TIME = 'Full time according to Funding Council definitions'


def fetch_source(url):
    """Fetch a Bournemouth page, retrying its official www1 alias on 403.

    Bournemouth publishes matching pages under both www.bournemouth.ac.uk
    and www1.bournemouth.ac.uk. Keep the original URL as the evidence key and
    only use the fixed same-path official alias after the canonical host
    returns 403. Redirects remain disabled and the caller still validates the
    complete page projection.
    """
    headers = {
        'User-Agent': (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
            '(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36'
        ),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-GB,en;q=0.9',
        'Upgrade-Insecure-Requests': '1',
    }
    response = requests.get(url, timeout=(8, 22), allow_redirects=False, headers=headers)
    fetch_url = url
    attempts = [f'{url}: HTTP {response.status_code}']
    parsed = urlsplit(url)
    if response.status_code == 403 and parsed.hostname == 'www.bournemouth.ac.uk':
        alias_url = urlunsplit((parsed.scheme, 'www1.bournemouth.ac.uk', parsed.path,
                                parsed.query, parsed.fragment))
        try:
            alias_response = requests.get(
                alias_url, timeout=(8, 22), allow_redirects=False, headers=headers,
            )
        except requests.RequestException:
            attempts.append(f'{alias_url}: request failed')
        else:
            attempts.append(f'{alias_url}: HTTP {alias_response.status_code}')
            if alias_response.status_code == 200:
                response, fetch_url = alias_response, alias_url
    return response, fetch_url, attempts


def valid_fetch_url(source_url, fetch_url):
    """Allow the exact source URL or its fixed Bournemouth www1 alias."""
    if fetch_url == source_url:
        return True
    parsed = urlsplit(source_url)
    if parsed.scheme != 'https' or parsed.hostname != 'www.bournemouth.ac.uk':
        return False
    alias = urlunsplit((parsed.scheme, 'www1.bournemouth.ac.uk', parsed.path,
                        parsed.query, parsed.fragment))
    return fetch_url == alias


def load_plan(root):
    raw = (root / PLAN).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN_SHA:
        raise ValueError('The September 45 review plan changed.')
    plan = json.loads(raw)
    ids = {row['course_id'] for row in plan['records']}
    if len(ids) != 45 or len(plan['records']) != 45:
        raise ValueError('Expected exactly 45 distinct Bournemouth records.')
    return plan


def children(node):
    return [item for item in node.children if isinstance(item, Node)]


def field(node, name):
    fields = node.all(cls='field-name-field-' + name)
    if not fields:
        return None
    return one(one(fields, name).all(cls='field-item'), name + ' value').text()


def links(node, url):
    return [
        urljoin(url, anchor.attrs['href'])
        for anchor in node.all('a')
        if anchor.attrs.get('href')
    ]


def apply_links(node, url):
    return [
        link
        for name in ('how-to-apply', 'apply-now')
        for field_node in node.all(cls='field-name-field-' + name)
        for link in links(field_node, url)
    ]


def relevant_text(root, pattern):
    return sorted({
        node.text() for node in root.walk()
        if node.tag in ('p', 'li', 'tr', 'h2', 'h3', 'h4', 'strong')
        and 8 <= len(node.text()) <= 550
        and re.search(pattern, node.text(), re.I)
    })


def project_course(root, url):
    header = one(root.all(cls='course-header'), 'course header')
    fees = one(root.all(id='fees-box'), 'course fee panel')
    keyfacts = one(root.all(cls='keyfacts'), 'course key facts')
    facts = {}
    for item in keyfacts.all(cls='keyfacts__item'):
        labels = item.all('h4')
        if labels and labels[0].text().rstrip(':') in (
            'Next start date', 'Duration', 'Location', 'International entry requirements',
        ):
            label = labels[0].text().rstrip(':')
            if label in facts:
                raise ValueError('Duplicate course key fact: ' + label)
            facts[label] = ' '.join(
                node.text().strip('\u200b ') for node in item.all('p') if node.text().strip('\u200b ')
            )
    options = []
    for group in header.all(id='extras'):
        for item in group.all('li'):
            start = field(item, 'start-date-display')
            if start and re.match(r'^September,? 2027\b', start, re.I):
                options.append(dict(
                    start=start, mode=field(item, 'mode-of-attendance'),
                    duration=field(item, 'duration'), links=apply_links(item, url),
                ))
    cards = []
    for group in fees.walk():
        heading = None
        for item in children(group):
            if item.tag in ('label', 'h2', 'h3', 'h4', 'h5'):
                heading = item.text()
            if not heading or not re.search(r'September 2027\b|^2027/(?:20)?28$', heading, re.I):
                continue
            if item.tag not in ('label', 'h2', 'h3', 'h4', 'h5') and item.all('span', cls='price'):
                price = one(item.all('span', cls='price'), 'September price').text()
                cards.append(dict(
                    heading=heading, price=price,
                    subtext=[n.text() for n in item.all(cls='sub-text')],
                    additional=[n.text() for n in item.all('li')],
                ))
                heading = None
    one(cards, 'September 2027 fee card')
    return dict(
        heading=one(root.all('h1'), 'course title').text(), facts=facts,
        september_options=options, header_application_links=apply_links(header, url),
        fee_cards=cards,
        annual_statements=relevant_text(root, r'fees?.{0,120}(per year|per academic year|per annum|first year of study)'),
        application_notices=relevant_text(
            root, r'not (currently )?accepting applications|applications? (?:are )?(?:now )?closed|register (your )?interest|pathways? you can choose|enrolled onto the .{0,20}degree|international applicants?.{0,120}(?:not eligible|unable to|cannot apply)',
        ),
    )


def project(kind, url, html):
    root = Tree(html.decode('utf-8-sig')).root
    if kind == 'course':
        return project_course(root, url)
    pattern = {
        'ug_fees': r'2027/28|annual full.time tuition fee|placement year',
        'pg_fees': r'September 2027|overseas fees|£20,000',
        'ug_apply': r'September 2027|13 January|30 June|applications are closed',
        'pg_apply': r'apply for any of our taught postgraduate|apply for a postgraduate taught course|offer letter for the deposit|application deadline',
        'european_access': r'12,075|2027/28|citizenship|citizen|ordinary residence|ordinarily residen|full.time|another.{0,40}scholarship|more than one BU scholarship|international fee.paying|first year of study at BU|academic and admissions requirements',
        'deposit': r'2026/27|2027/28|September 2027|£[0-9,]+|deposit.{0,35}(deadline|offer)|waive the CAS deposit|required to pay a deposit',
    }[kind]
    statements = relevant_text(root, pattern)
    if not statements:
        raise ValueError('Missing relevant policy text.')
    return statements


def validate_source(url, spec, today, use_reviewed=False):
    response, fetch_url, attempts = fetch_source(url)
    if response.url != fetch_url:
        raise ValueError('Official URL changed.')
    if response.status_code == 403 and use_reviewed:
        capture = spec['capture']
        checked = date.fromisoformat(capture['checked_on'])
        expiry = checked + timedelta(days=7)
        if not checked <= today <= expiry:
            raise ValueError('Reviewed source evidence is outside its seven-day validity window.')
        if capture['url'] != url or capture['final_url'] != url or capture['status'] != 200:
            raise ValueError('Reviewed source evidence does not bind to this URL.')
        return dict(
            method='reviewed_capture_after_http_403', http_status=403,
            checked_on=checked.isoformat(), expires_on=expiry.isoformat(),
            sha256=capture['sha256'],
        )
    if response.status_code != 200:
        raise ValueError(
            f'Expected HTTP 200, received {response.status_code}. '
            f'Attempts: {"; ".join(attempts)}'
        )
    if project(spec['kind'], url, response.content) != spec['projection']:
        raise ValueError('Reviewed course facts or policy terms changed. Reassess this source.')
    return dict(
        method='live_http_validated', http_status=200,
        checked_on=today.isoformat(), sha256=hashlib.sha256(response.content).hexdigest(),
        fetch_url=fetch_url,
    )
