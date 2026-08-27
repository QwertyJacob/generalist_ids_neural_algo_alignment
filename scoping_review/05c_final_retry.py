import json, time
from lib_dblp import best_venue_match

CHECKPOINT = "raw/05_venue_resolved_all.json"
with open(CHECKPOINT) as f:
    resolved = json.load(f)

failed = [aid for aid, h in resolved.items() if h["_venue_source"] == "dblp_lookup_failed"]
print(f"Final retry on {len(failed)} still-failing lookups...")
time.sleep(10)  # let DBLP settle

for aid in failed:
    h = resolved[aid]
    try:
        dblp = best_venue_match(h["title"])
    except Exception as e:
        print(f"  still erroring: {h['title']!r}: {e}")
        continue
    if dblp == "LOOKUP_FAILED":
        print(f"  still failing: {h['title']!r}")
    elif dblp is None:
        resolved[aid] = {**h, "_venue": None, "_venue_source": "no_inscope_venue_found"}
        print(f"  resolved -> no in-scope venue: {h['title']!r}")
    else:
        resolved[aid] = {**h, "_venue": dblp["venue"], "_venue_source": "dblp_lookup", "_dblp_year": dblp["year"]}
        print(f"  resolved -> {dblp['venue']}: {h['title']!r}")

with open(CHECKPOINT, "w") as f:
    json.dump(resolved, f, indent=2)

in_scope = {aid: h for aid, h in resolved.items() if h["_venue"]}
still_failed = [h["title"] for h in resolved.values() if h["_venue_source"] == "dblp_lookup_failed"]
print(f"\nFINAL: total={len(resolved)} in_scope={len(in_scope)} still_unresolved={len(still_failed)}")
print("Still unresolved (documented limitation):", still_failed)
with open("raw/05_in_scope_candidates.json", "w") as f:
    json.dump(in_scope, f, indent=2)
