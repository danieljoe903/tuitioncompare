"""Bounded live retrieval; dated review fallbacks distinguish 403 from UCAS timeouts."""
import hashlib
import time
ATTEMPTS=3
RETRY_DELAYS=(2,5)
REQUEST_TIMEOUT=(30,60)
from datetime import date,datetime,timezone
from urllib.parse import urlparse
import requests
from .core import digest
from .extension16 import validate_page
def timeout_urls():
    from .extension16 import plan,urls
    return {u for spec in plan()['proposals'] for u in urls(spec) if urlparse(u).hostname=='www.ucas.com'}

def fetch_page(i,url,specs,capture,reviews,*,use_http403_review=False,use_ucas_timeout_review=False,today=None):
    today=today or date.today();failures=[]
    for attempt in range(1,ATTEMPTS+1):
        status=None
        try:
            with requests.get(url,timeout=REQUEST_TIMEOUT,stream=True,headers={'User-Agent':'TuitionCompare evidence review/1.0'}) as response:
                status=response.status_code
                if urlparse(response.url).hostname!=urlparse(url).hostname or urlparse(response.url).path.rstrip('/')!=urlparse(url).path.rstrip('/'):
                    status=None;raise ValueError('Source redirected away from the reviewed host/route.')
                response.raise_for_status();blob=bytearray()
                for part in response.iter_content(65536):
                    blob.extend(part)
                    if len(blob)>6000000:raise ValueError('Source size exceeds 6MB.')
            raw=bytes(blob);validate_page(url,raw.decode('utf-8','replace'),specs)
            filename='source-%03d.html'%i;(capture/filename).write_bytes(raw)
            return url,{'method':'live_http_validated','sha256':hashlib.sha256(raw).hexdigest(),'file':filename,'checked_at':datetime.now(timezone.utc).isoformat(),'attempts':attempt,'prior_failures':failures}
        except Exception as exc:
            error=type(exc).__name__+': '+str(exc);timed_out=isinstance(exc,requests.exceptions.Timeout)
            if timed_out:status=None
            failures.append({'attempt':attempt,'error':error,'http_status':status,'is_timeout':timed_out})
            disconnected=isinstance(exc,requests.exceptions.ConnectionError) and not isinstance(exc,requests.exceptions.SSLError)
            if (timed_out or disconnected) and attempt<ATTEMPTS:
                time.sleep(RETRY_DELAYS[attempt-1])
                continue
            allowed_403=status==403 and use_http403_review
            allowed_timeout=timed_out and use_ucas_timeout_review and url in timeout_urls() and len(failures)==ATTEMPTS and all(x['is_timeout'] for x in failures)
            if allowed_403 or allowed_timeout:
                reviewed=reviews.get(url)
                if reviewed and digest({k:v for k,v in reviewed.items() if k!='review_sha256'})==reviewed['review_sha256']:
                    age=(today-date.fromisoformat(reviewed['reviewed_on'])).days
                    if 0<=age<=14:
                        return url,{'method':'reviewed_web_observations_after_ucas_timeout' if allowed_timeout else 'reviewed_web_observations_after_http403','sha256':reviewed['review_sha256'],'reviewed_on':reviewed['reviewed_on'],'http_status':status,'live_revalidation':False,'attempts':attempt,'failures':failures,'note':'Explicit dated official-web observations, not original HTML or live revalidation. Timeout fallback is limited to the exact reviewed extension UCAS URLs.'}
            return url,{'error':error,'http_status':status,'attempts':attempt,'failures':failures}
