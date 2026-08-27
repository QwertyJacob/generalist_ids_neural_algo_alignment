"""Retry only the DBLP lookups that failed on connection errors during the
main run (server was flaky at that point). Updates the checkpoint in place."""
import json
from lib_dblp import best_venue_match

CHECKPOINT = "raw/05_venue_resolved_all.json"
with open(CHECKPOINT) as f:
    resolved = json.load(f)

failed = [aid for aid, h in resolved.items() if h["_venue_source"] == "dblp_lookup_failed"]
print(f"Retrying {len(failed)} previously-failed DBLP lookups...")

for i, aid in enumerate(failed):
    h = resolved[aid]
    try:
        dblp = best_venue_match(h["title"])
    except Exception as e:
        print(f"  [{i}] still erroring on {h['title']!r}: {e}")
        continue
    if dblp == "LOOKUP_FAILED":
        print(f"  [{i}] still failing: {h['title']!r}")
    elif dblp is None:
        resolved[aid] = {**h, "_venue": None, "_venue_source": "no_inscope_venue_found"}
        print(f"  [{i}] resolved -> no in-scope venue: {h['title']!r}")
    else:
        resolved[aid] = {**h, "_venue": dblp["venue"], "_venue_source": "dblp_lookup", "_dblp_year": dblp["year"]}
        print(f"  [{i}] resolved -> {dblp['venue']}: {h['title']!r}")
    with open(CHECKPOINT, "w") as f:
        json.dump(resolved, f, indent=2)

in_scope = {aid: h for aid, h in resolved.items() if h["_venue"]}
still_failed = sum(1 for h in resolved.values() if h["_venue_source"] == "dblp_lookup_failed")

print("\n=== UPDATED SUMMARY ===")
print(f"Total: {len(resolved)} | in-scope: {len(in_scope)} | still unresolved (network): {still_failed}")
with open("raw/05_in_scope_candidates.json", "w") as f:
    json.dump(in_scope, f, indent=2)
print("Saved raw/05_in_scope_candidates.json")
