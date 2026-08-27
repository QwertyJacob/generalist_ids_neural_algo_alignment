"""H6: venue confirmation + dedup accounting. For each of the 227 unique
arXiv candidates: (1) try arXiv self-reported comment/journal_ref, (2) fall
back to DBLP title lookup if arXiv gives no venue signal. Produces the
identified -> venue-filtered numbers for the flow diagram.

Checkpoints to raw/05_venue_resolved_all.json after every item so a crash
loses at most one lookup's worth of work; re-running resumes automatically."""
import json
import os
from venues import venue_from_text
from lib_dblp import best_venue_match

with open("raw/04_all_identified_raw.json") as f:
    data = json.load(f)
hits = data["hits"]

CHECKPOINT = "raw/05_venue_resolved_all.json"
resolved = {}
if os.path.exists(CHECKPOINT):
    with open(CHECKPOINT) as f:
        resolved = json.load(f)
    print(f"Resuming: {len(resolved)} already resolved from checkpoint")

items = [(aid, h) for aid, h in hits.items() if aid not in resolved]
print(f"Resolving venue for {len(items)} remaining candidates ({len(hits)} total)...")

for i, (aid, h) in enumerate(items):
    arxiv_venue = venue_from_text(h.get("comment"), h.get("journal_ref"))
    if arxiv_venue:
        resolved[aid] = {**h, "_venue": arxiv_venue, "_venue_source": "arxiv_metadata"}
    else:
        try:
            dblp = best_venue_match(h["title"])
        except Exception as e:
            print(f"  [{i}] unhandled error on {h['title']!r}: {e} -- marking as lookup-failed")
            dblp = "LOOKUP_FAILED"
        if dblp == "LOOKUP_FAILED":
            resolved[aid] = {**h, "_venue": None, "_venue_source": "dblp_lookup_failed"}
        elif dblp is None:
            resolved[aid] = {**h, "_venue": None, "_venue_source": "no_inscope_venue_found"}
        else:
            resolved[aid] = {**h, "_venue": dblp["venue"], "_venue_source": "dblp_lookup", "_dblp_year": dblp["year"]}

    # checkpoint every item -- cheap (small JSON), makes the run crash-safe
    with open(CHECKPOINT, "w") as f:
        json.dump(resolved, f, indent=2)

    if (i + 1) % 20 == 0 or (i + 1) == len(items):
        n_arxiv = sum(1 for h in resolved.values() if h["_venue_source"] == "arxiv_metadata")
        n_dblp = sum(1 for h in resolved.values() if h["_venue_source"] == "dblp_lookup")
        n_failed = sum(1 for h in resolved.values() if h["_venue_source"] == "dblp_lookup_failed")
        n_none = sum(1 for h in resolved.values() if h["_venue_source"] == "no_inscope_venue_found")
        print(f"  ...{i+1}/{len(items)} this run ({len(resolved)}/{len(hits)} total) "
              f"(arxiv={n_arxiv}, dblp={n_dblp}, dblp_failed={n_failed}, no_venue={n_none})")

in_scope = {aid: h for aid, h in resolved.items() if h["_venue"]}

print("\n=== VENUE RESOLUTION SUMMARY ===")
print(f"Total unique candidates:        {len(resolved)}")
for src in ["arxiv_metadata", "dblp_lookup", "dblp_lookup_failed", "no_inscope_venue_found"]:
    print(f"  {src}: {sum(1 for h in resolved.values() if h['_venue_source'] == src)}")
print(f"In-scope (venue-filtered) total: {len(in_scope)}")

with open("raw/05_in_scope_candidates.json", "w") as f:
    json.dump(in_scope, f, indent=2)
print("\nSaved raw/05_in_scope_candidates.json")
