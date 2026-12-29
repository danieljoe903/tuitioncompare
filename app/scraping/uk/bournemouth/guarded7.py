"""Pinned documentary checks for Bournemouth's seven remaining candidates."""
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import requests

from app.scraping.uk.bcu.january4 import Tree, one
from app.scraping.uk.bournemouth import september45
from app.scraping.uk.bournemouth.commands import correct_bournemouth_january3 as january

PLAN = 'data/universities/uk/bournemouth/guarded7/plan.json'
PLAN_SHA = '465b2e358e210780f9309ab0d2aa8a42c30c3ae1f7aa700ce15057a3ee359b60'
IDS = {f'C_UK014_{i}' for i in (13, 28, 33, 86, 95, 97, 98)}


def load_plan(root):
    raw = (root / PLAN).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN_SHA:
        raise ValueError('The reviewed seven-course plan has changed.')
    plan = json.loads(raw)
    if len(plan['records']) != len(IDS) or {row['course_id'] for row in plan['records']} != IDS:
        raise ValueError('Expected exactly the seven reviewed Bournemouth IDs.')
    return plan


def project(url, spec, html):
    if spec['kind'] != 'course':
        return september45.project(spec['kind'], url, html)
    root = Tree(html.decode('utf-8-sig')).root
    if spec.get('september'):
        facts = september45.project_course(root, url)
    else:
        keyfacts = one(root.all(cls='keyfacts'), 'January course key facts')
        facts = dict(
            keyfacts=keyfacts.text(),
            annual_statements=september45.relevant_text(root, r'fees?.{0,120}(per year|per annum)'),
            application_notices=september45.relevant_text(
                root, r'not (currently )?accepting applications|applications? (?:are )?(?:now )?closed|register (your )?interest',
            ),
        )
    jan = spec.get('january_option')
    if jan:
        facts['january_option'] = january.validate_option(jan, html)
        fees = one(root.all(id='fees-box'), 'course fees')
        amounts = []
        for parent in fees.walk():
            label = None
            for item in september45.children(parent):
                if item.tag in ('label', 'h2', 'h3', 'h4', 'h5'):
                    label = item.text()
                elif label and re.fullmatch(r'January 2027(?: entry| start)?', label, re.I):
                    prices = item.all('span', cls='price')
                    if prices:
                        amounts.append(dict(label=label, price=one(prices, 'January fee amount').text()))
                        label = None
        facts['january_card'] = one(amounts, 'January 2027 fee card')
    if spec.get('law'):
        facts['ucas_codes'] = sorted(set(re.findall(r'\b(?:M100|M102|B50)\b', root.text())))
        if facts['ucas_codes'] != ['B50', 'M100', 'M102']:
            raise ValueError('Reviewed Bournemouth Law route codes changed.')
    return facts


def check_source(url, spec, today, use_reviewed):
    response = requests.get(
        url, timeout=(8, 22), allow_redirects=False,
        headers={'User-Agent': 'Mozilla/5.0 (compatible; TuitionCompare Bournemouth documentary review)'},
    )
    if response.url != url:
        raise ValueError('Official URL changed.')
    if response.status_code == 403 and use_reviewed:
        capture = spec['capture']
        checked = date.fromisoformat(capture['checked_on'])
        expires = checked + timedelta(days=7)
        if not checked <= today <= expires:
            raise ValueError('Reviewed capture is outside its seven-day validity window.')
        if (capture['url'], capture['final_url'], capture['status']) != (url, url, 200):
            raise ValueError('Reviewed capture does not bind to the exact official URL.')
        return dict(method='reviewed_capture_after_http_403', http_status=403,
                    checked_on=checked.isoformat(), expires_on=expires.isoformat(), sha256=capture['sha256'])
    if response.status_code != 200:
        raise ValueError(f'Expected HTTP 200 from the exact URL, received {response.status_code}.')
    if project(url, spec, response.content) != spec['projection']:
        raise ValueError('Reviewed fee, course facts, application option or policy changed.')
    return dict(method='live_http_validated', http_status=200, checked_on=today.isoformat(),
                sha256=hashlib.sha256(response.content).hexdigest())


def check_sources(sources, today, use_reviewed):
    def check(item):
        url, spec = item
        try:
            receipt = check_source(url, spec, today, use_reviewed)
        except (requests.RequestException, ValueError) as exc:
            receipt = dict(method='blocked', reason=str(exc))
        return url, receipt

    with ThreadPoolExecutor(max_workers=6) as pool:
        return dict(pool.map(check, sources.items()))
