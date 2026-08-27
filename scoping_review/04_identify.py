"""H3-H5: bounded identification pass, restricted to top-tier ML/security/
neuro venues. arXiv supplies candidates + abstracts; venue is confirmed via
arXiv metadata first, DBLP title-lookup as fallback. Every topic in the
author's stated scope gets at least one dedicated query."""
import json
import re
from lib_arxiv import search as arxiv_search
from lib_dblp import best_venue_match
from venues import venue_from_text

QUERIES = {
    "algorithmic alignment": 'all:"algorithmic alignment" AND all:"neural network"',
    "neural algorithmic reasoning (broad)": 'all:"neural algorithmic reasoning"',
    "geometric DL / equivariance": 'all:"equivariant" AND all:"generalization" AND cat:cs.LG',
    "OOD generalization": 'all:"out-of-distribution generalization" AND all:"deep learning"',
    "GNN for intrusion detection": 'all:"graph neural network" AND all:"intrusion detection"',
    "message passing for network security": 'all:"message passing" AND all:"network security"',
    "variable binding": 'all:"variable binding" AND all:"neural network"',
    "relational bottleneck": 'all:"relational bottleneck"',
    "data-efficient rule learning": 'all:"rule learning" AND all:"data efficien*" AND all:"neural"',
    "systematic/compositional generalization": 'all:"systematic generalization" AND all:"neural network"',
    "memory-augmented variable binding": 'all:"memory-augmented" AND all:"binding"',
    "representation learning inductive bias": 'all:"representation learning" AND all:"inductive bias" AND all:"generalization"',
    "neuroscience-inspired inductive bias": 'all:"neuroscience-inspired" AND all:"inductive bias"',
    "IDS generalization (deep learning)": 'all:"intrusion detection" AND all:"generalization" AND all:"deep learning"',
}

def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

all_hits = {}   # arxiv_id -> hit dict, with 'topics' set accumulated
query_raw_counts = {}

for label, q in QUERIES.items():
    print(f"\n=== TOPIC: {label}\n    query: {q}")
    try:
        hits = arxiv_search(q, max_results=25)
    except Exception as e:
        print(f"  ERROR: {e}")
        query_raw_counts[label] = {"error": str(e)}
        continue
    query_raw_counts[label] = len(hits)
    print(f"  {len(hits)} raw hits")
    for h in hits:
        aid = h["arxiv_id"]
        if aid not in all_hits:
            h["_topics"] = []
            all_hits[aid] = h
        all_hits[aid]["_topics"].append(label)

print(f"\n\n=== TOTAL UNIQUE ARXIV HITS ACROSS ALL QUERIES: {len(all_hits)} ===")

with open("raw/04_all_identified_raw.json", "w") as f:
    json.dump({"query_raw_counts": query_raw_counts, "hits": all_hits}, f, indent=2)
print("Saved raw/04_all_identified_raw.json")
