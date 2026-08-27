"""DBLP publication-search API client. Used as the authoritative venue
confirmation source (DBLP is a standard bibliographic database; using it
for venue verification in a CS literature review is itself a recognized,
citable methodological choice, not an ad hoc shortcut).

Empirically confirmed DBLP `venue` field strings (2026-08-26, by probing
known papers) -- see raw/dblp_venue_probe_log.txt for the probe transcript:
  ICML -> "ICML"
  ICLR -> "ICLR"
  NeurIPS (>=2019) -> "NeurIPS"; NeurIPS (<=2018) -> "NIPS"
  JMLR -> "J. Mach. Learn. Res."
  TMLR -> "Trans. Mach. Learn. Res." (best-effort, not empirically confirmed)
  ACM CCS -> "CCS"
  USENIX Security -> "USENIX Security Symposium"
  IEEE S&P -> "IEEE Symposium on Security and Privacy"
  NDSS -> "NDSS"
DBLP does not index COSYNE / CCN (cognitive-science-community venues,
outside DBLP's CS scope) -- documented as a protocol limitation.
"""
import re
import time
import requests

def _norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

def _title_matches(query_title, hit_title, min_overlap=0.85):
    """Require the DBLP hit's title to actually be (near-)the same paper,
    not just any hit that happens to carry an allow-listed venue -- DBLP's
    search is fuzzy/stemmed and can surface unrelated papers for short,
    generic-sounding titles."""
    a, b = _norm(query_title), _norm(hit_title or "")
    if not a or not b:
        return False
    if a == b:
        return True
    ta, tb = set(a.split()), set(b.split())
    if not ta or not tb:
        return False
    overlap = len(ta & tb) / max(len(ta), len(tb))
    return overlap >= min_overlap

BASE = "https://dblp.org/search/publ/api"

_last_call = [0.0]
MIN_INTERVAL = 2.0

DBLP_VENUE_ALLOWLIST = {
    "ICML", "ICLR", "NeurIPS", "NIPS",
    "J. Mach. Learn. Res.", "Trans. Mach. Learn. Res.",
    "CCS", "USENIX Security Symposium",
    "IEEE Symposium on Security and Privacy", "NDSS",
}

def _throttle():
    now = time.monotonic()
    wait = _last_call[0] + MIN_INTERVAL - now
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.monotonic()

def search_title(title, max_retries=6):
    """Query DBLP by title text. Returns list of hit dicts (raw 'info' objects)."""
    delay = 4.0
    for attempt in range(max_retries):
        _throttle()
        try:
            r = requests.get(BASE, params={"q": title, "format": "json", "h": 10}, timeout=30)
        except requests.exceptions.RequestException as e:
            print(f"    [dblp connection error: {e.__class__.__name__}] retrying in {delay:.1f}s")
            time.sleep(delay)
            delay = min(delay * 1.8, 45)
            continue
        if r.status_code != 200:
            print(f"    [dblp {r.status_code}] retrying in {delay:.1f}s")
            time.sleep(delay)
            delay = min(delay * 1.8, 45)
            continue
        try:
            d = r.json()
        except ValueError:
            print(f"    [dblp non-json response] retrying in {delay:.1f}s")
            time.sleep(delay)
            delay = min(delay * 1.8, 45)
            continue
        hits = d.get("result", {}).get("hits", {}).get("hit", [])
        return [h["info"] for h in hits]
    return None  # distinguish "gave up" from "confirmed zero hits"

def best_venue_match(title):
    """Return (venue_string, year, dblp_key) for the first allow-listed-venue
    hit that is actually the SAME paper (title-matched, see _title_matches),
    or None if no DBLP record confirms an in-scope venue for this paper
    (this includes: DBLP has no record, DBLP only has a CoRR/arXiv record,
    DBLP confirms an out-of-scope venue, or the only allow-listed-venue hits
    are unrelated papers with superficially similar titles)."""
    hits = search_title(title)
    if hits is None:
        return "LOOKUP_FAILED"
    for h in hits:
        venue = h.get("venue")
        if venue in DBLP_VENUE_ALLOWLIST and _title_matches(title, h.get("title")):
            return {"venue": venue, "year": h.get("year"), "key": h.get("key"), "title": h.get("title")}
    return None
