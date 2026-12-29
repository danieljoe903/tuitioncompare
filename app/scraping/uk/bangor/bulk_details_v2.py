"""Source checks and pending-reason override for course details, never fee approval."""
import hashlib
import html
import json
import re
from html.parser import HTMLParser

OWNER = 'bangor_bulk_details_v2'
ALLOWED_FIELDS = {'course_url', 'start_month', 'start_year', 'intake_months', 'duration', 'ucas_cao_code'}

def normal(value):
    return ' '.join(str(value).casefold().replace('&', 'and').split())

class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(); self.parts = []; self.heading = []; self.in_h1 = False; self.skip = 0
        self.source = source
        self.feed(source)
        self.text = ' '.join(self.parts)
        self.h1 = ' '.join(self.heading)
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'): self.skip += 1
        if tag == 'h1': self.in_h1 = True
    def handle_endtag(self, tag):
        if tag in ('script', 'style'): self.skip = max(0, self.skip - 1)
        if tag == 'h1': self.in_h1 = False
    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(data.strip())
            if self.in_h1: self.heading.append(data.strip())

def validate_source(check, source):
    page = Page(source); text = normal(page.text); kind = check['kind']
    if kind == 'catalogue_link':
        cards = source.split('<div class="course-card">')[1:]
        matching = [c for c in cards if ('href="' + check['path'] + '"') in html.unescape(c)]
        if len(matching) != 1: raise ValueError('Exact catalogue card/link missing or ambiguous.')
        card = normal(Page(matching[0]).text)
        if not re.search(r'ucas code\s+' + re.escape(check['code'].casefold()) + r'\b', card):
            raise ValueError('Catalogue code does not match exact course card.')
        if normal(check['qualification']) not in card: raise ValueError('Catalogue award mismatch.')
    elif kind == 'ucas_route':
        if normal(page.h1) != normal(check['title']): raise ValueError('UCAS exact title mismatch.')
        if not re.search(r'course code:\s*' + re.escape(check['code'].casefold()) + r'\b', text):
            raise ValueError('UCAS exact code mismatch.')
        for field in ['start_date', 'duration', 'qualification']:
            if normal(check[field]) not in text: raise ValueError('UCAS missing ' + field)
        if 'bangor university' not in text or 'full-time' not in text: raise ValueError('UCAS institution/mode mismatch.')
    elif kind == 'january_list':
        if 'january' not in normal(page.h1) or '2027' not in text or normal(check['title']) not in text:
            raise ValueError('Exact course missing from January 2027 intake list.')
    else:
        if normal(check['title']) not in normal(page.h1): raise ValueError('Exact course heading mismatch.')
        # Course details are inspected separately from navigation and related-course links.
        if kind in ('taught_route', 'research_route'):
            block = text.split('course details', 1)[-1].split('about this course', 1)[0]
            if not re.search(r'qualification\s+' + re.escape(check['qualification'].casefold()) + r'\b', block):
                raise ValueError('Course qualification mismatch.')
            if kind == 'taught_route':
                for field in ['duration', 'mode']:
                    if normal(check[field]) not in block: raise ValueError('Course detail mismatch: ' + field)
        elif check['qualification'].casefold() not in text: raise ValueError('Award not present on course page.')
    return True

def plan_digest(spec):
    return hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def proposed_changes(current, spec):
    desired = spec['changes']
    if set(desired) - ALLOWED_FIELDS: raise ValueError('A protected field was proposed.')
    return {key: {'before': current[key], 'after': value} for key, value in desired.items() if current[key] != value}

def reviewed_detail_reason(course, raw):
    """Recognise only applied metadata matching the stored route; fee stays pending."""
    review = raw.get(OWNER) if isinstance(raw, dict) else None
    if not isinstance(review, dict) or review.get('applied') is not True: return None
    spec = review.get('proposal')
    if not isinstance(spec, dict) or spec.get('course_id') != str(course.pk): return None
    if review.get('proposal_sha256') != plan_digest(spec): return None
    if course.title != spec['expected_title'] or course.level != spec['level']: return None
    if any(getattr(course, key, None) != value for key, value in spec['changes'].items()): return None
    return {'category': spec['pending_category'], 'reason': spec['outcome'] + ' Course details only; no verified fee, scholarship deduction or deposit amount added.'}
