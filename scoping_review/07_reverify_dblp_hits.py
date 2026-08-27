"""Re-verify every candidate whose in-scope venue came from a DBLP lookup,
now that best_venue_match enforces an actual title match (see lib_dblp.py
_title_matches). Catches false positives like the NAR/TMLR mismatch."""
import json
from lib_dblp import best_venue_match

CHECKPOINT = "raw/05_venue_resolved_all.json"
with open(CHECKPOINT) as f:
    resolved = json.load(f)

to_reverify = [aid for aid, h in resolved.items() if h["_venue_source"] == "dblp_lookup"]
print(f"Re-verifying {len(to_reverify)} DBLP-sourced venue matches with strict title matching...")

changed = []
for aid in to_reverify:
    h = resolved[aid]
    old_venue = h["_venue"]
    dblp = best_venue_match(h["title"])
    if dblp == "LOOKUP_FAILED":
        print(f"  [network fail on reverify, keeping old result] {h['title']!r}")
        continue
    if dblp is None:
        resolved[aid] = {**h, "_venue": None, "_venue_source": "no_inscope_venue_found_on_reverify"}
        changed.append((h["title"], old_venue, None))
        print(f"  REVOKED: {h['title']!r} was {old_venue!r} -> no confirmed in-scope venue (title mismatch)")
    else:
        resolved[aid] = {**h, "_venue": dblp["venue"], "_venue_source": "dblp_lookup_verified", "_dblp_year": dblp["year"]}
        if dblp["venue"] != old_venue:
            changed.append((h["title"], old_venue, dblp["venue"]))
            print(f"  CHANGED: {h['title']!r} {old_venue!r} -> {dblp['venue']!r}")

with open(CHECKPOINT, "w") as f:
    json.dump(resolved, f, indent=2)

in_scope = {aid: h for aid, h in resolved.items() if h["_venue"]}
print(f"\nRe-verification complete. {len(changed)} candidates changed/revoked.")
print(f"Updated in-scope total: {len(in_scope)}")
with open("raw/05_in_scope_candidates.json", "w") as f:
    json.dump(in_scope, f, indent=2)
print("Saved raw/05_in_scope_candidates.json")
