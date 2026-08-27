import json
from lib_arxiv import search as arxiv_search

with open("raw/04_all_identified_raw.json") as f:
    data = json.load(f)
all_hits = data["hits"]
query_raw_counts = data["query_raw_counts"]

FIXES = {
    "neural algorithmic reasoning (broad)": 'all:"neural algorithmic reasoning"',
    "data-efficient rule learning": 'all:"rule learning" AND all:"data efficiency" AND all:"neural"',
}

for label, q in FIXES.items():
    print(f"\n=== RETRY TOPIC: {label}\n    query: {q}")
    try:
        hits = arxiv_search(q, max_results=25)
    except Exception as e:
        print(f"  ERROR (still failing): {e}")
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

print(f"\n=== TOTAL UNIQUE ARXIV HITS NOW: {len(all_hits)} ===")
with open("raw/04_all_identified_raw.json", "w") as f:
    json.dump({"query_raw_counts": query_raw_counts, "hits": all_hits}, f, indent=2)
print("Saved (merged)")
