"""Resolve seed papers (the actual intellectual lineage behind the manuscript,
per author's own account) to Semantic Scholar paperIds via title search.
These seeds do NOT need to individually satisfy the venue allow-list --
they are snowballing anchors. Output is inspected by hand before use."""
import json
from lib_s2 import search

SEED_QUERIES = [
    "Neural Algorithmic Reasoning Velickovic Blundell",
    "The CLRS Algorithmic Reasoning Benchmark",
    "Geometric Deep Learning Grids Groups Graphs Geodesics and Gauges",
    "Group Equivariant Convolutional Networks Cohen Welling",
    "Emergent Symbols through Binding in External Memory ESBN",
    "The relational bottleneck a general framework for structured learning",
    "Abstractors Transformer Modules for Symbolic Message Passing and Relational Reasoning",
    "Human-like systematic generalization through a meta-learning neural network Lake Baroni",
    "Neural Message Passing for Quantum Chemistry Gilmer",
    "Relational inductive biases deep learning graph networks Battaglia",
]

results = {}
for q in SEED_QUERIES:
    print(f"\n=== SEED QUERY: {q}")
    try:
        r = search(q, limit=5)
    except Exception as e:
        print(f"  ERROR: {e}")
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
print("\nSaved raw/01_seed_search_results.json")
