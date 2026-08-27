"""Answers a different question than 04-12: not 'what does a bounded topic
search surface', but 'of everything the manuscript ACTUALLY cites, how much
is already at a whitelisted top-tier venue?' -- read directly from the
journal/booktitle fields recorded in the .bib files themselves, restricted
to the citation keys \\cite'd in sn-article.tex (not just present in the
.bib files, which hold some unused entries)."""
import re
import json
from venues import venue_matches

def extract_braced_field(chunk, name):
    """Balanced-brace field extraction. The naive non-greedy regex approach
    (`\\{+(.*?)\\}+`) truncates on the FIRST inner closing brace, which is
    wrong whenever the value itself contains braces -- extremely common in
    these .bib files, which wrap capitalized words like {Neural} {Networks}
    to protect them from BibTeX's title-casing. That bug silently cut off
    values like 'International {Conference} on {Machine} {Learning}' after
    just 'International', so it never matched the venue allow-list."""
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
    # strip the now-meaningless inner protection braces, collapse whitespace
    cleaned = re.sub(r"[{}]", "", raw)
    return re.sub(r"\s+", " ", cleaned).strip()

def parse_bib(path):
    text = open(path, encoding="utf-8").read()
    chunks = re.split(r"\n@", text)
    out = {}
    for i, chunk in enumerate(chunks):
        if i > 0:
            chunk = "@" + chunk
        m_key = re.match(r"@(\w+)\{([^,]+),", chunk)
        if not m_key:
            continue
        etype, key = m_key.group(1), m_key.group(2).strip()
        out[key] = {
            "key": key, "type": etype,
            "title": extract_braced_field(chunk, "title"),
            "year": extract_braced_field(chunk, "year"),
            "journal": extract_braced_field(chunk, "journal"),
            "booktitle": extract_braced_field(chunk, "booktitle"),
            "publisher": extract_braced_field(chunk, "publisher"),
            "note": extract_braced_field(chunk, "note"),
        }
    return out

bib = {}
bib.update(parse_bib("../manual.bib"))
bib.update(parse_bib("../sn-bibliography.bib"))
print(f"Total .bib entries (both files): {len(bib)}")

tex = open("../sn-article.tex", encoding="utf-8", errors="ignore").read()
cite_groups = re.findall(r"\\cite[a-zA-Z]*\*?(?:\[[^\]]*\])?\{([^}]*)\}", tex)
cited_keys = set()
for g in cite_groups:
    for k in g.split(","):
        cited_keys.add(k.strip())
print(f"Unique keys actually \\cite'd in sn-article.tex: {len(cited_keys)}")

missing_from_bib = [k for k in cited_keys if k not in bib]
if missing_from_bib:
    print(f"  WARNING: {len(missing_from_bib)} cited keys not found in either .bib file: {missing_from_bib}")

in_scope = {}
out_of_scope = {}
for k in cited_keys:
    e = bib.get(k)
    if not e:
        continue
    venue_str = e.get("journal") or e.get("booktitle") or e.get("publisher") or ""
    match = venue_matches(venue_str)
    if match:
        in_scope[k] = {**e, "_venue_field": venue_str, "_matched_allowlist_venue": match}
    else:
        out_of_scope[k] = {**e, "_venue_field": venue_str}

print(f"\n=== MANUSCRIPT CITATION VENUE AUDIT ===")
print(f"Cited papers whose .bib venue field is ALREADY on the top-tier allow-list: {len(in_scope)}")
print(f"Cited papers whose .bib venue field is NOT on the allow-list (journal/other venue, or field missing/unrecognized): {len(out_of_scope)}")

from collections import Counter
matched_venue_counts = Counter(e["_matched_allowlist_venue"] for e in in_scope.values())
print("\nBreakdown of the in-scope ones by matched venue:")
for v, c in matched_venue_counts.most_common():
    print(f"  {v}: {c}")

with open("raw/13_manuscript_in_scope_citations.json", "w") as f:
    json.dump(in_scope, f, indent=2)
with open("raw/13_manuscript_out_of_scope_citations.json", "w") as f:
    json.dump(out_of_scope, f, indent=2)

