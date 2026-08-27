"""Resolve seed papers (the actual rationale chain behind the manuscript)
via the arXiv API. Seeds are snowballing/context anchors -- they do NOT
need to individually pass the venue allow-list themselves."""
import json
from lib_arxiv import search
from venues import venue_from_text

SEED_TITLE_QUERIES = [
    ("NAR position paper", 'ti:"Neural Algorithmic Reasoning"'),
    ("CLRS benchmark", 'ti:"CLRS" AND ti:"Algorithmic Reasoning Benchmark"'),
    ("Geometric Deep Learning", 'ti:"Geometric Deep Learning" AND ti:"Grids"'),
    ("Group Equivariant CNNs", 'ti:"Group Equivariant Convolutional Networks"'),
    ("ESBN", 'ti:"Emergent Symbols through Binding"'),
    ("Relational Bottleneck", 'ti:"relational bottleneck"'),
    ("Abstractors", 'ti:"Abstractors" AND abs:"relational reasoning"'),
    ("Lake & Baroni meta-seq2seq", 'ti:"systematic generalization" AND ti:"meta-learning"'),
    ("Gilmer MPNN", 'ti:"Neural Message Passing for Quantum Chemistry"'),
    ("Battaglia relational inductive biases", 'ti:"Relational inductive biases" AND ti:"graph networks"'),
]

results = {}
for label, q in SEED_TITLE_QUERIES:
    print(f"\n=== SEED: {label}  (query: {q})")
    try:
        hits = search(q, max_results=5)
    except Exception as e:
        print(f"  ERROR: {e}")
        results[label] = {"query": q, "error": str(e)}
        continue
    enriched = []
    for h in hits:
        v = venue_from_text(h.get("comment"), h.get("journal_ref"))
        h["_detected_venue"] = v
        enriched.append(h)
        print(f"  - [{(h['published'] or '')[:4]}] {h['title']!r}")
        print(f"      arxiv_id={h['arxiv_id']} comment={h['comment']!r} journal_ref={h['journal_ref']!r} -> in-scope venue={v!r}")
    if not hits:
        print("  (no hits)")
    results[label] = {"query": q, "hits": enriched}

with open("raw/03_arxiv_seed_results.json", "w") as f:
    json.dump(results, f, indent=2)
print("\nSaved raw/03_arxiv_seed_results.json")
