"""Informational summary (not a scoping decision) requested directly:
for the 220 manuscript citations that are NOT at a whitelisted venue
(raw/13_manuscript_out_of_scope_citations.json, post the 14-entry .bib fix),
who are the most-cited authors and what are the most common venues/venue
families? Answers 'what IS the rest of the bibliography, if it's not
top-tier ML/security venues' -- expected to be mostly IDS/cybersecurity
technical literature and background material outside this review's scope,
which this summary lets the author confirm or challenge directly."""
import json
import re
from collections import Counter
from importlib import import_module

audit = import_module("13_manuscript_venue_audit")

bib = {}
bib.update(audit.parse_bib("../manual.bib"))
bib.update(audit.parse_bib("../sn-bibliography.bib"))

with open("raw/13_manuscript_out_of_scope_citations.json") as f:
    out_of_scope = json.load(f)

def get_authors(key):
    chunk_source = bib.get(key)
    return chunk_source

# parse_bib doesn't capture 'author' -- re-parse directly from the .bib text
def extract_authors(path, keys_wanted):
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
        if key not in keys_wanted:
            continue
        raw = audit.extract_braced_field(chunk, "author")
        out[key] = raw
    return out

wanted = set(out_of_scope.keys())
authors_by_key = {}
authors_by_key.update(extract_authors("../manual.bib", wanted))
authors_by_key.update(extract_authors("../sn-bibliography.bib", wanted))

# Known same-person name-order variants across entries (manually verified,
# not auto-mergeable without an author-disambiguation step this task
# doesn't need).
AUTHOR_ALIASES = {
    "Porisini, Alberto Coen": "Coen-Porisini, Alberto",
}

author_counter = Counter()
for key, raw in authors_by_key.items():
    if not raw:
        continue
    for a in raw.split(" and "):
        a = a.strip()
        if a:
            a = AUTHOR_ALIASES.get(a, a)
            author_counter[a] += 1

# Venue grouping: bucket long-tail IEEE Transactions / Proceedings families
def bucket_venue(v):
    if not v:
        return "(no journal/booktitle/publisher field -- book/thesis/techreport/etc.)"
    vl = v.lower()
    if vl.startswith("arxiv") :
        return "arXiv (preprint, per .bib record)"
    if "ieee transactions" in vl or "ieee trans" in vl:
        return "IEEE Transactions (family, various titles)"
    if vl.startswith("proceedings of"):
        return v  # keep specific -- these are individual conferences, not a family
    if vl == "mit press":
        return "MIT Press"
    return v

venue_counter = Counter()
for k, e in out_of_scope.items():
    venue_counter[bucket_venue(e.get("_venue_field"))] += 1

print(f"=== {len(out_of_scope)} manuscript citations outside the current venue allow-list ===\n")
print("--- Top venues/venue families ---")
for v, c in venue_counter.most_common(25):
    print(f"{c:4d}  {v}")

print("\n--- Top authors (co-authorship counted individually, name as it appears in .bib) ---")
for a, c in author_counter.most_common(30):
    print(f"{c:4d}  {a}")

with open("raw/14_out_of_scope_summary.txt", "w") as f:
    f.write(f"OUT-OF-SCOPE CITATION SUMMARY -- {len(out_of_scope)} papers cited in the manuscript\n")
    f.write("that are NOT at a venue on the current whitelist (post the 14-entry .bib fix)\n")
    f.write("=" * 78 + "\n\n")
    f.write("-- Top venues/venue families --\n")
    for v, c in venue_counter.most_common():
        f.write(f"{c:4d}  {v}\n")
    f.write("\n-- Top authors (>=2 co-authorships in this set) --\n")
    for a, c in author_counter.most_common():
        if c >= 2:
            f.write(f"{c:4d}  {a}\n")
print("\nSaved raw/14_out_of_scope_summary.txt")
