"""Retry only the seed queries that hit persistent 429s in the first pass,
with more conservative pacing (see lib_s2.MIN_INTERVAL), and merge into the
existing results file rather than overwriting the successful ones."""
import json
from lib_s2 import search

MISSING_QUERIES = [
    "Neural Algorithmic Reasoning Velickovic Blundell",
    "The CLRS Algorithmic Reasoning Benchmark",
    "Geometric Deep Learning Grids Groups Graphs Geodesics and Gauges",
    "Group Equivariant Convolutional Networks Cohen Welling",
    "The relational bottleneck a general framework for structured learning",
    "Abstractors Transformer Modules for Symbolic Message Passing and Relational Reasoning",
    "Relational inductive biases deep learning graph networks Battaglia",
]

with open("raw/01_seed_search_results.json") as f:
    results = json.load(f)

for q in MISSING_QUERIES:
    print(f"\n=== RETRY SEED QUERY: {q}")
    try:
        r = search(q, limit=5)
    except Exception as e:
        print(f"  ERROR (giving up again): {e}")
        results[q] = {"error": str(e)}
        continue
    hits = r.get("data", [])
    results[q] = hits
    if not hits:
        print("  (no hits)")
    for h in hits[:5]:
        print(f"  - [{h.get('year')}] {h.get('title')!r} | venue={h.get('venue')!r} | id={h.get('paperId')}")

with open("raw/01_seed_search_results.json", "w") as f:
    json.dump(results, f, indent=2)
print("\nSaved raw/01_seed_search_results.json (merged)")