with open("raw/13_manuscript_venue_audit.txt", "w") as f:
    f.write("MANUSCRIPT CITATION VENUE AUDIT\n")
    f.write("=" * 78 + "\n")
    f.write(f"{len(cited_keys)} unique papers are \\cite'd in sn-article.tex.\n")
    f.write(f"{len(in_scope)} of them are already at a whitelisted top-tier venue")
    f.write(f" ({100*len(in_scope)/len(cited_keys):.1f}%).\n")
    f.write(f"{len(out_of_scope)} are cited from venues outside the current allow-list")
    f.write(f" ({100*len(out_of_scope)/len(cited_keys):.1f}%).\n\n")
    f.write("-- IN-SCOPE CITATIONS, by matched venue --\n")
    for v, c in matched_venue_counts.most_common():
        f.write(f"\n[{c}] {v}\n")
        for k, e in sorted(in_scope.items()):
            if e["_matched_allowlist_venue"] == v:
                f.write(f"    - {e['title']} ({e.get('year')}) [{k}]\n")
    f.write("\n" + "-" * 78 + "\n")
    f.write(f"-- OUT-OF-SCOPE CITATIONS ({len(out_of_scope)}) -- these are the bulk of the\n")
    f.write("bibliography: dataset papers, IDS-specific technical work, background\n")
    f.write("material, and papers at journals excluded by protocol (Elsevier/MDPI/\n")
    f.write("Springer/IEEE Transactions), none of which this scoping review's venue-\n")
    f.write("restricted evidence base claims to cover. Listed here only for audit\n")
    f.write("completeness, grouped by raw venue field text.\n")
    by_venue = {}
    for k, e in out_of_scope.items():
        by_venue.setdefault(e["_venue_field"] or "(no journal/booktitle/publisher field)", []).append((k, e))
    for v, items in sorted(by_venue.items(), key=lambda kv: -len(kv[1])):
        f.write(f"\n[{len(items)}] {v}\n")
        for k, e in sorted(items):
            f.write(f"    - {e['title']} ({e.get('year')}) [{k}]\n")


# --- Cross-check against the round-2 search: some citations are recorded
# in the .bib file as arXiv preprints (publisher/journal field says
# 'arXiv') simply because that's the version that was in hand when the
# entry was added, even though the paper was later confirmed (by this
# scoping-review search, independently, via S2/arXiv/DBLP) to have been
# accepted at a whitelisted venue. These are .bib metadata gaps, not
# scope gaps -- worth fixing in the .bib entries themselves. ---
def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

try:
    with open("raw/12_already_cited.json") as f:
        already_cited = json.load(f)
    search_titles = {norm(h["title"]): h for h in already_cited.values()}
    bib_field_gaps = {}
    for k, e in out_of_scope.items():
        n = norm(e["title"])
        if n in search_titles:
            bib_field_gaps[k] = {**e, "_actual_venue_per_search": search_titles[n]["_venue"]}

    corrected_total = len(in_scope) + len(bib_field_gaps)
    print(f"\n=== CROSS-CHECK AGAINST ROUND-2 SEARCH (raw/12_already_cited.json) ===")
    print(f".bib-recorded in-scope: {len(in_scope)}")
    print(f"+ additionally confirmed in-scope by the search, but .bib field still says something else (mostly 'arXiv'): {len(bib_field_gaps)}")
    print(f"= corrected total: {corrected_total}/{len(cited_keys)} ({100*corrected_total/len(cited_keys):.1f}%)")

    with open("raw/13_bib_venue_field_gaps.json", "w") as f:
        json.dump(bib_field_gaps, f, indent=2)

    with open("raw/13_manuscript_venue_audit.txt", "a") as f:
        f.write("\n" + "=" * 78 + "\n")
        f.write("CROSS-CHECK AGAINST THE ROUND-2 SEARCH (scoping_review/raw/12_already_cited.json)\n")
        f.write("=" * 78 + "\n")
        f.write(f".bib-recorded in-scope:                                    {len(in_scope)}\n")
        f.write(f"+ search-confirmed in-scope, but .bib field is stale/wrong: {len(bib_field_gaps)}\n")
        f.write(f"= corrected total:  {corrected_total}/{len(cited_keys)} ({100*corrected_total/len(cited_keys):.1f}%)\n\n")
        f.write("These are .bib metadata gaps, not scope gaps -- each paper below WAS\n")
        f.write("accepted at the top-tier venue shown, but the .bib entry's journal/\n")
        f.write("booktitle/publisher field still says something else (usually 'arXiv',\n")
        f.write("meaning the entry was likely added from the preprint before/without\n")
        f.write("updating to the accepted-version metadata). Worth fixing directly in\n")
        f.write("manual.bib/sn-bibliography.bib for citation accuracy, independent of\n")
        f.write("any scoping-review question:\n\n")
        for k, e in sorted(bib_field_gaps.items()):
            f.write(f"    - {e['title']} ({e.get('year')}) [{k}]\n")
            f.write(f"      .bib field says: {e['_venue_field']!r}  ->  actually: {e['_actual_venue_per_search']}\n")
    print("Saved raw/13_bib_venue_field_gaps.json (appended cross-check to raw/13_manuscript_venue_audit.txt)")
except FileNotFoundError:
    print("\n(raw/12_already_cited.json not found -- skipping cross-check against the round-2 search)")

print("\nSaved raw/13_manuscript_in_scope_citations.json, raw/13_manuscript_out_of_scope_citations.json, raw/13_manuscript_venue_audit.txt")
