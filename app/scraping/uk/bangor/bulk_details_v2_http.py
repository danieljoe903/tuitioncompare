"""Public-source HTTP capture using the project's existing requests dependency."""
import hashlib
import traceback
from urllib.parse import urlparse

MAX_BYTES = 6000000

def capture_source(pair, directory):
    index, url = pair
    try:
        import requests
        with requests.get(url, headers={'User-Agent': 'Mozilla/5.0 (TuitionCompare source review)'},
                          timeout=(15, 40), stream=True) as response:
            response.raise_for_status()
            final = response.url
            if urlparse(final).hostname != urlparse(url).hostname:
                raise ValueError('Source redirected to another host.')
            if response.status_code != 200:
                raise ValueError('Source response was not HTTP 200.')
            chunks = []; size = 0
            for chunk in response.iter_content(chunk_size=65536):
                if not chunk: continue
                size += len(chunk)
                if size > MAX_BYTES: raise ValueError('Source exceeded capture limit.')
                chunks.append(chunk)
            content = b''.join(chunks)
        if not content: raise ValueError('Source response was empty.')
        filename = 'source-%03d.html' % index
        (directory / filename).write_bytes(content)
        return url, {'final_url': final, 'sha256': hashlib.sha256(content).hexdigest(),
                     'file': filename, 'text': content.decode('utf-8', 'replace')}
    except Exception as exc:
        return url, {'error': type(exc).__name__ + ': ' + str(exc),
                     'traceback': traceback.format_exc(), 'http_client': 'requests'}
