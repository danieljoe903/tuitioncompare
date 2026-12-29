"""Exact-scope preparation only: no models, SQL writes or quote activation."""
import copy
import hashlib
import json
import re
import socket
from collections import Counter
from datetime import date, datetime, timezone
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib import error, request
from concurrent.futures import ThreadPoolExecutor

PLAN = 'data/universities/uk/cardiff_met/guarded7-preparation-20261207.json'
PLAN_SHA256 = 'aac19e678229de6caae61277ddd7a01c1f6c1cf25f28f24ddccddedcbbf625b7'
IDS = frozenset({'C_UK018_11','C_UK018_17','C_UK018_26','C_UK018_51','C_UK018_52','C_UK018_53','C_UK018_56'})
VOID = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
MAX_BYTES = 4 * 1024 * 1024


def normal(text):
    return ' '.join(text.replace('\u200b','').replace('\ufeff','').split())


class Node:
    def __init__(self, tag='', attrs=None, parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs or []), parent, []

    def all(self, tag=None, cls=None, **attrs):
        result = []
        for child in self.children:
            if isinstance(child, Node):
                if (tag is None or child.tag == tag) and (cls is None or cls in child.attrs.get('class','').split()) and all(child.attrs.get(k.replace('_','-')) == v for k,v in attrs.items()):
                    result.append(child)
                result.extend(child.all(tag, cls, **attrs))
        return result

    def one(self, tag=None, cls=None, **attrs):
        nodes = self.all(tag, cls, **attrs)
        if not nodes:
            raise ValueError('Expected published page structure is missing.')
        return nodes[0]

    def text(self):
        if self.tag in {'script','style','noscript'}:
            return ''
        return normal(' '.join(x.text() if isinstance(x, Node) else x for x in self.children))


class DOM(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
        self.feed(raw.decode('utf-8-sig'))
        self.close()

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def project(raw, kind):
    dom = DOM(raw).root
    main = dom.one('main')
    title = main.one('h1').text()
    if not title or len(main.text()) < 30:
        raise ValueError('Blank or incomplete source page.')
    if kind == 'course':
        block = main.one('ul', data_year='2027')
        fields = {}
        for item in block.all(cls='block-12__item'):
            headings = item.all(cls='block-12__item-title')
            values = item.all(cls='block-12__item-description')
            if headings and values:
                fields[headings[0].text()] = values[0].text()
        if not fields:
            raise ValueError('No dated 2027 course information found.')
        # Links inside the dated course block catch exact route/code changes.
        links = sorted({a.attrs.get('href','') for a in block.all('a') if a.attrs.get('href')})
        return {'title':title, 'fields_2027':fields, 'dated_links':links}
    if kind == 'ucas':
        header = main.one('h1').parent
        dl = header.one('dl')
        facts = [n.text() for n in dl.one('ul').all('li')]
        if len(facts) < 4:
            raise ValueError('UCAS award, duration, mode or date missing.')
        code = re.search(r'Course code:\s*([A-Z0-9]+)', main.text())
        if not code:
            raise ValueError('Exact UCAS option code missing.')
        fees = [[cell.text() for cell in tr.all('td')] for tr in main.all('tr') if 'International' in tr.text()]
        years = sorted({a.text() for a in main.all('a') if a.attrs.get('aria-current') == 'page' and re.fullmatch(r'20\d\d-20\d\d',a.text())})
        return {'title':title,'award':facts[0],'duration':facts[1],'mode':facts[2],
            'start_date':facts[3],'campus':dl.all('dd')[-1].text(),'ucas_code':code.group(1),
            'international_fee_rows':fees,'selected_year_links':years,
            'international_closure_observed':bool(re.search(r'not accepting.{0,60}international|closed to.{0,60}international',main.text(),re.I))}
    if kind not in {'fees','calendar','funding','deposit'}:
        raise ValueError('Unknown reviewed source kind.')
    # Full main-content text hash: any policy text change requires fresh review.
    return {'title':title,'main_text_sha256':hashlib.sha256(main.text().encode()).hexdigest()}


def load_plan(root):
    root = Path(root).resolve()
    path = root / PLAN
    if path.is_symlink() or root not in path.resolve().parents:
        raise ValueError('Preparation manifest path requires review.')
    raw = path.read_bytes().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n',b'\n')
    if hashlib.sha256(raw).hexdigest() != PLAN_SHA256:
        raise ValueError('The reviewed guarded7 preparation manifest changed.')
    plan = json.loads(raw)
    if len(plan['records']) != 7 or {r['course_id'] for r in plan['records']} != IDS:
        raise ValueError('Expected the seven exact reviewed course IDs.')
    return plan


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url, opener=None):
    opener = opener or request.build_opener(NoRedirect())
    attempts = []
    for number in range(1,3):
        try:
            req = request.Request(url, headers={'User-Agent':'Mozilla/5.0 (TuitionCompare source review)'})
            with opener.open(req, timeout=15) as response:
                raw = response.read(MAX_BYTES+1)
                status, final = response.status, response.geturl()
            attempts.append({'attempt':number,'status':status})
            if status != 200 or final != url or not raw.strip() or len(raw) > MAX_BYTES:
                return {'status':'invalid_response','http_status':status,'final_url':final,'attempts':attempts}
            return {'status':'ok','raw':raw,'final_url':final,'attempts':attempts}
        except error.HTTPError as exc:
            attempts.append({'attempt':number,'http_status':exc.code})
            # Explicit HTTP responses, including 404/429/5xx and redirects,
            # are never converted into reviewed access-failure fallback.
            return {'status':'http_error','http_status':exc.code,'attempts':attempts}
        except (error.URLError, TimeoutError, socket.timeout, OSError) as exc:
            attempts.append({'attempt':number,'status':'access_failed','reason':type(exc).__name__})
    return {'status':'access_failed','attempts':attempts}


