"""Round 2: the same 14 topics from 04_identify.py, now also searched
against Semantic Scholar's paper/search endpoint (plain-language queries,
since S2 doesn't use arXiv's field-query syntax). This is the discovery
half of what H3-H5 originally specified (arXiv + Semantic Scholar) and
couldn't run against S2 in round 1."""
import json
from lib_s2 import search

QUERIES = {
    "algorithmic alignment": "algorithmic alignment neural network",
    "neural algorithmic reasoning (broad)": "neural algorithmic reasoning",
    "geometric DL / equivariance": "equivariant neural network generalization",
    "OOD generalization": "out-of-distribution generalization deep learning",
    "GNN for intrusion detection": "graph neural network intrusion detection",
    "message passing for network security": "message passing network security",
    "variable binding": "variable binding neural network",
    "relational bottleneck": "relational bottleneck structured learning",
    "data-efficient rule learning": "data-efficient rule learning neural network",
    "systematic/compositional generalization": "systematic compositional generalization neural network",
    "memory-augmented variable binding": "memory-augmented binding neural network",
    "representation learning inductive bias": "representation learning inductive bias generalization",
    "neuroscience-inspired inductive bias": "neuroscience-inspired inductive bias neural network",
    "IDS generalization (deep learning)": "intrusion detection generalization deep learning",
}

results = {}
for label, q in QUERIES.items():
    print(f"\n=== TOPIC: {label}\n    query: {q!r}")
    r = search(q, limit=25)
    hits = r.get("data") or []
    results[label] = hits
    print(f"  {len(hits)} hits")

with open("raw/10_s2_topic_results.json", "w") as f:
    json.dump(results, f, indent=2)
print("\nSaved raw/10_s2_topic_results.json")
