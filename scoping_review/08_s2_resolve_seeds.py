"""Round 2 / H3-H5 redo: resolve the 10 rationale-chain seed papers to real
Semantic Scholar paperIds, now that the authenticated API (1 req/sec) is
usable instead of the abandoned unauthenticated one. These seeds anchor the
citation-graph snowball in 09_s2_snowball.py -- the discovery mode the
original 16h plan wanted from Semantic Scholar but couldn't get in round 1."""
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
    r = search(q, limit=5)
    hits = r.get("data", [])
    results[q] = hits
    if not hits:
        print("  (no hits)")
    for h in hits[:5]:
        pv = (h.get("publicationVenue") or {}).get("name")
        print(f"  - [{h.get('year')}] {h.get('title')!r} | venue={h.get('venue')!r} pubVenue={pv!r} | id={h.get('paperId')}")

with open("raw/08_s2_seed_results.json", "w") as f:
    json.dump(results, f, indent=2)
print("\nSaved raw/08_s2_seed_results.json")
