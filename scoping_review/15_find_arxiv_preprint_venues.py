"""For the 69 manuscript citations whose .bib entry records them as arXiv
preprints only (no journal/booktitle), check whether each was actually
published somewhere -- any venue, not just the scoping-review whitelist --
via S2 (authoritative structured venue field) with a DBLP cross-check
fallback. Some genuinely are unpublished preprints; that's a legitimate,
reportable outcome, not a failure of this script."""
import json
import re
from lib_s2 import paper_batch
from lib_dblp import search_title, _title_matches

def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

def extract_field(chunk, name):
    m = re.search(rf"\b{name}\s*=\s*\{{", chunk)
    if not m:
        return None
    i = m.end()
    depth = 1
    start = i
    while i < len(chunk) and depth > 0:
        if chunk[i] == "{":
            depth += 1
        elif chunk[i] == "}":
            depth -= 1
        i += 1
    raw = chunk[start:i - 1]
    return re.sub(r"\s+", " ", re.sub(r"[{}]", "", raw)).strip()

def parse_bib_full(path):
    text = open(path, encoding="utf-8").read()
    chunks = re.split(r"\n@", text)
    out = {}
    for i, chunk in enumerate(chunks):
        if i > 0:
            chunk = "@" + chunk
        m_key = re.match(r"@(\w+)\{([^,]+),", chunk)
        if not m_key:
            continue
        key = m_key.group(2).strip()
        out[key] = {
            "title": extract_field(chunk, "title"),
            "doi": extract_field(chunk, "doi"),
            "url": extract_field(chunk, "url"),
            "year": extract_field(chunk, "year"),
        }
    return out

bib = {}
bib.update(parse_bib_full("../manual.bib"))
bib.update(parse_bib_full("../sn-bibliography.bib"))

with open("raw/13_manuscript_out_of_scope_citations.json") as f:
    out_of_scope = json.load(f)

arxiv_only_keys = [k for k, e in out_of_scope.items()
                   if (e.get("_venue_field") or "").strip().lower().startswith("arxiv")]
print(f"{len(arxiv_only_keys)} citations recorded as arXiv-only in the .bib files")

def arxiv_id_of(key):
    e = bib.get(key, {})
    for field in ("doi", "url"):
        v = e.get(field) or ""
        m = re.search(r"(\d{4}\.\d{4,5})(v\d+)?", v)
        if m:
            return m.group(1)
    return None

ids_by_key = {}
for k in arxiv_only_keys:
    aid = arxiv_id_of(k)
    if aid:
        ids_by_key[k] = aid
missing_id = [k for k in arxiv_only_keys if k not in ids_by_key]
print(f"  {len(ids_by_key)} have a parseable arXiv id; {len(missing_id)} do not: {missing_id}")

batch_ids = [f"ARXIV:{aid}" for aid in ids_by_key.values()]
print(f"\nBatch-querying S2 for {len(batch_ids)} arXiv ids...")
s2_results = paper_batch(batch_ids, fields="title,year,venue,publicationVenue,externalIds")
s2_by_key = dict(zip(ids_by_key.keys(), s2_results))

findings = {}
PREPRINT_MARKERS = {"", "arxiv", "arxiv.org", "corr"}

for k in arxiv_only_keys:
    title = out_of_scope[k]["title"]
    s2 = s2_by_key.get(k)
    found_venue = None
    found_year = None
    found_source = None
    dblp_key = None

    if s2:
        pv = (s2.get("publicationVenue") or {}).get("name")
        vname = pv or s2.get("venue")
        if vname and vname.strip().lower() not in PREPRINT_MARKERS:
            found_venue = vname
            found_year = s2.get("year")
            found_source = "s2"

    if not found_venue:
        # DBLP fallback: any hit (not just allow-listed), title-matched,
        # excluding CoRR (=arXiv-only on DBLP too).
        try:
            hits = search_title(title) or []
        except Exception as e:
            hits = None
        if hits is None:
            found_source = "dblp_lookup_failed"
        else:
            for h in hits:
                v = h.get("venue")
                if v and v != "CoRR" and _title_matches(title, h.get("title")):
                    found_venue = v
                    found_year = h.get("year")
                    dblp_key = h.get("key")
                    found_source = "dblp"
                    break
            if not found_venue and found_source != "dblp_lookup_failed":
                found_source = "confirmed_preprint_only"

    findings[k] = {
        "title": title,
        "arxiv_id": ids_by_key.get(k),
        "found_venue": found_venue,
        "found_year": found_year,
        "found_source": found_source,
        "dblp_key": dblp_key,
    }
    tag = found_venue or found_source
    print(f"  [{found_source or 'NO_ID'}] {title!r} -> {tag}")

for k in missing_id:
    findings[k] = {"title": out_of_scope[k]["title"], "arxiv_id": None, "found_venue": None,
                    "found_year": None, "found_source": "no_arxiv_id_parsed", "dblp_key": None}

published = {k: f for k, f in findings.items() if f["found_venue"]}
confirmed_preprint = {k: f for k, f in findings.items() if f["found_source"] == "confirmed_preprint_only"}
unresolved = {k: f for k, f in findings.items() if f["found_source"] in ("dblp_lookup_failed", "no_arxiv_id_parsed")}

print(f"\n=== SUMMARY ===")
print(f"Total arXiv-only citations checked: {len(arxiv_only_keys) + len(missing_id)}")
print(f"Found an actual publication venue: {len(published)}")
print(f"Confirmed preprint-only (no venue found anywhere): {len(confirmed_preprint)}")
print(f"Unresolved (lookup failed / no id to check): {len(unresolved)}")

with open("raw/15_arxiv_preprint_venue_findings.json", "w") as f:
    json.dump(findings, f, indent=2)
print("\nSaved raw/15_arxiv_preprint_venue_findings.json")
