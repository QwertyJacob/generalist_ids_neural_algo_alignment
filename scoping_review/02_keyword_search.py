"""Keyword search pass (the 'supplementary database search' side of the
protocol, complementing seed snowballing). Queries are unrestricted at the
API level (S2's `venue` search param is unreliable for exact conference
name matching), then filtered client-side against venues.ALL_VENUES."""
import json
from lib_s2 import search
from venues import venue_matches

QUERIES = [
    "neural algorithmic reasoning",
    "algorithmic alignment graph neural networks",
    "geometric deep learning generalization",
    "relational bottleneck variable binding neural network",
    "out-of-distribution generalization deep learning",
    "message passing neural network intrusion detection",
    "data-efficient rule learning neural network",
    "system 1 system 2 deep learning",
    "equivariant neural network generalization",
    "graph neural network network intrusion detection",
    "meta-learning systematic generalization compositional",
    "memory augmented neural network variable binding",
]

results = {}
for q in QUERIES:
    print(f"\n=== QUERY: {q}")
    try:
        r = search(q, limit=20)
    except Exception as e:
        print(f"  ERROR: {e}")
        results[q] = {"error": str(e)}
        continue
    hits = r.get("data", [])
    kept = []
    for h in hits:
        matched_venue = venue_matches(h.get("venue"), h.get("publicationVenue"))
        if matched_venue:
            kept.append({**h, "_matched_venue": matched_venue})
    results[q] = {"total_hits": len(hits), "venue_filtered": kept}
    print(f"  {len(hits)} hits -> {len(kept)} pass venue filter")
    for h in kept:
        print(f"    - [{h.get('year')}] {h.get('title')!r} | venue={h.get('venue')!r} matched={h['_matched_venue']!r}")

with open("raw/02_keyword_search_results.json", "w") as f:
    json.dump(results, f, indent=2)
print("\nSaved raw/02_keyword_search_results.json")