def check_source(source, today, use_reviewed=False, fetcher=fetch):
    if today > date.fromisoformat(source['expires_on']) or today < date.fromisoformat(source['reviewed_at'][:10]):
        return {'url':source['url'],'kind':source['kind'],'status':'evidence_date_recheck_required',
            'supported':False,'attempts':[],'reviewed_at':source['reviewed_at'],
            'expires_on':source['expires_on'],'checked_at':datetime.now(timezone.utc).isoformat()}
    observed = fetcher(source['url'])
    result = {k:v for k,v in observed.items() if k != 'raw'}
    result.update(url=source['url'],kind=source['kind'],reviewed_at=source['reviewed_at'],
        expires_on=source['expires_on'],checked_at=datetime.now(timezone.utc).isoformat(),supported=False)
    expired = today > date.fromisoformat(source['expires_on']) or today < date.fromisoformat(source['reviewed_at'][:10])
    if expired:
        result.update(status='evidence_date_recheck_required')
        return result
    if observed['status'] == 'access_failed':
        if use_reviewed and len(observed.get('attempts',[])) == 2 and all(a.get('status') == 'access_failed' for a in observed['attempts']):
            result.update(status='reviewed_capture_after_access_failure',supported=True)
        return result
    if observed['status'] != 'ok':
        return result
    if observed.get('final_url') != source['url']:
        result.update(status='unexpected_redirect')
        return result
    try:
        projection = project(observed['raw'], source['kind'])
    except (ValueError,UnicodeError,IndexError) as exc:
        result.update(status='projection_invalid',reason=str(exc))
        return result
    result['observed_sha256'] = hashlib.sha256(observed['raw']).hexdigest()
    result['observed_projection'] = projection
    result.update(status='live_projection_matched' if projection == source['projection'] else 'source_changed',
        supported=projection == source['projection'])
    return result


def check_sources(plan, today, use_reviewed=False, fetcher=fetch):
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda source:check_source(source,today,use_reviewed,fetcher),plan['sources']))


