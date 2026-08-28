"""Wrapper around the Semantic Scholar Graph API, authenticated with the
key issued to the author (see unversioned/.sematic_scholar_api_key and its
accompanying instructions). Rate limit per Semantic Scholar: 1 request/sec,
cumulative across all endpoints. MIN_INTERVAL is kept slightly above that
threshold, deliberately, to stay safely under the limit rather than skate it."""
import os
import time
import requests

BASE = "https://api.semanticscholar.org/graph/v1"

_KEY_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "unversioned", ".sematic_scholar_api_key")
with open(_KEY_PATH) as _f:
    API_KEY = _f.read().strip()

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "scoping-review-script/0.2 (academic research, single reviewer)",
    "x-api-key": API_KEY,
})

_last_call = [0.0]
MIN_INTERVAL = 1.05  # >1 req/sec cumulative limit -- stay safely under it

def _throttle():
    now = time.monotonic()
    wait = _last_call[0] + MIN_INTERVAL - now
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.monotonic()

def _request(method, url, max_retries=8, **kwargs):
    delay = 5.0
    for attempt in range(max_retries):
        _throttle()
        r = SESSION.request(method, url, timeout=30, **kwargs)
        if r.status_code == 429:
            print(f"  [429 rate-limited] backing off {delay:.1f}s (attempt {attempt+1}/{max_retries})")
            time.sleep(delay)
            delay = min(delay * 1.7, 90)
            continue
        if r.status_code >= 500:
            print(f"  [{r.status_code}] server error, retrying in {delay:.1f}s")
            time.sleep(delay)
            delay = min(delay * 1.7, 90)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"Gave up after {max_retries} retries on {url}")

def search(query, limit=10, fields="title,year,venue,publicationVenue,externalIds,abstract,paperId,authors,openAccessPdf"):
    return _request("GET", f"{BASE}/paper/search", params={"query": query, "limit": limit, "fields": fields})

def paper_details(paper_id, fields):
    return _request("GET", f"{BASE}/paper/{paper_id}", params={"fields": fields})

def paper_refs(paper_id, limit=500, fields="title,year,venue,publicationVenue,externalIds,paperId,abstract"):
    return _request("GET", f"{BASE}/paper/{paper_id}/references", params={"limit": limit, "fields": fields})

def paper_cites(paper_id, limit=500, fields="title,year,venue,publicationVenue,externalIds,paperId,abstract"):
    return _request("GET", f"{BASE}/paper/{paper_id}/citations", params={"limit": limit, "fields": fields})

def paper_batch(ids, fields="title,year,venue,publicationVenue,externalIds,abstract,paperId"):
    """Fetch many papers in one request. ids can be S2 paperIds or prefixed
    external ids like 'ARXIV:2301.12345'. Chunked at 500 (API max per call).
    Returns a list aligned with the input, with None for unmatched ids."""
    out = []
    for i in range(0, len(ids), 500):
        chunk = ids[i:i + 500]
        out.extend(_request("POST", f"{BASE}/paper/batch", params={"fields": fields}, json={"ids": chunk}))
    return out
