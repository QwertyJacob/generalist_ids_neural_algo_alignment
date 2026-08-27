"""Round 2 final accounting:
  (a) same as 06_crossref_bib.py but against the round-2 in-scope pool:
      already-cited vs. new candidates, + screening sheet.
  (b) the new deliverable: which EXCLUDED (no confirmed top-tier venue)
      candidates are nonetheless already cited in the manuscript, and what
      venue they actually appeared in -- so the author can decide which
      additional venues, if any, to whitelist for a third iteration."""
import json
import re
from collections import Counter

def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

# Known Semantic Scholar venue-name scrape artifacts, hand-corrected against
# DBLP. "LOG IN" is S2 mis-scraping the OpenReview proceedings page for the
# LoG (Learning on Graphs) Conference -- confirmed via DBLP, which correctly
# lists this paper's venue as "LoG".
VENUE_NAME_FIXES = {
    "LOG IN": "LoG (Learning on Graphs Conference) [S2 field misread as 'LOG IN'; confirmed via DBLP]",
}
def fix_venue_name(v):
    return VENUE_NAME_FIXES.get(v, v)

with open("raw/11_in_scope_round2.json") as f:
    in_scope = json.load(f)
with open("raw/11_excluded_round2.json") as f:
    excluded = json.load(f)
with open("raw/bib_entries.json") as f:
    bib = json.load(f)

bib_norms = {norm(e["title"]): e for e in bib if e["title"]}

# --- (a) in-scope cross-reference ---
already_cited = {}
new_candidates = {}
for k, h in in_scope.items():
    n = norm(h["title"])
    if n in bib_norms:
        already_cited[k] = {**h, "_bib_key": bib_norms[n]["key"]}
    else:
        new_candidates[k] = h

print(f"In-scope total (round 2): {len(in_scope)}")
print(f"  Already cited in manuscript: {len(already_cited)}")
print(f"  New (not currently cited):   {len(new_candidates)}")

with open("raw/12_already_cited.json", "w") as f:
    json.dump(already_cited, f, indent=2)
with open("raw/12_new_candidates.json", "w") as f:
    json.dump(new_candidates, f, indent=2)

with open("raw/12_screening_sheet.txt", "w") as f:
    for k, h in sorted(in_scope.items(), key=lambda kv: kv[1].get("_venue") or ""):
        cited = " [ALREADY CITED: " + already_cited[k]["_bib_key"] + "]" if k in already_cited else " [NEW]"
        f.write(f"### {h['title']}{cited}\n")
        f.write(f"venue={h.get('_venue')} ({h.get('_venue_source')}) | key={k} | year={(h.get('published') or '')[:4]}\n")
        f.write(f"topics_matched={h.get('_topics')}\n")
        f.write(f"abstract: {h.get('summary')}\n\n")
print("Saved raw/12_already_cited.json, raw/12_new_candidates.json, raw/12_screening_sheet.txt")

# --- (b) excluded-but-cited venue flagging (the deliverable) ---
excluded_but_cited = {}
for k, h in excluded.items():
    n = norm(h["title"])
    if n in bib_norms:
        excluded_but_cited[k] = {**h, "_bib_key": bib_norms[n]["key"]}

print(f"\nExcluded total (round 2): {len(excluded)}")
print(f"  Excluded but already cited in manuscript: {len(excluded_but_cited)}")

venue_counter = Counter()
no_venue_known = []
for k, h in excluded_but_cited.items():
    v = fix_venue_name(h.get("_raw_venue") or h.get("_s2_confirmed_venue_name"))
    if v:
        venue_counter[v] += 1
    else:
        no_venue_known.append(h["title"])

with open("raw/12_excluded_but_cited.json", "w") as f:
    json.dump(excluded_but_cited, f, indent=2)

PREPRINT_ONLY = {"arXiv.org", "CoRR"}
real_venues = {v: c for v, c in venue_counter.items() if v not in PREPRINT_ONLY}
preprint_venues = {v: c for v, c in venue_counter.items() if v in PREPRINT_ONLY}

with open("raw/12_excluded_venue_flagging.txt", "w") as f:
    f.write("EXCLUDED-BUT-CITED PAPERS -- VENUES TO REVIEW FOR THIRD-ITERATION WHITELIST\n")
    f.write("=" * 78 + "\n")
    f.write(f"Generated from round-2 search. {len(excluded_but_cited)} papers are already cited\n")
    f.write("in the manuscript but did NOT confirm a venue on the current allow-list\n")
    f.write("(NeurIPS/ICML/ICLR/JMLR/TMLR/IEEE S&P/USENIX Security/ACM CCS/NDSS/CCN/COSYNE).\n\n")
    f.write("PART 1 -- real, non-preprint venues, ranked by how many already-cited\n")
    f.write("papers appear there (the actual candidates for whitelisting)\n")
    f.write("-" * 78 + "\n")
    for venue, count in Counter(real_venues).most_common():
        f.write(f"\n[{count}] {venue}\n")
        for k, h in excluded_but_cited.items():
            v = fix_venue_name(h.get("_raw_venue") or h.get("_s2_confirmed_venue_name"))
            if v == venue:
                year = (h.get("published") or "")[:4]
                f.write(f"    - {h['title']} ({year}) [bib: {h['_bib_key']}]\n")

    if preprint_venues:
        f.write("\n" + "-" * 78 + "\n")
        f.write(f"PART 2 -- {sum(preprint_venues.values())} already-cited excluded papers with NO\n")
        f.write("confirmed formal venue at all (arXiv preprint per both S2 and DBLP/CoRR --\n")
        f.write("i.e. genuinely unpublished, not a venue-whitelist question):\n")
        for venue, count in Counter(preprint_venues).most_common():
            for k, h in excluded_but_cited.items():
                v = fix_venue_name(h.get("_raw_venue") or h.get("_s2_confirmed_venue_name"))
                if v == venue:
                    year = (h.get("published") or "")[:4]
                    f.write(f"    - {h['title']} ({year}) [bib: {h['_bib_key']}]\n")

    if no_venue_known:
        f.write("\n" + "-" * 78 + "\n")
        f.write(f"PART 3 -- {len(no_venue_known)} already-cited excluded papers with NO venue\n")
        f.write("could be determined at all (no arXiv/DBLP/S2 record, or all lookups\n")
        f.write("failed) -- cannot be assessed for whitelisting without manual lookup:\n")
        for t in no_venue_known:
            f.write(f"    - {t}\n")

print(f"\nSaved raw/12_excluded_but_cited.json, raw/12_excluded_venue_flagging.txt")
print(f"\nTop venues among excluded-but-cited papers:")
for venue, count in venue_counter.most_common(15):
    print(f"  [{count}] {venue}")
if no_venue_known:
    print(f"  ({len(no_venue_known)} with no venue determinable at all)")