def prepare(plan, review, reconciled, checks, today):
    if {r['course_id'] for r in plan['records']} != IDS or len(plan['records']) != 7:
        raise ValueError('Preparation scope is not exactly seven options.')
    indexed = {c['url']:c for c in checks}
    if len(indexed) != len(checks) or set(indexed) != {s['url'] for s in plan['sources']}:
        raise ValueError('Missing, duplicate or substituted source check.')
    expired = today > date.fromisoformat(plan['expires_on']) or today < date.fromisoformat(plan['reviewed_on'])
    eu = plan['funding']['conditional_eu']
    if Decimal('16000.00') - Decimal(eu['annual_reduction_gbp']) != Decimal(eu['example_net_gbp']):
        raise ValueError('Conditional EU arithmetic requires review.')
    current = {r['course_id']:r for r in reconciled['records']}
    rows, supported = [], []
    for saved in plan['records']:
        cid = saved['course_id']
        row = copy.deepcopy(saved)
        original = current[cid]
        option = original['documentary_option']
        expected_after = {**original['stored_snapshot'], 'location':option['campus'],
            'duration':'3 Years','start_month':'September','start_year':2027,
            'ucas_cao_code':option['ucas']['ucas_code'],'intake_months':'September',
            'course_url':original['selected_course_page']}
        fee = saved['prepared_fee']
        if (saved['before'] != original['stored_snapshot'] or saved['after'] != expected_after
                or saved['exact_ucas_option'] != option['ucas']
                or option['gross_tuition_gbp'] != '16000.00'
                or fee != {'residency':'INTL','academic_year':'2027/28','fee_basis':'annual_tuition',
                    'amount':'16000.00','currency':'GBP','first_year_entry_fee_only':True,
                    'whole_programme_total':None,'future_year_fee_guaranteed':False}):
            raise ValueError('Review and preparation scopes differ: '+cid)
        blockers = [url for url in saved['fee_source_urls'] if not indexed[url]['supported']]
        drift = original['stored_fields_changed']
        row.update(current_course=original['current_course'],stored_fields_changed=drift,
            fee_source_blockers=blockers, fee_preparation_supported=not expired and not drift and not blockers,
            confirmed_applicant_scholarship_gbp=None, confirmed_applicant_net_tuition_gbp=None,
            confirmed_applicant_deposit_gbp=None,actionable_import_proposals=0)
        if row['fee_preparation_supported']:
            supported.append(cid)
        else:
            row['prepared_fee'] = None
        row['funding_source_supported'] = indexed[plan['funding_source_url']]['supported'] and not expired
        row['deposit_source_supported'] = indexed[plan['deposit_source_url']]['supported'] and not expired
        row['conditional_funding'] = copy.deepcopy(plan['funding']) if row['funding_source_supported'] and row['fee_preparation_supported'] else None
        row['deposit_guidance'] = copy.deepcopy(plan['deposit']) if row['deposit_source_supported'] else None
        rows.append(row)
    others = [r for r in reconciled['records'] if r['course_id'] not in IDS]
    if len(others) != 161:
        raise ValueError('Expected 161 other pending records with their reasons retained.')
    return {'assessed':7,'records':rows,'supported_fee_preparation_count':len(supported),
        'prepared_course_ids':supported,'other_pending_count':161,
        'other_pending_records':others,'retained_cardiff_met_fee_receipts':40,'pending_fee_reviews':168,
        'source_checks':checks,'source_status_counts':dict(Counter(c['status'] for c in checks)),
        'funding_source_blockers':[] if indexed[plan['funding_source_url']]['supported'] and not expired else [plan['funding_source_url']],
        'deposit_source_blockers':[] if indexed[plan['deposit_source_url']]['supported'] and not expired else [plan['deposit_source_url']],
        'evidence_recheck_required':expired or any(not c['supported'] for c in checks),
        'reviewed_on':plan['reviewed_on'],'expires_on':plan['expires_on'],
        'actionable_import_proposals':0,'database_changes':False,'comparison_changes':False,
        'combined_register_changed':False,'imports_authorised':False,
        'scholarship_page_questions':plan['scholarship_page_questions'],
        'status':'guarded_preparation_complete_import_pending' if len(supported)==7 and all(c['supported'] for c in checks) and not expired else 'guarded_preparation_blocked_or_partial'}
